"""
SQLAlchemy engine + session factory for MatSEng.
"""
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

import config
from core.logging import get_logger

log = get_logger(__name__)


class Base(DeclarativeBase):
    pass


_engine = create_engine(
    config.DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=config.DEBUG,
)

# Enable WAL mode for SQLite
@event.listens_for(_engine, "connect")
def _set_sqlite_pragma(dbapi_conn, _conn_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionFactory = sessionmaker(bind=_engine, autoflush=False, autocommit=False)


@contextmanager
def get_session() -> Generator[Session, None, None]:
    session: Session = SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_engine():
    return _engine
