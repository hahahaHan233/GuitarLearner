"""Test fixtures. A temporary SQLite file is used for every session."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_tmp = tempfile.NamedTemporaryFile(prefix="fretdesk-test-", suffix=".db", delete=False)
os.environ["TAB_DB_PATH"] = _tmp.name
os.environ["TAB_SKIP_SEED"] = "1"
_tmp.close()

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def sample_tab():
    return {
        "title": "G-major open strum",
        "artist": "Workshop Draft",
        "key": "G major",
        "capo": 0,
        "tuning": "E A D G B E",
        "tags": ["exercise", "draft"],
        "content": "e |---3---|\nB |---0---|\nG |---0---|\nD |---0---|\nA |---2---|\nE |---3---|",
    }
