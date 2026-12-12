"""Загрузка вакансий с hh.ru (заглушка)."""

from typing import Any


def fetch_vacancies(
    text: str,
    area_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    per_page: int = 100,
    page: int = 0,
) -> list[dict[str, Any]]:
    """Получить список вакансий с API hh.ru.

    TODO (Фаза 3): реализовать запросы к hh.ru с tenacity (ретраи),
    обработкой rate limits и пагинацией.
    """
    raise NotImplementedError("fetch_vacancies не реализован в фазе 0")
