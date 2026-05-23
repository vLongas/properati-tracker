"""Database engine and session management."""
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from .models import Base


def get_engine(db_url: str | None = None) -> Engine:
    """Create and return a SQLAlchemy engine.

    Args:
        db_url: Connection URL. Defaults to DATABASE_URL env var or SQLite file.

    Returns:
        Configured SQLAlchemy Engine.
    """
    if db_url is None:
        db_url = os.getenv("DATABASE_URL", "sqlite:///properati.db")

    connect_args: dict = {}
    if db_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    return create_engine(db_url, connect_args=connect_args)


def init_db(engine: Engine) -> None:
    """Create all ORM-defined tables if they do not already exist.

    Args:
        engine: Engine to run DDL against.
    """
    Base.metadata.create_all(engine)


def get_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Return a sessionmaker bound to the given engine.

    Args:
        engine: Engine to bind new sessions to.

    Returns:
        Configured sessionmaker factory.
    """
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


@contextmanager
def get_session(
    session_factory: sessionmaker[Session],
) -> Generator[Session, None, None]:
    """Context manager that provides a session with automatic commit/rollback.

    Args:
        session_factory: Factory used to create the session.

    Yields:
        Active SQLAlchemy Session.
    """
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
