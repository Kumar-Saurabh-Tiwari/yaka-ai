import asyncio
import json
import logging
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.assessment import Assessment
from app.models.finding import Finding
from app.scanners.base import ScannerUnavailable, run_scanner

logger = logging.getLogger(__name__)


def _severity(value: str | None) -> str:
    normalized = (value or "").lower()
    if normalized in {"critical", "high", "medium", "low", "info"}:
        return normalized
    if normalized == "error":
        return "high"
    if normalized == "warning":
        return "medium"
    return "low"


async def _clone_repository(url: str, destination: Path) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"https", "http"} or parsed.hostname in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Repository URL must use HTTP(S) and must not reference localhost")
    process = await asyncio.create_subprocess_exec(
        "git",
        "clone",
        "--depth",
        "1",
        url,
        str(destination),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=180)
    if process.returncode != 0:
        raise RuntimeError((stderr or stdout).decode("utf-8", errors="replace").strip() or "Git clone failed")
    return "repository cloned"


async def execute_assessment(assessment_id: str) -> None:
    async with SessionLocal() as db:
        assessment = await db.scalar(select(Assessment).where(Assessment.id == assessment_id))
        if assessment is None:
            return
        if assessment.status == "cancelled":
            return
        assessment.status = "running"
        assessment.progress = 10
        await db.commit()

    from app.models.authorized_target import AuthorizedTarget

    workspace: Path | None = None
    try:
        async with SessionLocal() as db:
            assessment = await db.scalar(select(Assessment).where(Assessment.id == assessment_id))
            if assessment is None:
                return
            target = await db.scalar(select(AuthorizedTarget).where(AuthorizedTarget.id == assessment.target_id))
            if target is None or target.kind not in {"repository", "codebase"}:
                kind = target.kind if target is not None else "unknown"
                raise ValueError(
                    f"Real assessment execution is not implemented for target kind '{kind}'. "
                    "Use repository or uploaded codebase."
                )

            assessment.progress = 20
            assessment.activity = json.dumps([{"status": "running", "message": "Preparing authorized target"}])
            await db.commit()

        workspace = Path(tempfile.mkdtemp(prefix="yaka-assessment-", dir="/tmp"))
        if target.kind == "repository":
            await _clone_repository(target.locator, workspace)
        else:
            source = Path(target.locator)
            if not source.is_absolute() or not source.exists():
                raise ValueError("Uploaded codebase workspace is unavailable")
            shutil.copytree(source, workspace, dirs_exist_ok=True)

        async with SessionLocal() as db:
            assessment = await db.scalar(select(Assessment).where(Assessment.id == assessment_id))
            assessment.progress = 35
            assessment.activity = json.dumps([{"status": "running", "message": "Target prepared"}])
            await db.commit()

        if shutil.which("semgrep"):
            try:
                result = await run_scanner(
                    "semgrep",
                    "semgrep",
                    ["scan", "--json", "--config", "auto", str(workspace)],
                    cwd=workspace,
                    timeout_seconds=300,
                )
                data = json.loads(result.stdout or "{}")
                async with SessionLocal() as db:
                    for item in data.get("results", []):
                        path = item.get("path")
                        start = item.get("start") or {}
                        extra = item.get("extra") or {}
                        finding = Finding(
                            assessment_id=assessment_id,
                            title=item.get("check_id") or "Semgrep finding",
                            description=(extra.get("message") or item.get("check_id") or "Semgrep observation"),
                            severity=_severity(extra.get("severity")),
                            confidence=0.75,
                            verification_status="potential",
                            evidence=json.dumps(
                                {"scanner": "semgrep", "check_id": item.get("check_id"), "metadata": extra.get("metadata")}
                            ),
                            file_path=path,
                            line=start.get("line"),
                            cwe=None,
                            owasp=None,
                            deduplication_key=f"semgrep:{item.get('check_id')}:{path}:{start.get('line')}",
                        )
                        db.add(finding)
                    await db.commit()
            except (ScannerUnavailable, TimeoutError, json.JSONDecodeError) as exc:
                logger.warning("Semgrep execution did not produce normalized results: %s", exc)

        async with SessionLocal() as db:
            assessment = await db.scalar(select(Assessment).where(Assessment.id == assessment_id))
            assessment.progress = 70
            assessment.activity = json.dumps([{"status": "running", "message": "Semgrep completed; running Bandit"}])
            await db.commit()

        if shutil.which("bandit"):
            try:
                result = await run_scanner(
                    "bandit",
                    "bandit",
                    ["-r", "-f", "json", str(workspace)],
                    cwd=workspace,
                    timeout_seconds=300,
                )
                data = json.loads(result.stdout or "{}")
                async with SessionLocal() as db:
                    for item in data.get("results", []):
                        finding = Finding(
                            assessment_id=assessment_id,
                            title=item.get("test_name") or item.get("test_id") or "Bandit finding",
                            description=item.get("issue_text") or "Bandit security observation",
                            severity=_severity(item.get("issue_severity")),
                            confidence=0.8,
                            verification_status="potential",
                            evidence=json.dumps({"scanner": "bandit", "test_id": item.get("test_id")}),
                            file_path=item.get("filename"),
                            line=item.get("line_number"),
                            cwe=(
                                f"CWE-{item['issue_cwe']['id']}"
                                if isinstance(item.get("issue_cwe"), dict) and item["issue_cwe"].get("id") is not None
                                else None
                            ),
                            owasp=None,
                            deduplication_key=f"bandit:{item.get('test_id')}:{item.get('filename')}:{item.get('line_number')}",
                        )
                        db.add(finding)
                    await db.commit()
            except (ScannerUnavailable, TimeoutError, json.JSONDecodeError) as exc:
                logger.warning("Bandit execution did not produce normalized results: %s", exc)

        async with SessionLocal() as db:
            assessment = await db.scalar(select(Assessment).where(Assessment.id == assessment_id))
            assessment.status = "completed"
            assessment.progress = 100
            assessment.activity = json.dumps([{"status": "completed", "message": "Assessment completed"}])
            await db.commit()
    except Exception as exc:
        logger.exception("Assessment %s failed", assessment_id)
        async with SessionLocal() as db:
            assessment = await db.scalar(select(Assessment).where(Assessment.id == assessment_id))
            if assessment is not None:
                assessment.status = "failed"
                try:
                    activity = json.loads(assessment.activity or "[]")
                except json.JSONDecodeError:
                    activity = []
                activity.append({"status": "failed", "message": str(exc)})
                assessment.activity = json.dumps(activity[-20:])
                await db.commit()
    finally:
        if workspace is not None:
            shutil.rmtree(workspace, ignore_errors=True)
