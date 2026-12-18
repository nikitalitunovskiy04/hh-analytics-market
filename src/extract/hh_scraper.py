"""Анонимный веб-скрапинг hh.ru через Playwright (фаза 2 пересмотр).

Публичный API hh.ru закрыт (403). Скрапим веб-версию как анонимный пользователь:
без авторизации, без cookies, без аккаунта.

Старый src/extract/hh_loader.py (API-версия) НЕ удаляется — остаётся как
"API-адаптер" для будущего, если публичный API откроется снова.
"""

from __future__ import annotations

import json
import logging
import random
import re
import time
from datetime import date
from html import unescape as html_unescape
from typing import Any

from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page
from playwright_stealth import Stealth
from bs4 import BeautifulSoup

from src.config import (
    HH_SEARCH_URL,
    HH_VIEWPORT_HEIGHT,
    HH_VIEWPORT_WIDTH,
    SCRAPER_DELAY_MAX,
    SCRAPER_DELAY_MIN,
    SCRAPER_HEADLESS,
    SCRAPER_MAX_PAGES,
)

logger = logging.getLogger(__name__)


class CaptchaEncounteredError(Exception):
    """Бросается при детекте CAPTCHA. Вызывающий код ставит паузу."""


class HHScraper:
    """Анонимный скрапер вакансий hh.ru через Playwright + Chromium."""

    def __init__(self) -> None:
        self._playwright = sync_playwright().start()
        self._browser: Browser = self._playwright.chromium.launch(
            headless=SCRAPER_HEADLESS,
        )
        self._context: BrowserContext = self._browser.new_context(
            viewport={"width": HH_VIEWPORT_WIDTH, "height": HH_VIEWPORT_HEIGHT},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/133.0.0.0 Safari/537.36"
            ),
            locale="ru-RU",
            timezone_id="Europe/Moscow",
        )
        self._page: Page = self._context.new_page()
        self._apply_stealth(self._page)

    def _apply_stealth(self, page: Page) -> None:
        """Маскировка автоматизации: stealth-плагин + ручные подмены."""
        Stealth().apply_stealth_sync(page)
        page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [
                    { name: 'Chrome PDF Viewer', filename: 'internal-pdf-viewer', description: 'Portable Document Format' },
                    { name: 'Chrome PDF Viewer', filename: 'internal-pdf-viewer', description: 'Portable Document Format' },
                    { name: 'Native Client', filename: 'internal-nacl-plugin', description: '' },
                ],
            });
            Object.defineProperty(navigator, 'languages', { get: () => ['ru-RU', 'ru', 'en-US'] });
        """)
        page.add_init_script("""
            const getParameter = WebGLRenderingContext.prototype.getParameter;
            WebGLRenderingContext.prototype.getParameter = function(parameter) {
                if (parameter === 37445) return 'Intel Inc.';
                if (parameter === 37446) return 'Intel Iris OpenGL Engine';
                return getParameter.call(this, parameter);
            };
        """)

    def _check_captcha(self, page: Page) -> bool:
        """Возвращает True, если на странице обнаружена CAPTCHA."""
        url = page.url
        if "/account/captcha" in url:
            return True
        try:
            captcha_el = page.query_selector('[data-qa="captcha"], iframe[src*="captcha"], .captcha')
            if captcha_el:
                return True
        except Exception:
            pass
        return False

    def fetch_page(self, url: str, page_num: int = 0) -> str:
        """Загружает страницу поиска hh.ru, возвращает HTML."""
        self._page.goto(url, wait_until="domcontentloaded", timeout=30000)
        try:
            self._page.wait_for_selector(
                '[data-qa="vacancy-serp__vacancy"]',
                timeout=10000,
            )
        except Exception:
            pass

        if self._check_captcha(self._page):
            raise CaptchaEncounteredError(
                f"CAPTCHA обнаружена на странице {page_num} (url={url})"
            )

        delay = random.uniform(SCRAPER_DELAY_MIN, SCRAPER_DELAY_MAX)
        time.sleep(delay)

        return self._page.content()

    def parse_vacancies_from_html(self, html: str) -> list[dict[str, Any]]:
        """Парсит HTML страницы поиска и возвращает список вакансий.

        Сначала пробует извлечь данные из <template id="HH-Lux-InitialState">
        (JSON с initiale state React SPA). Если не получается — fallback
        на BeautifulSoup по data-qa селекторам.
        """
        vacancies: list[dict[str, Any]] = []

        template_match = re.search(
            r'<template[^>]+id="HH-Lux-InitialState"[^>]*>(.*?)</template>',
            html,
            re.DOTALL,
        )
        if template_match:
            raw_json = html_unescape(template_match.group(1))
            try:
                data = json.loads(raw_json)
            except (json.JSONDecodeError, ValueError):
                data = {}

            if data:
                vsr = data.get("vacancySearchResult", {})
                items = vsr.get("vacancies", [])
                for item in items:
                    comp = item.get("compensation") or {}
                    area = item.get("area") or {}
                    company = item.get("company") or {}
                    vacancies.append({
                        "vacancy_id": str(item.get("vacancyId", "")),
                        "name": item.get("name", ""),
                        "employer_name": company.get("name", ""),
                        "salary_from": comp.get("from"),
                        "salary_to": comp.get("to"),
                        "salary_currency": comp.get("currencyCode"),
                        "salary_gross": comp.get("gross"),
                        "published_at": item.get("publicationTime", {}).get("$"),
                        "area_name": area.get("name", ""),
                        "country_code": "BY" if str(area.get("id")) in ("16", "1002", "1003", "1004", "1005", "1006", "1007") else "RU",
                        "experience_id": item.get("workExperience", ""),
                        "schedule_id": item.get("workSchedule", ""),
                        "key_skills": item.get("keySkills", []),
                        "description": "",
                        "alternate_url": f"https://hh.ru/vacancy/{item.get('vacancyId', '')}",
                    })
                return vacancies

        soup = BeautifulSoup(html, "html.parser")
        items = soup.select('[data-qa="vacancy-serp__vacancy"]')
        for item in items:
            title_el = item.select_one('[data-qa="serp-item__title"]')
            employer_el = item.select_one('[data-qa="vacancy-serp__vacancy-employer"]')
            area_el = item.select_one('[data-qa="vacancy-serp__vacancy-address"]')
            link_el = item.select_one('[data-qa="serp-item__title"]')
            vid = ""
            if link_el and link_el.get("href"):
                m = re.search(r'/vacancy/(\d+)', link_el["href"])
                if m:
                    vid = m.group(1)
            vacancies.append({
                "vacancy_id": vid,
                "name": title_el.get_text(strip=True) if title_el else "",
                "employer_name": employer_el.get_text(strip=True) if employer_el else "",
                "salary_from": None,
                "salary_to": None,
                "salary_currency": None,
                "salary_gross": None,
                "published_at": None,
                "area_name": area_el.get_text(strip=True) if area_el else "",
                "country_code": "BY" if area_el and any(
                    c in area_el.get_text() for c in ("Минск", "Гомель", "Брест", "Витебск", "Гродно", "Могилёв")
                ) else "RU",
                "experience_id": "",
                "schedule_id": "",
                "key_skills": [],
                "description": "",
                "alternate_url": f"https://hh.ru/vacancy/{vid}" if vid else "",
            })
        return vacancies

    def fetch_vacancies(
        self,
        query: str,
        area_id: int,
        date_from: date,
        date_to: date,
        max_pages: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Забирает вакансии по запросу в регионе за период через веб-скрапинг.

        Цикл по страницам p = 0 .. max_pages-1. При пустой выдаче на странице
        p > 0 — прерываем (конец выдачи). При CaptchaEncounteredError —
        пробрасываем наружу.
        """
        max_pages = max_pages or SCRAPER_MAX_PAGES
        from urllib.parse import quote

        base_url = (
            f"{HH_SEARCH_URL}?"
            f"text={quote(query)}&area={area_id}"
            f"&date_from={date_from:%Y-%m-%d}&date_to={date_to:%Y-%m-%d}"
        )

        all_vacancies: list[dict[str, Any]] = []
        seen_ids: set[str] = set()

        for p in range(max_pages):
            url = f"{base_url}&page={p}"
            try:
                html = self.fetch_page(url, p)
            except CaptchaEncounteredError:
                logger.warning(
                    "[scraper] CAPTCHA on page %d (query=%r, area=%d). Stop.",
                    p, query, area_id,
                )
                raise

            page_vacancies = self.parse_vacancies_from_html(html)

            if not page_vacancies:
                if p == 0:
                    logger.warning(
                        "[scraper] query=%r area=%d page=%d: empty page 0",
                        query, area_id, p,
                    )
                else:
                    logger.info(
                        "[scraper] query=%r area=%d page=%d: end of results",
                        query, area_id, p,
                    )
                break

            for v in page_vacancies:
                vid = v.get("vacancy_id", "")
                if vid and vid not in seen_ids:
                    seen_ids.add(vid)
                    all_vacancies.append(v)

            logger.info(
                "[scraper] query=%r area=%d page=%d: found=%d captcha=False",
                query, area_id, p, len(page_vacancies),
            )

        return all_vacancies

    def close(self) -> None:
        """Закрывает браузер и освобождает ресурсы Playwright."""
        try:
            self._context.close()
        except Exception:
            pass
        try:
            self._browser.close()
        except Exception:
            pass
        try:
            self._playwright.stop()
        except Exception:
            pass

