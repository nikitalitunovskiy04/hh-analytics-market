"""Тесты загрузчика hh.ru (без сети)."""

from datetime import date
from unittest.mock import MagicMock, patch

import pytest

from src.extract.hh_loader import (
    TooManyResultsError,
    dedupe_by_id,
    fetch_vacancies,
    fetch_with_date_split,
)


@pytest.fixture
def vacancies_with_dup() -> list[dict]:
    return [
        {"id": "1", "name": "Vacancy A"},
        {"id": "2", "name": "Vacancy B"},
        {"id": "1", "name": "Vacancy A duplicate"},
    ]


def test_dedupe_by_id(vacancies_with_dup: list[dict]) -> None:
    result = dedupe_by_id(vacancies_with_dup)
    assert len(result) == 2
    assert result[0]["id"] == "1"
    assert result[1]["id"] == "2"


def test_too_many_results_raises() -> None:
    mock_response = MagicMock()
    mock_response.json.return_value = {"pages": 20, "found": 2500, "items": []}
    mock_response.status_code = 200
    mock_response.raise_for_status = MagicMock()

    with patch("requests.get", return_value=mock_response):
        with pytest.raises(TooManyResultsError):
            fetch_vacancies("аналитик данных", 113, date(2024, 11, 1), date(2024, 11, 30))


def test_fetch_with_date_split_recurses() -> None:
    call_count = {"n": 0}

    def fake_get(*args, **kwargs):
        call_count["n"] += 1
        mock_response = MagicMock()
        if call_count["n"] == 1:
            # Первый вызов — широкий период, слишком много результатов
            mock_response.json.return_value = {"pages": 20, "found": 2500, "items": []}
        else:
            # Подпериоды — по одной вакансии
            mock_response.json.return_value = {
                "pages": 1,
                "found": 1,
                "items": [{"id": f"vac_{call_count['n']}", "name": f"Vacancy {call_count['n']}"}],
            }
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        return mock_response

    with patch("requests.get", side_effect=fake_get):
        result = fetch_with_date_split(
            "аналитик данных", 113, date(2024, 11, 1), date(2024, 11, 30)
        )
    assert len(result) == 2
