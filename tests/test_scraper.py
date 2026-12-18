"""Тесты веб-скрапера hh.ru (без сети, без браузера)."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.extract.hh_scraper import CaptchaEncounteredError, HHScraper

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "hh"


def _load_fixture(name: str) -> str:
    return (FIXTURES_DIR / name).read_text(encoding="utf-8")


def test_parse_from_initial_state() -> None:
    html = _load_fixture("initial_state.html")
    scraper = object.__new__(HHScraper)
    result = scraper.parse_vacancies_from_html(html)
    assert len(result) == 2
    assert result[0]["vacancy_id"] == "12345678"
    assert result[0]["name"] == "Аналитик данных"
    assert result[0]["area_name"] == "Москва"
    assert result[0]["country_code"] == "RU"
    assert result[1]["vacancy_id"] == "12345679"
    assert result[1]["name"] == "Data Analyst"
    assert result[1]["area_name"] == "Минск"
    assert result[1]["country_code"] == "BY"


def test_parse_fallback() -> None:
    html = _load_fixture("fallback.html")
    scraper = object.__new__(HHScraper)
    result = scraper.parse_vacancies_from_html(html)
    assert len(result) == 2
    assert result[0]["vacancy_id"] == "99999999"
    assert result[0]["name"] == "Python аналитик"
    assert result[0]["employer_name"] == "ООО Python"
    assert result[1]["vacancy_id"] == "99999998"
    assert result[1]["name"] == "BI разработчик"


def test_captcha_detection_by_url() -> None:
    scraper = object.__new__(HHScraper)
    page = MagicMock()
    page.url = "https://hh.ru/account/captcha"
    assert scraper._check_captcha(page) is True


def test_captcha_detection_by_selector() -> None:
    scraper = object.__new__(HHScraper)
    page = MagicMock()
    page.url = "https://hh.ru/search/vacancy?text=analyst"
    captcha_el = MagicMock()
    page.query_selector.return_value = captcha_el
    assert scraper._check_captcha(page) is True


def test_no_captcha() -> None:
    scraper = object.__new__(HHScraper)
    page = MagicMock()
    page.url = "https://hh.ru/search/vacancy?text=analyst"
    page.query_selector.return_value = None
    assert scraper._check_captcha(page) is False


def test_empty_page_returns_empty_list() -> None:
    html = _load_fixture("empty.html")
    scraper = object.__new__(HHScraper)
    result = scraper.parse_vacancies_from_html(html)
    assert result == []
