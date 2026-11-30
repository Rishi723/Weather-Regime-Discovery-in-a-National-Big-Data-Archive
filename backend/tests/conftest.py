"""
backend/tests/conftest.py — Test Fixtures
==========================================
Provides a configured FastAPI TestClient and pre-initialized data cache.
"""

import sys
from pathlib import Path

import pytest

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.core.data_loader import DataCache


@pytest.fixture(scope="session")
def client():
    """Create a TestClient with the data cache initialized."""
    cache = DataCache.get()
    if not cache.is_initialized:
        cache.initialize()
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def cache():
    """Direct access to the data cache for verification."""
    c = DataCache.get()
    if not c.is_initialized:
        c.initialize()
    return c
