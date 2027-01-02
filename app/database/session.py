from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

# Async (para FastAPI)
async_engine = create_async_engine(settings.DATABASE_URL, echo=False)
async_session = async_sessionmaker(async_engine, expire_on_commit=False)

# Sync (para Celery tasks)
sync_engine = create_engine(
    settings.DATABASE_URL.replace("+asyncpg", "+psycopg2"),
    echo=False,
)
sync_session = sessionmaker(sync_engine, expire_on_commit=False)

Base = declarative_base()


def get_session():
    """Generator de sesión síncrona para Celery tasks."""
    session = sync_session()
    try:
        yield session
    finally:
        session.close()