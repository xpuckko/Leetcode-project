from contextlib import asynccontextmanager

from fastapi import FastAPI

from database import create_db_and_tables
import problems
import user
import languages
import test_case
import submission
import submission_result

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app = FastAPI(lifespan=lifespan)

app.include_router(problems.router)
app.include_router(user.router)
app.include_router(languages.router)
app.include_router(test_case.router)
app.include_router(submission.router)
app.include_router(submission_result.router)