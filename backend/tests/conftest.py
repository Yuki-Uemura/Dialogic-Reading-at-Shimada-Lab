from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.main import app


@pytest.fixture(scope="function")
def client() -> Generator[TestClient, None, None]:
    """
    Provide a TestClient that uses the test database session.
    Override the get_db dependency to use the test session.
    """

    with TestClient(app) as c:
        yield c


@pytest.fixture
def data_dir():
    return Path(__file__).parent / "data"
