import os
from dotenv import load_dotenv

load_dotenv()

# HH API
HH_USER_AGENT = os.getenv("HH_USER_AGENT", "")
HH_TOKEN = os.getenv("HH_TOKEN", "")

# PostgreSQL
PG_HOST = os.getenv("PG_HOST", "localhost")
PG_PORT = int(os.getenv("PG_PORT", "5432"))
PG_DB = os.getenv("PG_DB", "hh_analytics")
PG_USER = os.getenv("PG_USER", "hh_user")
PG_PASSWORD = os.getenv("PG_PASSWORD", "")
PG_SCHEMA = os.getenv("PG_SCHEMA", "raw")

# TODO (Фаза 2): заполнить список областей (area_id) для России и Беларуси
AREA_IDS: list[int] = []

# TODO (Фаза 2): заполнить поисковые запросы (аналитик данных, DA, BI и т.д.)
SEARCH_QUERIES: list[str] = []

# TODO (Фаза 2): словарь навыков для извлечения
SKILLS_DICT: dict[str, list[str]] = {}
