from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import create_db_and_tables
from app import problems
from app import user
from app import languages
from app import test_case
from app import submission
from app import submission_result
from app.user import seed_admin

from fastapi.middleware.cors import CORSMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    seed_admin()
    yield

app = FastAPI(title="Verdict API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(problems.router)
app.include_router(user.router)
app.include_router(languages.router)
app.include_router(test_case.router)
app.include_router(submission.router)
app.include_router(submission_result.router)