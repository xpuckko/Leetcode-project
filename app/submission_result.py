from enum import Enum
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy import UniqueConstraint
from sqlalchemy.exc import IntegrityError
from sqlmodel import SQLModel, Field, select

from app.database import SessionDep
from app.user import require_admin, get_current_user, UserModel
from app.test_case import TestCase
from app.submission import Submission, get_submission_or_404

router = APIRouter()

# Bounds output and error text so a program that prints endlessly
# can't be used to fill the database.
MAX_TEXT_LENGTH = 10_000


class ResultStatus(str, Enum):
    pending = "pending"
    accepted = "accepted"
    wrong_answer = "wrong_answer"
    time_limit_exceeded = "time_limit_exceeded"
    memory_limit_exceeded = "memory_limit_exceeded"
    runtime_error = "runtime_error"
    compilation_error = "compilation_error"
    internal_error = "internal_error"


class SubmissionResultIn(SQLModel):
    test_case_id: UUID
    status: ResultStatus = ResultStatus.pending
    runtime_ms: int | None = Field(default=None, ge=0)
    memory_kb: int | None = Field(default=None, ge=0)
    output: str | None = Field(default=None, max_length=MAX_TEXT_LENGTH)
    error_message: str | None = Field(default=None, max_length=MAX_TEXT_LENGTH)


class SubmissionResult(SubmissionResultIn, table=True):
    # One result per test case per submission.
    __table_args__ = (UniqueConstraint("submission_id", "test_case_id"),)

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    submission_id: UUID = Field(foreign_key="submission.id", index=True, ondelete="CASCADE")
    test_case_id: UUID = Field(foreign_key="testcase.id", index=True, ondelete="CASCADE")


class UpdateSubmissionResult(SQLModel):
    status: ResultStatus | None = None
    runtime_ms: int | None = Field(default=None, ge=0)
    memory_kb: int | None = Field(default=None, ge=0)
    output: str | None = Field(default=None, max_length=MAX_TEXT_LENGTH)
    error_message: str | None = Field(default=None, max_length=MAX_TEXT_LENGTH)


# Doesn't include "output", so hidden test case outputs can't be read by users.
class PublicSubmissionResult(SQLModel):
    test_case_id: UUID
    status: ResultStatus
    runtime_ms: int | None
    memory_kb: int | None
    error_message: str | None


def get_result_or_404(session: SessionDep, submission_id: UUID, result_id: UUID) -> SubmissionResult:
    result = session.get(SubmissionResult, result_id)
    if result is None or result.submission_id != submission_id:
        raise HTTPException(status_code=404, detail="Result not found")
    return result


@router.get("/submissions/{submission_id}/results/")
def list_results(
    submission_id: UUID,
    session: SessionDep,
    current_user: UserModel = Depends(get_current_user),
) -> list[PublicSubmissionResult]:
    get_submission_or_404(session, submission_id, current_user)
    return session.exec(
        select(SubmissionResult).where(SubmissionResult.submission_id == submission_id)
    ).all()


@router.get("/admin/submissions/{submission_id}/results/", dependencies=[Depends(require_admin)])
def admin_list_results(submission_id: UUID, session: SessionDep) -> list[SubmissionResult]:
    if session.get(Submission, submission_id) is None:
        raise HTTPException(status_code=404, detail="Submission not found")
    return session.exec(
        select(SubmissionResult).where(SubmissionResult.submission_id == submission_id)
    ).all()


@router.post("/submissions/{submission_id}/results/", status_code=201, dependencies=[Depends(require_admin)])
def create_result(submission_id: UUID, data: SubmissionResultIn, session: SessionDep) -> SubmissionResult:
    submission = session.get(Submission, submission_id)
    if submission is None:
        raise HTTPException(status_code=404, detail="Submission not found")

    # The test case has to belong to the problem that was submitted to.
    test_case = session.get(TestCase, data.test_case_id)
    if test_case is None or test_case.problem_id != submission.problem_id:
        raise HTTPException(status_code=404, detail="Test case not found")

    if session.exec(
        select(SubmissionResult).where(
            SubmissionResult.submission_id == submission_id,
            SubmissionResult.test_case_id == data.test_case_id,
        )
    ).first():
        raise HTTPException(status_code=409, detail="Result for this test case already exists")

    result = SubmissionResult(**data.model_dump(), submission_id=submission_id)
    session.add(result)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="Result for this test case already exists")
    session.refresh(result)
    return result


@router.patch("/submissions/{submission_id}/results/{result_id}", dependencies=[Depends(require_admin)])
def update_result(
    submission_id: UUID,
    result_id: UUID,
    data: UpdateSubmissionResult,
    session: SessionDep,
) -> SubmissionResult:
    result = get_result_or_404(session, submission_id, result_id)

    result.sqlmodel_update(data.model_dump(exclude_none=True))
    session.add(result)
    session.commit()
    session.refresh(result)
    return result


@router.delete("/submissions/{submission_id}/results/{result_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_result(submission_id: UUID, result_id: UUID, session: SessionDep) -> None:
    result = get_result_or_404(session, submission_id, result_id)
    session.delete(result)
    session.commit()
