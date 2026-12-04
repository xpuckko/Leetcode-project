from uuid import uuid4

from helpers import (
    client, create_user, auth_headers, admin_headers,
    create_language, create_problem, create_test_case, create_submission,
)
from app.submission_result import MAX_TEXT_LENGTH


def create_result(headers, submission_id, test_case_id, **fields):
    return client.post(
        f"/submissions/{submission_id}/results/",
        json={"test_case_id": test_case_id, **fields},
        headers=headers,
    )


def setup_submission(admin_h, submitter_h=None):
    """Returns (problem_id, test_case_id, submission_id)."""
    r = create_language(admin_h)
    assert r.status_code == 201, r.text

    r = create_problem(admin_h)
    assert r.status_code == 201, r.text
    problem_id = r.json()["id"]

    r = create_test_case(admin_h, problem_id)
    assert r.status_code == 201, r.text
    test_case_id = r.json()["id"]

    r = create_submission(submitter_h or admin_h, problem_id)
    assert r.status_code == 201, r.text

    submission_id = r.json()["id"]

    rows = client.get(f"/admin/submissions/{submission_id}/results/", headers=admin_h).json()
    for row in rows:
        assert client.delete(
            f"/submissions/{submission_id}/results/{row['id']}", headers=admin_h
        ).status_code == 204

    return problem_id, test_case_id, submission_id


def test_create_result_as_admin():
    h = admin_headers()
    _, tc, sub = setup_submission(h)
    r = create_result(h, sub, tc, status="accepted", runtime_ms=12, memory_kb=2048, output="3")
    assert r.status_code == 201
    body = r.json()
    assert body["submission_id"] == sub
    assert body["test_case_id"] == tc
    assert body["status"] == "accepted"
    assert body["runtime_ms"] == 12
    assert body["memory_kb"] == 2048
    assert body["output"] == "3"


def test_create_result_defaults_to_pending():
    h = admin_headers()
    _, tc, sub = setup_submission(h)
    r = create_result(h, sub, tc)
    assert r.status_code == 201
    assert r.json()["status"] == "pending"


def test_create_result_requires_admin():
    h = admin_headers()
    _, tc, sub = setup_submission(h)
    create_user()
    assert create_result(auth_headers(), sub, tc).status_code == 403
    assert client.post(f"/submissions/{sub}/results/", json={"test_case_id": tc}).status_code == 401


def test_create_result_not_found_cases():
    h = admin_headers()
    problem_id, tc, sub = setup_submission(h)
    other_problem = create_problem(h, title="Other").json()["id"]
    foreign_tc = create_test_case(h, other_problem).json()["id"]

    assert create_result(h, str(uuid4()), tc).status_code == 404
    assert create_result(h, sub, str(uuid4())).status_code == 404
    assert create_result(h, sub, foreign_tc).status_code == 404


def test_create_duplicate_result_returns_409():
    h = admin_headers()
    _, tc, sub = setup_submission(h)
    create_result(h, sub, tc)
    assert create_result(h, sub, tc, status="accepted").status_code == 409


def test_create_result_validation():
    h = admin_headers()
    _, tc, sub = setup_submission(h)
    assert create_result(h, sub, tc, status="great_success").status_code == 422
    assert create_result(h, sub, tc, runtime_ms=-1).status_code == 422
    assert create_result(h, sub, tc, memory_kb=-1).status_code == 422
    assert create_result(h, sub, tc, output="x" * (MAX_TEXT_LENGTH + 1)).status_code == 422
    assert create_result(h, sub, tc, error_message="x" * (MAX_TEXT_LENGTH + 1)).status_code == 422


def test_list_results_hides_output_from_owner():
    h = admin_headers()
    create_user()
    _, tc, sub = setup_submission(h, submitter_h=auth_headers())
    create_result(h, sub, tc, status="wrong_answer", runtime_ms=5, memory_kb=100,
                  output="secret hidden output", error_message="boom")

    r = client.get(f"/submissions/{sub}/results/", headers=auth_headers())
    assert r.status_code == 200
    assert r.json() == [{
        "test_case_id": tc,
        "status": "wrong_answer",
        "runtime_ms": 5,
        "memory_kb": 100,
        "error_message": "boom",
    }]


