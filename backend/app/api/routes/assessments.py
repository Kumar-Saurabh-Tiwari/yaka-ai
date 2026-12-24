import io
import json
import shutil
import zipfile
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.assessment import Assessment
from app.models.authorized_target import AuthorizedTarget
from app.models.finding import Finding
from app.models.project import Project
from app.models.user import User
from app.schemas.assessment import (
    AssessmentCreate,
    AssessmentResponse,
    FindingResponse,
    TargetCreate,
    TargetResponse,
)
from app.services.assessment_executor import execute_assessment

router = APIRouter(tags=["assessment"])


@router.post("/api/projects/{project_id}/codebase-upload", response_model=TargetResponse, status_code=status.HTTP_201_CREATED)
async def upload_codebase_target(
    project_id: str,
    archive: UploadFile = File(...),
    owner_reference: str = Form(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AuthorizedTarget:
    project = await db.scalar(select(Project).where(Project.id == project_id, Project.owner_id == user.id))
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    if not archive.filename or not archive.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Codebase archive must be a ZIP file")

    target = AuthorizedTarget(
        project_id=project_id,
        kind="codebase",
        locator="pending",
        authorization_confirmed=True,
        owner_reference=owner_reference,
        scope="{}",
    )
    db.add(target)
    await db.flush()

    archive_bytes = await archive.read()
    if len(archive_bytes) > 500 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Codebase archive exceeds 500 MB")
    try:
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as zipped:
            destination = Path("/var/lib/yaka/codebases") / target.id
            destination.mkdir(parents=True, exist_ok=True)
            for member in zipped.infolist():
                member_path = Path(member.filename)
                if member_path.is_absolute() or ".." in member_path.parts:
                    shutil.rmtree(destination, ignore_errors=True)
                    raise HTTPException(status_code=400, detail="Archive contains unsafe paths")
                output = destination / member.filename
                if member.is_dir():
                    output.mkdir(parents=True, exist_ok=True)
                    continue
                output.parent.mkdir(parents=True, exist_ok=True)
                with zipped.open(member) as source, output.open("wb") as target_file:
                    shutil.copyfileobj(source, target_file)
    except zipfile.BadZipFile as exc:
        raise HTTPException(status_code=400, detail="Invalid ZIP archive") from exc

    target.locator = f"/var/lib/yaka/codebases/{target.id}"
    await db.commit()
    await db.refresh(target)
    return target


@router.post("/api/projects/{project_id}/targets", response_model=TargetResponse, status_code=status.HTTP_201_CREATED)
async def create_target(
    project_id: str,
    payload: TargetCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AuthorizedTarget:
    project = await db.scalar(select(Project).where(Project.id == project_id, Project.owner_id == user.id))
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    if not payload.authorization_confirmed:
        raise HTTPException(status_code=400, detail="Explicit target authorization is required")
    target = AuthorizedTarget(
        project_id=project_id,
        kind=payload.kind,
        locator=payload.locator,
        authorization_confirmed=True,
        owner_reference=payload.owner_reference,
        scope=json.dumps(payload.scope),
    )
    db.add(target)
    await db.commit()
    await db.refresh(target)
    return target


@router.post("/api/projects/{project_id}/assessments", response_model=AssessmentResponse, status_code=status.HTTP_201_CREATED)
async def create_assessment(
    project_id: str,
    payload: AssessmentCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Assessment:
    project = await db.scalar(select(Project).where(Project.id == project_id, Project.owner_id == user.id))
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    target = await db.scalar(
        select(AuthorizedTarget).where(
            AuthorizedTarget.id == payload.target_id,
            AuthorizedTarget.project_id == project_id,
            AuthorizedTarget.authorization_confirmed.is_(True),
        )
    )
    if target is None:
        raise HTTPException(status_code=400, detail="Authorized target not found")
    if target.kind not in {"repository", "codebase"}:
        raise HTTPException(
            status_code=400,
            detail=f"Real assessment execution is not implemented for target kind '{target.kind}'. Use repository or uploaded codebase.",
        )
    assessment = Assessment(project_id=project_id, target_id=target.id, mode=payload.mode, status="queued")
    db.add(assessment)
    await db.commit()
    await db.refresh(assessment)
    background_tasks.add_task(execute_assessment, assessment.id)
    return assessment


@router.get("/api/projects/{project_id}/assessments", response_model=list[AssessmentResponse])
async def list_assessments(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Assessment]:
    project = await db.scalar(select(Project).where(Project.id == project_id, Project.owner_id == user.id))
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    result = await db.execute(select(Assessment).where(Assessment.project_id == project_id).order_by(Assessment.created_at.desc()))
    return list(result.scalars())


@router.get("/api/assessments/{assessment_id}/findings", response_model=list[FindingResponse])
async def list_findings(
    assessment_id: str,
    severity: str | None = Query(default=None),
    owasp: str | None = Query(default=None),
    cwe: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Finding]:
    assessment = await db.scalar(select(Assessment).where(Assessment.id == assessment_id))
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    project = await db.scalar(select(Project).where(Project.id == assessment.project_id, Project.owner_id == user.id))
    if project is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    statement = select(Finding).where(Finding.assessment_id == assessment_id)
    if severity:
        statement = statement.where(Finding.severity == severity)
    if owasp:
        statement = statement.where(Finding.owasp == owasp)
    if cwe:
        statement = statement.where(Finding.cwe == cwe)
    if search:
        pattern = f"%{search}%"
        statement = statement.where(Finding.title.ilike(pattern) | Finding.description.ilike(pattern))
    statement = statement.order_by(Finding.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(statement)
    return list(result.scalars())


@router.post("/api/scans/{assessment_id}/cancel", response_model=AssessmentResponse)
async def cancel_assessment(
    assessment_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Assessment:
    assessment = await db.scalar(select(Assessment).where(Assessment.id == assessment_id))
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    project = await db.scalar(select(Project).where(Project.id == assessment.project_id, Project.owner_id == user.id))
    if project is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    if assessment.status in {"completed", "failed", "cancelled"}:
        return assessment
    assessment.status = "cancelled"
    assessment.progress = assessment.progress
    await db.commit()
    await db.refresh(assessment)
    return assessment


@router.get("/api/scans/{assessment_id}/activity")
async def assessment_activity(
    assessment_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    assessment = await db.scalar(select(Assessment).where(Assessment.id == assessment_id))
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    project = await db.scalar(select(Project).where(Project.id == assessment.project_id, Project.owner_id == user.id))
    if project is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    try:
        stored = json.loads(assessment.activity or "[]")
    except json.JSONDecodeError:
        stored = []
    if stored:
        return [
            {
                "assessment_id": assessment.id,
                "status": assessment.status,
                "progress": assessment.progress,
                "message": item.get("message", f"Assessment is {assessment.status}") if isinstance(item, dict) else str(item),
            }
            for item in stored[-20:]
        ]
    return [
        {
            "assessment_id": assessment.id,
            "status": assessment.status,
            "progress": assessment.progress,
            "message": f"Assessment is {assessment.status}",
        }
    ]
