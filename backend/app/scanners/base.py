import asyncio
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


class ScannerUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class ScannerResult:
    scanner: str
    status: str
    stdout: str
    stderr: str
    exit_code: int | None
    command: list[str]


async def run_scanner(
    scanner: str,
    executable: str,
    arguments: Sequence[str],
    *,
    cwd: Path,
    timeout_seconds: float = 300,
) -> ScannerResult:
    resolved = shutil.which(executable)
    if resolved is None:
        raise ScannerUnavailable(f"{scanner} executable '{executable}' is not installed or not on PATH")

    command = [resolved, *arguments]
    process = await asyncio.create_subprocess_exec(
        *command,
        cwd=str(cwd),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout_seconds)
    except TimeoutError:
        process.kill()
        await process.communicate()
        raise TimeoutError(f"{scanner} timed out after {timeout_seconds} seconds")

    return ScannerResult(
        scanner=scanner,
        status="completed" if process.returncode == 0 else "completed_with_findings_or_error",
        stdout=stdout.decode("utf-8", errors="replace"),
        stderr=stderr.decode("utf-8", errors="replace"),
        exit_code=process.returncode,
        command=command,
    )
