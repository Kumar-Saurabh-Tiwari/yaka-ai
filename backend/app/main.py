import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import assessments, auth, projects, providers, reports, remediations
from app.core.config import get_settings
from app.core.database import SessionLocal, engine
from app.models.assessment import Assessment
from app.models.base import Base
from app.services.assessment_executor import execute_assessment
from sqlalchemy import select


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    async with SessionLocal() as db:
        queued = (await db.execute(select(Assessment).where(Assessment.status == "queued"))).scalars()
        for assessment in queued:
            asyncio.create_task(execute_assessment(assessment.id))
    yield


settings = get_settings()
app = FastAPI(title="YAKA.AI", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(assessments.router)
app.include_router(providers.router)
app.include_router(reports.router)
app.include_router(remediations.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
