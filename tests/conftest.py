"""Shared pytest fixtures for properati-tracker test suite."""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine

from db.database import get_session_factory, init_db
from db.models import Base


@pytest.fixture(scope="function")
def engine():
    """Provide an in-memory SQLite engine per test function."""
    eng = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    init_db(eng)
    return eng


@pytest.fixture(scope="function")
def session_factory(engine):
    """Provide a sessionmaker bound to the in-memory engine."""
    return get_session_factory(engine)


@pytest.fixture(scope="function")
def session(session_factory):
    """Provide an active session that rolls back after each test."""
    s = session_factory()
    yield s
    s.rollback()
    s.close()


@pytest.fixture
def sample_listing() -> dict:
    """A minimal valid listing dict suitable for upsert and enrichment tests."""
    return {
        "source": "zonaprop",
        "source_id": "test-001",
        "title": "Departamento en Palermo",
        "price_usd": 120_000.0,
        "price_ars": None,
        "m2_total": 65.0,
        "m2_covered": 55.0,
        "neighborhood": "Palermo",
        "address": "Av. Santa Fe 1234, Palermo",
        "rooms": 2,
        "bathrooms": 1,
        "url": "https://www.zonaprop.com.ar/propiedades/test-001.html",
    }
