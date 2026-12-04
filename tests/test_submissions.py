from uuid import uuid4

from helpers import (
    client, create_user, auth_headers, admin_headers,
    create_language, create_problem, create_submission, create_test_case
)
from app.submission import MAX_SOURCE_CODE_LENGTH, MAX_PAGE_SIZE


def setup_problem(admin_h, is_visible=True):
    r = create_language(admin_h)
    assert r.status_code == 201, r.text
    r = create_problem(admin_h, is_visible=is_visible)
    assert r.status_code == 201, r.text

    problem_id = r.json()["id"]

    create_test_case(admin_h, problem_id)
    return problem_id


def test_create_submission_as_regular_user():
    h = admin_headers()
    problem_id = setup_problem(h)
    u = create_user()
    r = client.post("/submissions/", json={
        "problem_id": problem_id,
        "language_slug": "python",
        "source_code": "print(1)",
        "user_id": str(uuid4()),
    }, headers=auth_headers())
    assert r.status_code == 201
    body = r.json()
    assert body["problem_id"] == problem_id
    assert body["language_slug"] == "python"
    assert body["source_code"] == "print(1)"
    assert body["user_id"] == u["id"]


def test_create_submission_requires_auth():
    h = admin_headers()
    problem_id = setup_problem(h)
    r = client.post("/submissions/", json={
        "problem_id": problem_id,
        "language_slug": "python",
        "source_code": "print(1)",
    })
    # No token at all: 401 on newer FastAPI versions, 403 on older ones.
    assert r.status_code in (401, 403)


def test_create_submission_missing_problem_returns_404():
    h = admin_headers()
    setup_problem(h)
    assert create_submission(h, str(uuid4())).status_code == 404


def test_create_submission_hidden_problem():
    h = admin_headers()
    problem_id = setup_problem(h, is_visible=False)
    create_user()
    assert create_submission(auth_headers(), problem_id).status_code == 404
    assert create_submission(h, problem_id).status_code == 201


def test_create_submission_disabled_language_returns_404():
    h = admin_headers()
    problem_id = setup_problem(h)
    create_language(h, slug="java", name="Java", judge0_language_id=62, is_enabled=False)
    assert create_submission(h, problem_id, language_slug="java").status_code == 404


def test_create_submission_source_code_length_limits():
    h = admin_headers()
    problem_id = setup_problem(h)
    assert create_submission(h, problem_id, source_code="").status_code == 422
    assert create_submission(h, problem_id, source_code="x" * MAX_SOURCE_CODE_LENGTH).status_code == 201
    assert create_submission(h, problem_id, source_code="x" * (MAX_SOURCE_CODE_LENGTH + 1)).status_code == 422



def test_list_submissions_user_sees_own_admin_sees_all():
    h = admin_headers()
    problem_id = setup_problem(h)
    create_user()
    create_user(username="maria", email="maria@example.com")
    create_submission(auth_headers(), problem_id, source_code="ivan")
    create_submission(auth_headers("maria"), problem_id, source_code="maria")

    mine = client.get("/submissions/", headers=auth_headers()).json()
    assert [s["source_code"] for s in mine] == ["ivan"]

    everything = client.get("/submissions/", headers=h).json()
    assert {s["source_code"] for s in everything} == {"ivan", "maria"}


def test_list_submissions_newest_first_with_pagination():
    h = admin_headers()
    problem_id = setup_problem(h)
    for code in ("print(1)", "print(2)", "print(3)"):
        create_submission(h, problem_id, source_code=code)

    page1 = client.get("/submissions/", params={"limit": 2}, headers=h).json()
    page2 = client.get("/submissions/", params={"limit": 2, "offset": 2}, headers=h).json()
    assert [s["source_code"] for s in page1] == ["print(3)", "print(2)"]
    assert [s["source_code"] for s in page2] == ["print(1)"]


def test_list_submissions_filter_by_problem():
    h = admin_headers()
    first = setup_problem(h)
    second = create_problem(h, title="Other").json()["id"]
    create_test_case(h, second)
    create_submission(h, first, source_code="a")
    create_submission(h, second, source_code="b")

    r = client.get("/submissions/", params={"problem_id": second}, headers=h)
    assert [s["source_code"] for s in r.json()] == ["b"]


def test_list_submissions_invalid_pagination_returns_422():
    create_user()
    h = auth_headers()
    for params in ({"limit": 0}, {"limit": MAX_PAGE_SIZE + 1}, {"offset": -1}):
        assert client.get("/submissions/", params=params, headers=h).status_code == 422


def test_get_submission_access_rules():
    h = admin_headers()
    problem_id = setup_problem(h)
    create_user()
    create_user(username="maria", email="maria@example.com")
    created = create_submission(auth_headers(), problem_id).json()
    url = f"/submissions/{created['id']}"

    assert client.get(url, headers=auth_headers()).json() == created
    assert client.get(url, headers=h).status_code == 200
    assert client.get(url, headers=auth_headers("maria")).status_code == 404
    assert client.get(f"/submissions/{uuid4()}", headers=h).status_code == 404


def test_delete_own_submission():
    h = admin_headers()
    problem_id = setup_problem(h)
    create_user()
    uh = auth_headers()
    created = create_submission(uh, problem_id).json()

    assert client.delete(f"/submissions/{created['id']}", headers=uh).status_code == 204
    assert client.get(f"/submissions/{created['id']}", headers=uh).status_code == 404


def test_delete_other_users_submission_returns_403_but_admin_can():
    h = admin_headers()
    problem_id = setup_problem(h)
    create_user()
    create_user(username="maria", email="maria@example.com")
    created = create_submission(auth_headers(), problem_id).json()
    url = f"/submissions/{created['id']}"

    assert client.delete(url, headers=auth_headers("maria")).status_code == 403
    assert client.delete(url, headers=h).status_code == 204


def test_delete_missing_submission_returns_404():
    create_user()
    assert client.delete(f"/submissions/{uuid4()}", headers=auth_headers()).status_code == 404

