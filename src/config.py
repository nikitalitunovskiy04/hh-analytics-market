import os
from dotenv import load_dotenv

load_dotenv()

# HH API (оставлено для обратной совместимости со старым hh_loader.py)
HH_API_BASE = "https://api.hh.ru"
HH_USER_AGENT = os.getenv("HH_USER_AGENT", "")
HH_TOKEN = os.getenv("HH_TOKEN", "")

# PostgreSQL
PG_HOST = os.getenv("PG_HOST", "localhost")
PG_PORT = int(os.getenv("PG_PORT", "5432"))
PG_DB = os.getenv("PG_DB", "hh_analytics")
PG_USER = os.getenv("PG_USER", "postgres")
PG_PASSWORD = os.getenv("PG_PASSWORD", "")
PG_SCHEMA = os.getenv("PG_SCHEMA", "raw")

# Области hh.ru (area_id)
AREAS = {
    "RU": [113],       # Россия целиком
    "BY": [16],        # Беларусь целиком
}

# Города Беларуси для drill-down (фаза 4)
BY_CITIES = {
    "Минск": 1002,
    "Гомель": 1003,
    "Брест": 1004,
    "Витебск": 1005,
    "Гродно": 1006,
    "Могилёв": 1007,
}

# Поисковые запросы
SEARCH_QUERIES: list[str] = [
    "аналитик данных",
    "data analyst",
    "продуктовый аналитик",
    "product analyst",
    "BI аналитик",
    "бизнес-аналитик",
]

# Режем по дням для высоконагруженных регионов (Москва, СПб)
HIGH_VOLUME_AREAS: list[int] = [1, 2]

# Словарь навыков (заполняется в фазе 4 из raw.skill_dictionary)
SKILLS_DICT: dict[str, list[str]] = {}

# ============================================================================
# Настройки веб-скрапинга hh.ru (Playwright)
# ============================================================================
HH_SCRAPER_ENABLED = os.getenv("HH_SCRAPER_ENABLED", "false").lower() == "true"
HH_SEARCH_URL = os.getenv("HH_SEARCH_URL", "https://hh.ru/search/vacancy")
HH_VIEWPORT_WIDTH = int(os.getenv("HH_VIEWPORT_WIDTH", "1920"))
HH_VIEWPORT_HEIGHT = int(os.getenv("HH_VIEWPORT_HEIGHT", "1080"))
SCRAPER_DELAY_MIN = float(os.getenv("SCRAPER_DELAY_MIN", "3.0"))
SCRAPER_DELAY_MAX = float(os.getenv("SCRAPER_DELAY_MAX", "7.0"))
SCRAPER_MAX_PAGES = int(os.getenv("SCRAPER_MAX_PAGES", "20"))
SCRAPER_HEADLESS = os.getenv("SCRAPER_HEADLESS", "false").lower() == "true"
