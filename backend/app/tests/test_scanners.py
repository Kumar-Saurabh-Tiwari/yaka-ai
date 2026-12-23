import pytest

from app.scanners.base import ScannerUnavailable, run_scanner


@pytest.mark.asyncio
async def test_missing_scanner_is_explicit(tmp_path) -> None:
    with pytest.raises(ScannerUnavailable, match="definitely-not-a-real-scanner"):
        await run_scanner(
            "test",
            "definitely-not-a-real-scanner",
            [],
            cwd=tmp_path,
        )
