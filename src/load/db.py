"""Работа с PostgreSQL (заглушка)."""

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from src.config import PG_HOST, PG_PORT, PG_DB, PG_USER, PG_PASSWORD


def get_engine() -> Engine:
    """Создать SQLAlchemy engine из переменных окружения.

    TODO (Фаза 5): добавить pool_size, echo и другие настройки при необходимости.
    """
    url = (
        f"postgresql+psycopg2://{PG_USER}:{PG_PASSWORD}"
        f"@{PG_HOST}:{PG_PORT}/{PG_DB}"
    )
    return create_engine(url)


def upsert_vacancies(df) -> None:
    """Записать DataFrame в БД с upsert (идемпотентно).

    TODO (Фаза 5): реализовать upsert через ON CONFLICT.
    """
    raise NotImplementedError("upsert_vacancies не реализован в фазе 0")
