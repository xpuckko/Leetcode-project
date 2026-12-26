import base64
import os
import time
from uuid import UUID

import httpx
import json
import logging
from dotenv import load_dotenv
from sqlmodel import Session, select

from app.database import engine
from app.languages import Language
from app.problems import Problem
from app.submission import Submission
from app.submission_result import MAX_TEXT_LENGTH, ResultStatus, SubmissionResult
from app.test_case import TestCase

load_dotenv()

JUDGE0_URL = os.environ.get("JUDGE0_URL", "http://localhost:2358")
JUDGE0_AUTH_TOKEN = os.environ.get("JUDGE0_AUTH_TOKEN")
HEADERS = {"X-Auth-Token": JUDGE0_AUTH_TOKEN} if JUDGE0_AUTH_TOKEN else {}

# Judge0's default MAX_SUBMISSION_BATCH_SIZE is 20.
BATCH_SIZE = 20
INTERVAL_SEC = 0.5
# Judge0's default MAX_WALL_TIME_LIMIT is 20s. Judge0 rejects anything above its caps.
MAX_WALL_TIME_SEC = 20

BASE_TIMEOUT_SEC = 30

# Judge0 status ids: 1 in queue, 2 processing, 3 accepted, 4 wrong answer,
# 5 time limit exceeded, 6 compilation error, 7-12 runtime errors,
# 13 internal error, 14 exec format error.
STILL_RUNNING = (1, 2)

MAX_ERROR_LEN = 500

logger = logging.getLogger(__name__)

def map_status(status_id: int) -> ResultStatus:
    if status_id == 3:
        return ResultStatus.accepted
    if status_id == 4:
        return ResultStatus.wrong_answer
    if status_id == 5:
        return ResultStatus.time_limit_exceeded
    if status_id == 6:
        return ResultStatus.compilation_error
    if 7 <= status_id <= 12:
        return ResultStatus.runtime_error
    return ResultStatus.internal_error

def _describe_judge_error(e: Exception, batch_no: int | None = None, total_batches: int | None = None) -> str:
    where = f" (batch {batch_no}/{total_batches})" if batch_no is not None else ""

    if isinstance(e, httpx.TimeoutException):
        msg = f"Judge0 timed out{where}: {type(e).__name__}. The judge may be overloaded; try again."
    elif isinstance(e, httpx.ConnectError):
        msg = f"Could not connect to Judge0{where}. The judge service may be down."
    elif isinstance(e, httpx.HTTPStatusError):
        body = e.response.text[:200].replace("\n", " ")
        msg = f"Judge0 returned HTTP {e.response.status_code}{where}: {body}"
    elif isinstance(e, httpx.RequestError):
        msg = f"Network error talking to Judge0{where}: {type(e).__name__}: {e}"
    elif isinstance(e, (json.JSONDecodeError, KeyError, TypeError)):
        msg = f"Unexpected response format from Judge0{where}: {type(e).__name__}: {e}"
    else:
        msg = f"Internal judge failure{where}: {type(e).__name__}: {e}"

    return msg[:MAX_ERROR_LEN]


def _b64(text: str) -> str:
    return base64.b64encode(text.encode()).decode()


def _unb64(text: str | None) -> str | None:
    if not text:
        return None
    return base64.b64decode(text).decode(errors="replace")[:MAX_TEXT_LENGTH]


def add_pending_results(session: Session, submission_id: UUID, test_case_ids: list[UUID]) -> None:
    for test_case_id in test_case_ids:
        session.add(SubmissionResult(submission_id=submission_id, test_case_id=test_case_id))


