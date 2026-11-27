from helpers import (
    client, create_user, auth_headers, admin_headers, create_language,
)


def test_create_language_as_admin():
    r = create_language(admin_headers())
    assert r.status_code == 201
    assert r.json() == {
        "slug": "python",
        "name": "Python",
        "judge0_language_id": 71,
        "is_enabled": True,
    }


def test_create_language_as_regular_user_returns_403():
    create_user()
    r = create_language(auth_headers())
    assert r.status_code == 403


def test_create_duplicate_slug_returns_409():
    h = admin_headers()
    create_language(h)
    r = create_language(h, name="Other", judge0_language_id=99)
    assert r.status_code == 409


def test_create_duplicate_name_differing_only_in_case_returns_409():
    h = admin_headers()
    create_language(h)
    r = create_language(h, slug="python2", name="PYTHON", judge0_language_id=99)
    assert r.status_code == 409


def test_create_duplicate_judge0_id_returns_409():
    h = admin_headers()
    create_language(h)
    r = create_language(h, slug="python2", name="Python 2", judge0_language_id=71)
    assert r.status_code == 409


def test_create_invalid_slug_returns_422():
    r = create_language(admin_headers(), slug="BAD SLUG!")
    assert r.status_code == 422


def test_list_languages_hides_disabled_and_internal_fields():
    h = admin_headers()
    create_language(h)
    create_language(h, slug="java", name="Java", judge0_language_id=62, is_enabled=False)
    r = client.get("/languages/")
    assert r.status_code == 200
    assert r.json() == [{"slug": "python", "name": "Python"}]


def test_get_disabled_language_returns_404():
    create_language(admin_headers(), is_enabled=False)
    r = client.get("/languages/python")
    assert r.status_code == 404


def test_admin_list_includes_disabled_languages():
    h = admin_headers()
    create_language(h)
    create_language(h, slug="java", name="Java", judge0_language_id=62, is_enabled=False)
    r = client.get("/admin/languages/", headers=h)
    assert r.status_code == 200
    assert {l["slug"] for l in r.json()} == {"python", "java"}


def test_patch_language_changes_name_only():
    h = admin_headers()
    create_language(h)
    r = client.patch("/languages/python", json={"name": "Python 3"}, headers=h)
    assert r.status_code == 200
    assert r.json()["name"] == "Python 3"
    assert r.json()["judge0_language_id"] == 71


def test_patch_cannot_change_slug():
    h = admin_headers()
    create_language(h)
    r = client.patch("/languages/python", json={"slug": "hacked", "name": "Python 3"}, headers=h)
    assert r.status_code == 200
    assert r.json()["slug"] == "python"


def test_patch_duplicate_name_returns_409():
    h = admin_headers()
    create_language(h)
    create_language(h, slug="java", name="Java", judge0_language_id=62)
    r = client.patch("/languages/java", json={"name": "python"}, headers=h)
    assert r.status_code == 409


def test_patch_missing_language_returns_404():
    r = client.patch("/languages/nope", json={"name": "X"}, headers=admin_headers())
    assert r.status_code == 404


def test_patch_language_as_regular_user_returns_403():
    create_language(admin_headers())
    create_user()
    r = client.patch("/languages/python", json={"name": "X"}, headers=auth_headers())
    assert r.status_code == 403

    