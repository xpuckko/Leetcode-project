"""pytest loads this file automatically; fixtures here apply to every test file."""
import pytest
from sqlmodel import SQLModel

from app.database import get_session
from helpers import test_engine, override_get_session
from app.main import app


@pytest.fixture(autouse=True)
def reset_db(monkeypatch):
    monkeypatch.setattr("app.judging.judge_submission", lambda submission_id: None)
    SQLModel.metadata.drop_all(test_engine)
    SQLModel.metadata.create_all(test_engine)
    app.dependency_overrides[get_session] = override_get_session
    yield
    app.dependency_overrides.pop(get_session, None)
    SQLModel.metadata.drop_all(test_engine)