def judge_submission(submission_id: UUID) -> None:
    with Session(engine) as session:
        submission = session.get(Submission, submission_id)
        if submission is None:
            return
        language = session.get(Language, submission.language_slug)
        problem = session.get(Problem, submission.problem_id)
        results = session.exec(
            select(SubmissionResult).where(
                SubmissionResult.submission_id == submission_id,
                SubmissionResult.status == ResultStatus.pending,
            )
        ).all()
        test_cases = {
            tc.id: tc
            for tc in session.exec(select(TestCase).where(TestCase.problem_id == submission.problem_id))
        }

        batch_no = None
        total_batches = (len(results) + BATCH_SIZE - 1) // BATCH_SIZE

        try:
            with httpx.Client(base_url=JUDGE0_URL, headers=HEADERS, timeout=BASE_TIMEOUT_SEC) as client:
                for i in range(0, len(results), BATCH_SIZE):
                    batch_no = i // BATCH_SIZE + 1
                    batch = results[i:i + BATCH_SIZE]
                    compile_error = _judge_batch(client, session, submission, language, problem, batch, test_cases)
                    if compile_error is not None:
                        for r in results[i + BATCH_SIZE:]:
                            r.status = ResultStatus.compilation_error
                            r.error_message = compile_error
                            session.add(r)
                        session.commit()
                        break
        except Exception as e:
            logger.exception(
                "Judging failed for submission %s at batch %s/%s",
                submission_id, batch_no, total_batches,
            )
            try:
                session.rollback()
                error_message = _describe_judge_error(e, batch_no, total_batches)

                still_pending = session.exec(
                    select(SubmissionResult).where(
                        SubmissionResult.submission_id == submission_id,
                        SubmissionResult.status == ResultStatus.pending,
                    ) 
                ).all()
                for r in still_pending:
                    r.status = ResultStatus.internal_error
                    r.error_message = error_message
                    session.add(r)
                session.commit()
            except Exception:
                logger.exception("Could not record failure for submission %s", submission_id)


def _judge_batch(client, session, submission, language, problem, results, test_cases) -> str | None:
    wall_limit = min(problem.time_limit_sec * 2 + 1, MAX_WALL_TIME_SEC)
    payload = {
        "submissions": [
            {
                "language_id": language.judge0_language_id,
                "source_code": _b64(submission.source_code),
                "stdin": _b64(test_cases[r.test_case_id].input),
                "expected_output": _b64(test_cases[r.test_case_id].expected_output),
                "cpu_time_limit": problem.time_limit_sec,
                "wall_time_limit": wall_limit,
                "memory_limit": problem.memory_limit_kb,
            }
            for r in results
        ]
    }
    resp = client.post("/submissions/batch", params={"base64_encoded": "true"}, json=payload)
    resp.raise_for_status()
    tokens = [item["token"] for item in resp.json()]
    by_token = dict(zip(tokens, results))

    deadline = time.monotonic() + BASE_TIMEOUT_SEC + wall_limit * len(results)
    pending = set(tokens)
    compile_error: str | None = None

    while pending and time.monotonic() < deadline:
        time.sleep(INTERVAL_SEC)
        resp = client.get(
            "/submissions/batch",
            params={
                "tokens": ",".join(pending),
                "base64_encoded": "true",
                "fields": "token,status,time,memory,stdout,stderr,compile_output,message",
            },
        )
        resp.raise_for_status()
        for item in resp.json()["submissions"]:
            status_id = item["status"]["id"]
            if status_id in STILL_RUNNING:
                continue
            r = by_token[item["token"]]
            r.status = map_status(status_id)
            t = item.get("time")
            r.runtime_ms =round(float(t) * 1000) if t is not None else None
            r.memory_kb = item.get("memory")
            r.output = _unb64(item.get("stdout"))
            r.error_message = (
                _unb64(item.get("compile_output"))
                or _unb64(item.get("stderr"))
                or _unb64(item.get("message"))
            )
            if r.status == ResultStatus.compilation_error and compile_error is None:
                compile_error = r.error_message or "Compilation error"
            session.add(r)
            pending.discard(item["token"])
        session.commit()

    for token in pending:
        r = by_token[token]
        r.status = ResultStatus.internal_error
        r.error_message = "Timed out waiting for the judge"
        session.add(r)
    session.commit()
    return compile_error

