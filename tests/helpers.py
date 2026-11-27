
import os
from uuid import UUID

from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlmodel import Session, create_engine
from sqlmodel.pool import StaticPool

from app import user
from app.main import app

load_dotenv()


PASSWORD = os.environ.get("TEST_PASSWORD")
if not PASSWORD:
    raise RuntimeError("Set TEST_PASSWORD in your .env file (at least 15 characters).")
NEW_PASSWORD = PASSWORD + "-new"


test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(test_engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def override_get_session():
    with Session(test_engine) as session:
        yield session


client = TestClient(app)


def create_user(username="ivan", email="ivan@example.com", password=PASSWORD):
    r = client.post("/users/", json={
        "username": username,
        "email": email,
        "password": password,
    })
    assert r.status_code == 201
    return r.json()


def auth_headers(username="ivan", password=PASSWORD):
    r = client.post("/login", json={"username": username, "password": password})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def make_admin(user_id: str) -> None:
    with Session(test_engine) as session:
        db_user = session.get(user.UserModel, UUID(user_id))
        db_user.role = user.Role.admin
        session.add(db_user)
        session.commit()


def admin_headers(username="admin", email="admin@example.com"):
    u = create_user(username=username, email=email)
    make_admin(u["id"])
    return auth_headers(username)


def create_language(headers, slug="python", name="Python", judge0_language_id=71, is_enabled=True):
    return client.post("/languages/", json={
        "slug": slug,
        "name": name,
        "judge0_language_id": judge0_language_id,
        "is_enabled": is_enabled,
    }, headers=headers)


def create_problem(headers, title="Two Sum", is_visible=True):
    """Returns the raw response, so tests can check status codes."""
    return client.post("/problems/", json={
        "title": title,
        "description": "Add two numbers.",
        "time_limit_sec": 2,
        "memory_limit_kb": 128000,
        "difficulty": "easy",
        "is_visible": is_visible,
    }, headers=headers)


def make_problem(headers, title="Two Sum", is_visible=True) -> dict:
    """Creates a problem, asserts it worked and returns the problem as a dict."""
    r = create_problem(headers, title=title, is_visible=is_visible)
    assert r.status_code == 201
    return r.json()


def create_test_case(headers, problem_id, input="1 2", expected_output="3", is_visible=True):
    return client.post(f"/problems/{problem_id}/test-cases/", json={
        "input": input,
        "expected_output": expected_output,
        "is_visible": is_visible,
    }, headers=headers)


def create_submission(headers, problem_id, language_slug="python", source_code="print(1)"):
    return client.post("/submissions/", json={
        "problem_id": problem_id,
        "language_slug": language_slug,
        "source_code": source_code,
    }, headers=headers)
