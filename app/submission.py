from datetime import datetime, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from sqlmodel import SQLModel, Field, select

from app.database import SessionDep
from app.user import get_current_user, ensure_self_or_admin, UserModel, Role
from app.languages import get_enabled_language
from app.problems import Problem
from app.test_case import TestCase

router = APIRouter()

# Bounds source code size so huge payloads can't be used to fill the database
# or waste judge time.
MAX_SOURCE_CODE_LENGTH = 64_000
MIN_SOURCE_CODE_LENGTH = 1

# Caps how many submissions one request can return.
MAX_PAGE_SIZE = 100


class SubmissionIn(SQLModel):
    problem_id: UUID
    language_slug: str
    source_code: str = Field(min_length=MIN_SOURCE_CODE_LENGTH, max_length=MAX_SOURCE_CODE_LENGTH)


class Submission(SubmissionIn, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="usermodel.id", index=True, ondelete="CASCADE")
    problem_id: UUID = Field(foreign_key="problem.id", index=True, ondelete="CASCADE")
    language_slug: str = Field(foreign_key="language.slug")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


def get_submission_or_404(session: SessionDep, submission_id: UUID, current_user: UserModel) -> Submission:
    submission = session.get(Submission, submission_id)
    if submission is None:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    if submission.user_id != current_user.id and current_user.role != Role.admin:
        raise HTTPException(status_code=404, detail="Submission not found")
    return submission


@router.post("/submissions/", status_code=201)
def create_submission(
    data: SubmissionIn,
    session: SessionDep,
    background_tasks: BackgroundTasks,
    current_user: UserModel = Depends(get_current_user),
) -> Submission:
    problem = session.get(Problem, data.problem_id)
    if problem is None or (not problem.is_visible and current_user.role != Role.admin):
        raise HTTPException(status_code=404, detail="Problem not found")
    get_enabled_language(session, data.language_slug)

    test_case_ids = session.exec(select(TestCase.id).where(TestCase.problem_id==data.problem_id)).all()

    if not test_case_ids:
        raise HTTPException(status_code=409, detail="Problem has no test cases")

    #Fixes circular importing problem
    from app.judging import add_pending_results, judge_submission

    submission = Submission(**data.model_dump(), user_id=current_user.id)
    session.add(submission)
    add_pending_results(session, submission.id, test_case_ids)
    session.commit()
    session.refresh(submission)

    background_tasks.add_task(judge_submission, submission.id)
    return submission


@router.get("/submissions/")
def list_submissions(
    session: SessionDep,
    problem_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
    current_user: UserModel = Depends(get_current_user),
) -> list[Submission]:
    query = select(Submission)
    if current_user.role != Role.admin:
        query = query.where(Submission.user_id == current_user.id)
    if problem_id is not None:
        query = query.where(Submission.problem_id == problem_id)
    query = query.order_by(Submission.created_at.desc()).offset(offset).limit(limit)
    return session.exec(query).all()


@router.get("/submissions/{submission_id}")
def get_submission(
    submission_id: UUID,
    session: SessionDep,
    current_user: UserModel = Depends(get_current_user),
) -> Submission:
    return get_submission_or_404(session, submission_id, current_user)


@router.delete("/submissions/{submission_id}", status_code=204)
def delete_submission(
    submission_id: UUID,
    session: SessionDep,
    current_user: UserModel = Depends(get_current_user),
) -> None:
    submission = session.get(Submission, submission_id)
    if submission is None:
        raise HTTPException(status_code=404, detail="Submission not found")
    ensure_self_or_admin(current_user, submission.user_id)

    session.delete(submission)
    session.commit()

