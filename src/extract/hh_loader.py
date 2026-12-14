"""Загрузка вакансий с api.hh.ru (фаза 2)."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any

import requests
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from src.config import (
    AREAS,
    HH_API_BASE,
    HH_TOKEN,
    HH_USER_AGENT,
    HIGH_VOLUME_AREAS,
    SEARCH_QUERIES,
)

logger = logging.getLogger(__name__)


class TooManyResultsError(Exception):
    """Больше 2000 результатов — период нужно разбить помельче."""


def _build_headers() -> dict[str, str]:
    """Заголовки для запросов к hh.ru."""
    if not HH_USER_AGENT:
        raise ValueError(
            "HH_USER_AGENT не задан в .env — hh.ru требует контакт в User-Agent"
        )
    headers: dict[str, str] = {
        "User-Agent": HH_USER_AGENT,
        "HH-User-Agent": HH_USER_AGENT,
    }
    if HH_TOKEN:
        headers["Authorization"] = f"Bearer {HH_TOKEN}"
    return headers


def _is_retriable(exc: Exception) -> bool:
    """Ретраим только на 429 и 5xx."""
    if isinstance(exc, requests.HTTPError):
        response = exc.response
        if response is not None:
            return response.status_code in (429, 500, 502, 503, 504)
    return False


@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=1, max=30),
    retry=retry_if_exception(_is_retriable),
    reraise=True,
)
def _get_page(
    query: str,
    area_id: int,
    date_from: date,
    date_to: date,
    page: int,
    per_page: int = 100,
) -> dict[str, Any]:
    """Один запрос к /vacancies с ретраями на 429/5xx."""
    headers = _build_headers()
    params = {
        "text": query,
        "area": area_id,
        "date_from": date_from.isoformat(),
        "date_to": date_to.isoformat(),
        "per_page": per_page,
        "page": page,
        "only_with_salary": "false",
    }
    resp = requests.get(
        f"{HH_API_BASE}/vacancies",
        headers=headers,
        params=params,
        timeout=30,
    )
    if resp.status_code == 403:
        raise requests.HTTPError(
            "403 Forbidden — проверь HH_USER_AGENT и HH_TOKEN",
            response=resp,
        )
    resp.raise_for_status()
    return resp.json()


def fetch_vacancies(
    query: str,
    area_id: int,
    date_from: date,
    date_to: date,
    per_page: int = 100,
) -> list[dict[str, Any]]:
    """
    Забирает все вакансии по запросу в регионе за период.

    Пагинация: page от 0 до pages-1.
    Обход лимита 2000: pages не может быть больше 20.
    Если пришло pages == 20 и found > 2000 — бросает TooManyResultsError.
    Возвращает список "сырых" dict-ов из API.
    """
    if not HH_USER_AGENT:
        raise ValueError(
            "HH_USER_AGENT не задан в .env — hh.ru требует контакт в User-Agent"
        )

    vacancies: list[dict[str, Any]] = []
    page = 0
    total_pages: int | None = None
    total_found: int | None = None

    while True:
        data = _get_page(query, area_id, date_from, date_to, page, per_page)
        if total_pages is None:
            total_pages = data.get("pages", 0)
            total_found = data.get("found", 0)
        items = data.get("items", [])
        vacancies.extend(items)

        page += 1
        if page >= total_pages or page >= 20:
            break

    if total_pages is not None and total_pages >= 20 and total_found > 2000:
        raise TooManyResultsError(
            f"Слишком много результатов: found={total_found}, pages={total_pages}. "
            f"Разбейте период помельче (query={query!r}, area_id={area_id})."
        )

    return vacancies


def fetch_with_date_split(
    query: str,
    area_id: int,
    date_from: date,
    date_to: date,
) -> list[dict[str, Any]]:
    """
    Оборачивает fetch_vacancies: если TooManyResultsError —
    рекурсивно делит период пополам (или по дням, если период < 7 дней).
    Возвращает объединённый список (до дедупликации).
    """
    try:
        return fetch_vacancies(query, area_id, date_from, date_to)
    except TooManyResultsError:
        delta = (date_to - date_from).days
        if delta == 0:
            raise
        if delta < 7:
            result: list[dict[str, Any]] = []
            current = date_from
            while current <= date_to:
                result.extend(
                    fetch_with_date_split(query, area_id, current, current)
                )
                current += timedelta(days=1)
            return result
        mid = date_from + timedelta(days=delta // 2)
        left = fetch_with_date_split(query, area_id, date_from, mid)
        right = fetch_with_date_split(query, area_id, mid + timedelta(days=1), date_to)
        return left + right


def dedupe_by_id(vacancies: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Оставляет первую встречу по vacancy["id"], порядок сохраняет."""
    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    for v in vacancies:
        vid = v.get("id")
        if vid is None or vid in seen:
            continue
        seen.add(vid)
        result.append(v)
    return result


def load_all(date_from: date, date_to: date) -> list[dict[str, Any]]:
    """
    Цикл: for country, areas in AREAS.items():
             for area_id in areas:
                 for query in SEARCH_QUERIES:
                     period = days if area_id in HIGH_VOLUME_AREAS else weeks
                     → fetch_with_date_split → накопить
    В конце — dedupe_by_id.
    Логирует по каждому срезу: query, area_id, date_range, найдено, после дедупа.
    """
    all_vacancies: list[dict[str, Any]] = []

    for country, areas in AREAS.items():
        for area_id in areas:
            for query in SEARCH_QUERIES:
                current = date_from
                while current <= date_to:
                    if area_id in HIGH_VOLUME_AREAS:
                        period_to = current
                    else:
                        period_to = min(current + timedelta(days=6), date_to)

                    period_vacs = fetch_with_date_split(
                        query, area_id, current, period_to
                    )
                    period_deduped = dedupe_by_id(period_vacs)

                    logger.info(
                        "[%s/%s] %r %s..%s: fetched=%d, after_dedup=%d",
                        country,
                        area_id,
                        query,
                        current.isoformat(),
                        period_to.isoformat(),
                        len(period_vacs),
                        len(period_deduped),
                    )

                    all_vacancies.extend(period_deduped)

                    if area_id in HIGH_VOLUME_AREAS:
                        current += timedelta(days=1)
                    else:
                        current += timedelta(days=7)

    return dedupe_by_id(all_vacancies)
