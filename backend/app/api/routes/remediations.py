from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.integrations.llm.ollama_client import generate_ollama
from app.models.assessment import Assessment
from app.models.finding import Finding
from app.models.project import Project
from app.models.remediation import Remediation
from app.models.user import User

router = APIRouter(tags=["remediation"])


async def owned_finding(db: AsyncSession, finding_id: str, user: User) -> Finding:
    finding = await db.scalar(select(Finding).where(Finding.id == finding_id))
    if finding is None:
        raise HTTPException(status_code=404, detail="Finding not found")
    assessment = await db.scalar(select(Assessment).where(Assessment.id == finding.assessment_id))
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    project = await db.scalar(select(Project).where(Project.id == assessment.project_id, Project.owner_id == user.id))
    if project is None:
        raise HTTPException(status_code=404, detail="Finding not found")
    return finding


@router.post("/api/findings/{finding_id}/remediate")
async def remediate_finding(
    finding_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    finding = await owned_finding(db, finding_id, user)
    prompt = (
        "Act as a security remediation assistant. Review the finding and propose a safe fix. "
        "Do not claim the vulnerability is confirmed beyond the supplied evidence. "
        "Return concise sections labeled ROOT_CAUSE, ORIGINAL_CODE, SUGGESTED_CODE, RATIONALE. "
        f"\nTitle: {finding.title}\nDescription: {finding.description}\nEvidence: {finding.evidence}"
    )
    try:
        result = await generate_ollama(prompt)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Ollama remediation request failed: {exc}") from exc

    text = result["response"]
    sections: dict[str, str] = {}
    current = "RATIONALE"
    for line in text.splitlines():
        label = next((name for name in ("ROOT_CAUSE", "ORIGINAL_CODE", "SUGGESTED_CODE", "RATIONALE") if line.strip().upper().startswith(name)), None)
        if label:
            current = label
            sections[current] = line.split(":", 1)[1].strip() if ":" in line else ""
        else:
            sections[current] = (sections.get(current, "") + "\n" + line).strip()

    remediation = Remediation(
        finding_id=finding.id,
        owner_id=user.id,
        root_cause=sections.get("ROOT_CAUSE") or "AI output did not provide a labeled root cause.",
        original_code=sections.get("ORIGINAL_CODE") or "",
        suggested_code=sections.get("SUGGESTED_CODE") or text,
        rationale=sections.get("RATIONALE") or "See generated response.",
        status="pending_approval",
    )
    db.add(remediation)
    await db.commit()
    await db.refresh(remediation)
    return {
        "id": remediation.id,
        "finding_id": remediation.finding_id,
        "root_cause": remediation.root_cause,
        "original_code": remediation.original_code,
        "suggested_code": remediation.suggested_code,
        "rationale": remediation.rationale,
        "status": remediation.status,
    }


@router.get("/api/findings/{finding_id}/remediations")
async def list_remediations(
    finding_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    await owned_finding(db, finding_id, user)
    records = (await db.execute(select(Remediation).where(Remediation.finding_id == finding_id).order_by(Remediation.created_at.desc()))).scalars()
    return [
        {
            "id": record.id,
            "finding_id": record.finding_id,
            "root_cause": record.root_cause,
            "original_code": record.original_code,
            "suggested_code": record.suggested_code,
            "rationale": record.rationale,
            "status": record.status,
        }
        for record in records
    ]


@router.post("/api/findings/{finding_id}/remediations/{remediation_id}/approve")
async def approve_remediation(
    finding_id: str,
    remediation_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    await owned_finding(db, finding_id, user)
    remediation = await db.scalar(select(Remediation).where(Remediation.id == remediation_id, Remediation.finding_id == finding_id))
    if remediation is None:
        raise HTTPException(status_code=404, detail="Remediation not found")
    remediation.status = "approved"
    await db.commit()
    await db.refresh(remediation)
    return {"id": remediation.id, "status": remediation.status}
