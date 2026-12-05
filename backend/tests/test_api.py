"""Unit and API tests for AI Job Search Agent."""

import sys
from pathlib import Path
from unittest.mock import MagicMock
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.main import app
from app.retrieval.search_service import _min_max_normalize, _tokenize
from app.schemas.job import SearchRequest


def test_password_hashing_and_jwt():
    hashed = hash_password("StrongPass123!")
    assert verify_password("StrongPass123!", hashed)
    assert not verify_password("wrong", hashed)
    token = create_access_token(42, "intern@example.com")
    assert isinstance(token, str) and len(token) > 20


def test_min_max_normalize_and_tokenize():
    assert _min_max_normalize([10.0, 20.0, 30.0]) == [0.0, 0.5, 1.0]
    assert _min_max_normalize([5.0, 5.0]) == [1.0, 1.0]
    assert _min_max_normalize([]) == []
    tokens = _tokenize("Python + FastAPI & PostgreSQL!")
    assert "python" in tokens and "fastapi" in tokens and "postgresql" in tokens


def test_search_request_validation():
    req = SearchRequest(query="Python backend", limit=10, offset=0)
    assert req.mode == "hybrid"


def test_health_endpoint_with_mock_db():
    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    app.dependency_overrides.clear()


def test_protected_endpoints_require_auth():
    client = TestClient(app)
    assert client.get("/preferences/1").status_code == 401
    assert client.get("/saved-jobs/1").status_code == 401
    assert client.get("/search-history/1").status_code == 401
    assert client.post("/agent/chat", json={"message": "hello"}).status_code == 401
