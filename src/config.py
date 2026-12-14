import os
from dotenv import load_dotenv

load_dotenv()

# HH API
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
