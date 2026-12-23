from pathlib import Path

from app.scanners.base import ScannerResult, run_scanner


async def run_semgrep(target: Path, timeout_seconds: float = 300) -> ScannerResult:
    return await run_scanner(
        "semgrep",
        "semgrep",
        ["scan", "--json", "--config", "auto", str(target)],
        cwd=target,
        timeout_seconds=timeout_seconds,
    )


async def run_bandit(target: Path, timeout_seconds: float = 300) -> ScannerResult:
    return await run_scanner(
        "bandit",
        "bandit",
        ["-r", "-f", "json", str(target)],
        cwd=target,
        timeout_seconds=timeout_seconds,
    )


async def run_gitleaks(target: Path, timeout_seconds: float = 300) -> ScannerResult:
    return await run_scanner(
        "gitleaks",
        "gitleaks",
        ["detect", "--source", str(target), "--report-format", "json", "--report-path", "/tmp/gitleaks-report.json"],
        cwd=target,
        timeout_seconds=timeout_seconds,
    )


async def run_trivy(target: Path, timeout_seconds: float = 300) -> ScannerResult:
    return await run_scanner(
        "trivy",
        "trivy",
        ["fs", "--format", "json", str(target)],
        cwd=target,
        timeout_seconds=timeout_seconds,
    )


async def run_playwright(target: str, timeout_seconds: float = 300) -> ScannerResult:
    return await run_scanner(
        "playwright",
        "npx",
        ["playwright", "test", "--reporter=json"],
        cwd=Path(target),
        timeout_seconds=timeout_seconds,
    )
