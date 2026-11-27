# Online Judge API

A FastAPI backend for an online coding judge. Users register, log in, browse programming problems and submit solutions. Admins manage problems, test cases and the supported languages. Running submissions through Judge0 is planned but not implemented yet.

> Work in progress: submissions are stored but not judged yet (see [Known limitations](#known-limitations--todo)).

## Features

- User registration and login with JWT authentication
- Roles (`user`, `admin`) with access checks; passwords hashed with a modern algorithm
- Problems with difficulty, time/memory limits and visibility (`is_visible`); hidden problems are only visible to admins
- Test cases per problem; hidden test cases are never shown to regular users
- Language catalog (with the matching Judge0 language ID), managed by admins
- Submissions with pagination, filtering by problem, and owner-only access
- Per-test-case submission results; outputs are hidden from regular users
- SQLite database through SQLModel (`leetcode.db`)
- Automated test suite with pytest

## Requirements

- Python
- Packages listed in `requirements.txt`

## Project structure

```
app/                  application code
  main.py             app setup and router registration
  auth.py             JWT creation and validation
  database.py         engine, session dependency
  user.py             users, login, roles
  languages.py        language catalog
  problems.py         problems
  test_case.py        test cases for problems
  submission.py       submissions
  submission_result.py  per-test-case results
tests/                pytest suite
  conftest.py         database reset fixture (runs before every test)
  helpers.py          shared test helpers
pytest.ini            pytest configuration
```

## Setup

```bash
git clone https://github.com/xpuckko/Leetcode-project.git
cd Leetcode-project
python -m venv .venv
.venv\Scripts\activate        # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

Create a `.env` file in the project root (never commit it):

```
SECRET_KEY=<long random string>
TEST_PASSWORD=<test password, at least 15 characters>
ADMIN_PASSWORD=<optional, password for the first admin account>
```

Generate a key or password with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

| Variable | Used for |
|----------|----------|
| `SECRET_KEY` | Signing JWT tokens (required) |
| `TEST_PASSWORD` | Password for users created by the tests (required to run tests, min 15 characters) |
| `ADMIN_PASSWORD` | Creates the first admin account (`admin`) at startup if none exists |

## Run

Run from the project root:

```bash
uvicorn app.main:app --reload
```

Interactive docs: http://127.0.0.1:8000/docs

The SQLite database file `leetcode.db` is created in the folder you start the server from.

## Test

```bash
pytest -v
```

Tests use an in-memory database, so they never touch `leetcode.db`.

## Endpoints

Every endpoint is also documented and testable at `/docs`.

### Authentication

Log in with `POST /login` to get a token, then send it with each request:

```
Authorization: Bearer <access_token>
```

In `/docs`, click **Authorize** and paste the token. Tokens expire after 30 minutes.

**Access levels:** *public* needs no login. *user* needs any logged-in account. *owner* means the resource must belong to you. *admin* is only for accounts with the `admin` role.

### Users

| Endpoint | Access | What it does |
|----------|--------|--------------|
| `POST /users/` | public | Registers an account (`username`, `email`, `password`). Emails are stored in lowercase. Returns 409 if the username or email is already taken. |
| `POST /login` | public | Checks `username` and `password` and returns a JWT `access_token`. Returns 401 for wrong credentials. |
| `GET /users/me` | user | Returns your own profile. |
| `GET /users/` | admin | Lists all users. |
| `GET /users/{id}` | owner or admin | Returns one user's profile. Other users get 403. |
| `PATCH /users/{id}` | owner or admin | Updates any of `username`, `email` or `password`. Only send the fields you want to change. |
| `DELETE /users/{id}` | owner or admin | Deletes the account along with its submissions. |

### Languages

Languages are the programming languages users can submit in. Each one stores the matching Judge0 language ID.

| Endpoint | Access | What it does |
|----------|--------|--------------|
| `GET /languages/` | public | Lists enabled languages (`slug` and `name`). |
| `GET /languages/{slug}` | public | Returns one enabled language. Disabled languages return 404. |
| `GET /admin/languages/` | admin | Lists all languages, including disabled ones and their Judge0 IDs. |
| `POST /languages/` | admin | Adds a language: `slug` (lowercase letters, digits, hyphens), `name`, `judge0_language_id` and `is_enabled`. Returns 409 for a duplicate slug, name or Judge0 ID. |
| `PATCH /languages/{slug}` | admin | Changes the name, Judge0 ID or enabled flag. The slug can't be changed. |

### Problems

| Endpoint | Access | What it does |
|----------|--------|--------------|
| `GET /problems/` | user | Lists problems. Filter with `?difficulty=easy\|medium\|hard`. Regular users only see visible problems. |
| `GET /problems/{id}` | user | Returns one problem. A hidden problem returns 404 for regular users. |
| `POST /problems/` | admin | Creates a problem: `title`, `description`, `difficulty`, `time_limit_sec` (up to 15), `memory_limit_kb` (up to 512,000) and `is_visible` (hidden by default). |
| `PUT /problems/{id}` | admin | Replaces all fields of a problem. |
| `DELETE /problems/{id}` | admin | Deletes a problem along with its test cases and submissions. |

### Test cases

Test cases are the inputs and expected outputs a solution is checked against. A test case is either *visible* (shown to users as an example) or *hidden* (only used for judging).

| Endpoint | Access | What it does |
|----------|--------|--------------|
| `GET /problems/{id}/test-cases/` | user | Lists only the visible test cases of a problem (`id`, `input`, `expected_output`). Returns 404 for hidden problems. |
| `GET /admin/problems/{id}/test-cases/` | admin | Lists all test cases, including hidden ones. |
| `GET /problems/{id}/test-cases/{test_case_id}` | admin | Returns one test case. |
| `POST /problems/{id}/test-cases/` | admin | Adds a test case: `input`, `expected_output` and `is_visible` (hidden by default). |
| `PATCH /problems/{id}/test-cases/{test_case_id}` | admin | Updates any of the fields, for example to hide or show a test case. |
| `DELETE /problems/{id}/test-cases/{test_case_id}` | admin | Deletes a test case. |

### Submissions

A submission is a user's solution: source code for one problem in one language. The owner is taken from the login token and can't be set in the request.

| Endpoint | Access | What it does |
|----------|--------|--------------|
| `POST /submissions/` | user | Submits `problem_id`, `language_slug` and `source_code` (1 to 64,000 characters). Returns 404 if the problem is hidden or doesn't exist, or the language is disabled or doesn't exist. |
| `GET /submissions/` | user | Lists your submissions, newest first (admins see everyone's). Supports `problem_id`, `limit` (1 to 100, default 50) and `offset` for paging. |
| `GET /submissions/{id}` | owner or admin | Returns one submission. Other users get 404, so the ID isn't revealed. |
| `DELETE /submissions/{id}` | owner or admin | Deletes a submission along with its results. |

### Submission results

A result is the outcome of running a submission against one test case. Status values: `pending`, `accepted`, `wrong_answer`, `time_limit_exceeded`, `memory_limit_exceeded`, `runtime_error`, `compilation_error`, `internal_error`.

| Endpoint | Access | What it does |
|----------|--------|--------------|
| `GET /submissions/{id}/results/` | owner or admin | Lists the results of a submission: test case, status, runtime, memory and error message. Program output is left out, so hidden test cases can't be read. |
| `GET /admin/submissions/{id}/results/` | admin | Same list, including the program `output`. |
| `POST /submissions/{id}/results/` | admin | Records a result for one test case. The test case must belong to the submitted problem, and each test case can only have one result (409 otherwise). Judge0 will use this once it's integrated. |
| `PATCH /submissions/{id}/results/{result_id}` | admin | Updates a result's status, runtime, memory, output or error message. |
| `DELETE /submissions/{id}/results/{result_id}` | admin | Deletes a result. |


## Validation limits

- Username 3-30 characters; password 15-128 characters
- Source code up to 64,000 characters
- Problem limits are capped to what Judge0 accepts by default: time up to 15 s, memory up to 512,000 KB
- Submission lists return at most 100 items per request

## Known limitations / TODO

- **Judge0 integration not implemented.** Submissions are saved but not executed, and results are currently only created through the admin endpoints.
- No database migrations: after changing a model, delete `leetcode.db` so the tables are recreated
- Planned: background judging, mapping Judge0 statuses to result statuses