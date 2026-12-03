from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def test_openapi_export_is_deterministic() -> None:
    repository = Path(__file__).resolve().parents[3]
    script = repository / "scripts" / "export_openapi.py"
    with TemporaryDirectory() as temporary_directory:
        output = Path(temporary_directory) / "openapi.json"
        command = [sys.executable, str(script), "--output", str(output)]
        subprocess.run(command, check=True, cwd=repository / "backend", capture_output=True)
        first_result = output.read_bytes()
        subprocess.run(command, check=True, cwd=repository / "backend", capture_output=True)
        assert output.read_bytes() == first_result
        assert first_result.endswith(b"\n")
