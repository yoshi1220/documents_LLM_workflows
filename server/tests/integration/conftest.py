"""
Integration test fixtures.
"""
import asyncio
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import database
import tasks
from application.container import build_use_case_container, UseCaseContainer
from llm_strategies import LLMStrategyFactory
from main import app


@pytest.fixture
def stub_llm(monkeypatch):
    """Provide a deterministic LLM strategy for integration tests."""

    class _StubStrategy:
        def generate(self, prompt: str, config: dict) -> str:
            return f"[LLM] {prompt.strip()}"

    def _create_stub(_provider: str):
        return _StubStrategy()

    monkeypatch.setattr(LLMStrategyFactory, "create", _create_stub)
    monkeypatch.setenv("DEFAULT_LLM_PROVIDER", "stub")
    monkeypatch.setenv("DEFAULT_GEMINI_MODEL", "stub-model")
    yield


@pytest.fixture
def test_db(tmp_path, monkeypatch, stub_llm):
    """Set up an isolated SQLite database and upload directory."""
    db_path = tmp_path / "test.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    # Patch database module globals
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", TestingSessionLocal)
    database.Base.metadata.create_all(bind=engine)

    # Ensure Celery task uses the same session factory
    monkeypatch.setattr(tasks, "SessionLocal", TestingSessionLocal)

    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))

    yield TestingSessionLocal

    database.Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session(test_db):
    """Provide a database session for use-case level integration tests."""
    session = test_db()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def use_case_container(db_session) -> UseCaseContainer:
    """Build a use-case container bound to the current session."""
    return build_use_case_container(db_session)


@pytest.fixture
def api_client(test_db, monkeypatch):
    """FastAPI TestClient configured with isolated database and Celery stub."""

    # Stub Celery delay to avoid needing a worker
    def _fake_delay(execution_id: str):
        return SimpleNamespace(id=f"fake-task-{execution_id}")

    monkeypatch.setattr(tasks.execute_workflow_task, "delay", _fake_delay)

    class _SyncASGIClient:
        def __init__(self, app):
            self._transport = httpx.ASGITransport(app=app)
            self._client = httpx.AsyncClient(
                transport=self._transport,
                base_url="http://testserver",
            )

        def request(self, method: str, url: str, **kwargs):
            return asyncio.run(self._client.request(method, url, **kwargs))

        def get(self, url: str, **kwargs):
            return self.request("GET", url, **kwargs)

        def post(self, url: str, **kwargs):
            return self.request("POST", url, **kwargs)

        def close(self):
            asyncio.run(self._client.aclose())

    client = _SyncASGIClient(app)
    try:
        yield client
    finally:
        client.close()


@pytest.fixture
def sample_pdf_path():
    """Path to the sample PDF provided for tests."""
    pdf_dir = (Path(__file__).resolve().parent.parent / "sample_pdfs").resolve()
    pdf_files = list(pdf_dir.glob("*.pdf"))
    if not pdf_files:
        raise RuntimeError(f"No PDF files found under {pdf_dir}")
    return str(pdf_files[0])
