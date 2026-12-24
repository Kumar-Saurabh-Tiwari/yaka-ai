import html
import json
import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.assessment import Assessment
from app.models.finding import Finding
from app.models.project import Project
from app.models.user import User

router = APIRouter(tags=["reports"])

SECRET_PATTERN = re.compile(
    r"(?i)(api[_-]?key|token|secret|password)(\s*[=:]\s*)([^\s,'\"]+)",
)


def redact(text: str) -> str:
    return SECRET_PATTERN.sub(r"\1\2[REDACTED]", text)


async def report_context(
    assessment_id: str,
    db: AsyncSession,
    user: User,
) -> tuple[Project, Assessment, list[Finding]]:
    assessment = await db.scalar(select(Assessment).where(Assessment.id == assessment_id))
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    project = await db.scalar(select(Project).where(Project.id == assessment.project_id, Project.owner_id == user.id))
    if project is None:
        raise HTTPException(status_code=404, detail="Assessment not found")
    result = await db.execute(select(Finding).where(Finding.assessment_id == assessment_id).order_by(Finding.created_at))
    return project, assessment, list(result.scalars())


def report_data(project: Project, assessment: Assessment, findings: list[Finding]) -> dict:
    counts: dict[str, int] = {}
    for finding in findings:
        counts[finding.severity] = counts.get(finding.severity, 0) + 1
    return {
        "project": {"id": project.id, "name": project.name, "description": project.description},
        "assessment": {
            "id": assessment.id,
            "mode": assessment.mode,
            "status": assessment.status,
            "date": datetime.now(timezone.utc).isoformat(),
        },
        "severity_counts": counts,
        "findings": [
            {
                "id": finding.id,
                "title": redact(finding.title),
                "description": redact(finding.description),
                "severity": finding.severity,
                "confidence": finding.confidence,
                "verification_status": finding.verification_status,
                "evidence": redact(finding.evidence),
                "file_path": finding.file_path,
                "line": finding.line,
                "cwe": finding.cwe,
                "owasp": finding.owasp,
            }
            for finding in findings
        ],
        "limitations": [
            "Automated coverage is not guaranteed to be complete.",
            "AI and scanner observations require evidence review.",
        ],
    }


@router.get("/api/reports/{assessment_id}/json")
async def report_json(
    assessment_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project, assessment, findings = await report_context(assessment_id, db, user)
    return report_data(project, assessment, findings)


@router.get("/api/reports/{assessment_id}/markdown")
async def report_markdown(
    assessment_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project, assessment, findings = await report_context(assessment_id, db, user)
    data = report_data(project, assessment, findings)
    lines = [
        "# YAKA.AI Security Assessment Report",
        f"Project: {project.name}",
        f"Assessment: {assessment.id}",
        f"Mode: {assessment.mode}",
        f"Status: {assessment.status}",
        "",
        "## Findings",
    ]
    for finding in data["findings"]:
        lines.extend(
            [
                f"### {finding['title']}",
                f"- Severity: {finding['severity']}",
                f"- Confidence: {finding['confidence']}",
                f"- Verification: {finding['verification_status']}",
                f"- CWE: {finding['cwe'] or 'N/A'}",
                f"- OWASP: {finding['owasp'] or 'N/A'}",
                f"- Evidence: {finding['evidence']}",
                "",
            ]
        )
    lines.extend(["## Limitations", *[f"- {item}" for item in data["limitations"]]])
    return Response("\n".join(lines), media_type="text/markdown")


@router.get("/api/reports/{assessment_id}/sarif")
async def report_sarif(
    assessment_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project, assessment, findings = await report_context(assessment_id, db, user)
    data = report_data(project, assessment, findings)
    sarif = {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [
            {
                "tool": {"driver": {"name": "YAKA.AI", "informationUri": "https://yaka.ai", "rules": []}},
                "results": [
                    {
                        "ruleId": finding["cwe"] or "YAKA-FINDING",
                        "level": "error" if finding["severity"].lower() in {"critical", "high"} else "warning",
                        "message": {"text": finding["description"]},
                        "locations": (
                            [
                                {
                                    "physicalLocation": {
                                        "artifactLocation": {"uri": finding["file_path"] or "unknown"},
                                        "region": {"startLine": finding["line"] or 1},
                                    }
                                }
                            ]
                            if finding["file_path"]
                            else []
                        ),
                        "properties": {
                            "confidence": finding["confidence"],
                            "verificationStatus": finding["verification_status"],
                            "owasp": finding["owasp"],
                        },
                    }
                    for finding in data["findings"]
                ],
            }
        ],
    }
    return Response(
        json.dumps(sarif, indent=2),
        media_type="application/sarif+json",
        headers={"Content-Disposition": f'attachment; filename="yaka-{assessment_id}.sarif"'},
    )


@router.get("/api/reports/{assessment_id}/html")
async def report_html(
    assessment_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project, assessment, findings = await report_context(assessment_id, db, user)
    data = report_data(project, assessment, findings)
    finding_html = "".join(
        f"<article><h2>{html.escape(finding['title'])}</h2>"
        f"<p><b>Severity:</b> {html.escape(finding['severity'])}; "
        f"<b>Confidence:</b> {finding['confidence']}; "
        f"<b>Verification:</b> {html.escape(finding['verification_status'])}</p>"
        f"<p>{html.escape(finding['description'])}</p></article>"
        for finding in data["findings"]
    )
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>YAKA.AI Assessment Report</title></head><body>"
        f"<h1>YAKA.AI Security Assessment Report</h1><p>Project: {html.escape(project.name)}</p>"
        f"<p>Assessment: {assessment.id}; Mode: {html.escape(assessment.mode)}</p>"
        f"{finding_html}<h2>Limitations</h2><ul>"
        + "".join(f"<li>{html.escape(item)}</li>" for item in data["limitations"])
        + "</ul></body></html>"
    )
    return Response(document, media_type="text/html")


def simple_pdf(lines: list[str]) -> bytes:
    escaped = []
    for line in lines[:48]:
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        escaped.append(safe)
    content = "BT /F1 11 Tf 50 790 Td 14 TL\n"
    content += "\n".join(f"({line}) Tj T*" for line in escaped)
    content += "\nET"
    objects = [
        "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj",
        "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj",
        "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] "
        "/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj",
        "4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj",
        f"5 0 obj << /Length {len(content.encode('ascii', errors='replace'))} >> stream\n{content}\nendstream endobj",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj.encode("ascii", errors="replace") + b"\n")
    xref = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())
    pdf.extend(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    )
    return bytes(pdf)


@router.get("/api/reports/{assessment_id}/pdf")
async def report_pdf(
    assessment_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project, assessment, findings = await report_context(assessment_id, db, user)
    data = report_data(project, assessment, findings)
    lines = [
        "YAKA.AI Security Assessment Report",
        f"Project: {project.name}",
        f"Assessment: {assessment.id}",
        f"Mode: {assessment.mode}",
        "",
        "Findings:",
    ]
    lines.extend(
        f"- {finding['title']} [{finding['severity']}] confidence={finding['confidence']}"
        for finding in data["findings"]
    )
    lines.extend(["", "Limitations:", *[f"- {item}" for item in data["limitations"]]])
    return Response(
        simple_pdf(lines),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="yaka-{assessment_id}.pdf"'},
    )
