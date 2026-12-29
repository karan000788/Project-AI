"""Shared pytest fixtures."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Client for tests that do not need PostgreSQL."""
    app = create_app(Settings(app_env="test", database_url=None))
    with TestClient(app) as test_client:
        yield test_client
