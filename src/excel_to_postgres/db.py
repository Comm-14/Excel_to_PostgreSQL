from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from excel_to_postgres.settings import get_settings


class Base(DeclarativeBase):
    pass


def get_engine():
    settings = get_settings()
    return create_engine(settings.database_url, future=True)


SessionLocal = sessionmaker(bind=get_engine(), autoflush=False, autocommit=False, future=True)