def test_list_results_other_users_submission_returns_404():
    h = admin_headers()
    create_user()
    create_user(username="maria", email="maria@example.com")
    _, tc, sub = setup_submission(h, submitter_h=auth_headers())
    create_result(h, sub, tc)

    r = client.get(f"/submissions/{sub}/results/", headers=auth_headers("maria"))
    assert r.status_code == 404


def test_admin_list_results_includes_output():
    h = admin_headers()
    _, tc, sub = setup_submission(h)
    create_result(h, sub, tc, status="accepted", output="3")

    r = client.get(f"/admin/submissions/{sub}/results/", headers=h)
    assert r.status_code == 200
    assert r.json()[0]["output"] == "3"


def test_admin_list_results_as_regular_user_returns_403():
    h = admin_headers()
    create_user()
    _, _, sub = setup_submission(h, submitter_h=auth_headers())
    r = client.get(f"/admin/submissions/{sub}/results/", headers=auth_headers())
    assert r.status_code == 403



def test_patch_result_updates_only_given_fields():
    h = admin_headers()
    _, tc, sub = setup_submission(h)
    result = create_result(h, sub, tc, runtime_ms=10, output="x").json()

    r = client.patch(f"/submissions/{sub}/results/{result['id']}", json={"status": "accepted"}, headers=h)
    assert r.status_code == 200
    assert r.json()["status"] == "accepted"
    assert r.json()["runtime_ms"] == 10
    assert r.json()["output"] == "x"


def test_patch_cannot_change_test_case_or_submission():
    h = admin_headers()
    problem_id, tc, sub = setup_submission(h)
    other_tc = create_test_case(h, problem_id).json()["id"]
    result = create_result(h, sub, tc).json()

    r = client.patch(f"/submissions/{sub}/results/{result['id']}", json={
        "status": "accepted",
        "test_case_id": other_tc,
        "submission_id": str(uuid4()),
    }, headers=h)
    assert r.status_code == 200
    assert r.json()["test_case_id"] == tc
    assert r.json()["submission_id"] == sub


def test_patch_result_errors():
    h = admin_headers()
    problem_id, tc, sub = setup_submission(h)
    other_sub = create_submission(h, problem_id).json()["id"]
    result = create_result(h, sub, tc).json()
    url = f"/submissions/{sub}/results/{result['id']}"

    assert client.patch(url, json={"status": "nope"}, headers=h).status_code == 422
    assert client.patch(f"/submissions/{sub}/results/{uuid4()}", json={"status": "accepted"}, headers=h).status_code == 404
    assert client.patch(f"/submissions/{other_sub}/results/{result['id']}", json={"status": "accepted"}, headers=h).status_code == 404

    create_user()
    assert client.patch(url, json={"status": "accepted"}, headers=auth_headers()).status_code == 403


def test_delete_result():
    h = admin_headers()
    _, tc, sub = setup_submission(h)
    result = create_result(h, sub, tc).json()

    assert client.delete(f"/submissions/{sub}/results/{result['id']}", headers=h).status_code == 204
    assert client.get(f"/admin/submissions/{sub}/results/", headers=h).json() == []


def test_delete_result_errors():
    h = admin_headers()
    problem_id, tc, sub = setup_submission(h)
    other_sub = create_submission(h, problem_id).json()["id"]
    result = create_result(h, sub, tc).json()

    assert client.delete(f"/submissions/{sub}/results/{uuid4()}", headers=h).status_code == 404
    assert client.delete(f"/submissions/{other_sub}/results/{result['id']}", headers=h).status_code == 404

    create_user()
    assert client.delete(f"/submissions/{sub}/results/{result['id']}", headers=auth_headers()).status_code == 403

    