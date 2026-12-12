"""Discover Blender and inspect its bundled Python runtime."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(slots=True)
class BlenderInfo:
    available: bool
    executable: str | None
    version: str | None
    python_version: str | None
    error: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def detect_blender(explicit_path: str | None = None, timeout: int = 45) -> BlenderInfo:
    candidate = explicit_path or os.environ.get("U3D_BLENDER_PATH") or shutil.which("blender")
    if not candidate:
        return BlenderInfo(False, None, None, None, "Blender executable not found on PATH.")

    executable = str(Path(candidate).expanduser())
    if not Path(executable).exists():
        resolved = shutil.which(candidate)
        if not resolved:
            return BlenderInfo(False, executable, None, None, "Configured Blender path does not exist.")
        executable = resolved

    try:
        version_run = subprocess.run(
            [executable, "--version"],
            capture_output=True, text=True, timeout=timeout, check=False,
        )
        if version_run.returncode != 0:
            message = (version_run.stderr or version_run.stdout).strip()
            return BlenderInfo(False, executable, None, None, message or "Blender version check failed.")
        version = next(
            (line.strip() for line in version_run.stdout.splitlines()
             if line.strip().startswith("Blender ")),
            None,
        )
        python_run = subprocess.run(
            [executable, "-b", "--python-expr",
             "import sys; print('U3D_PYTHON=' + sys.version.split()[0])"],
            capture_output=True, text=True, timeout=timeout, check=False,
        )
        python_version = None
        for line in (python_run.stdout + "\n" + python_run.stderr).splitlines():
            if "U3D_PYTHON=" in line:
                python_version = line.split("U3D_PYTHON=", 1)[1].strip()
                break
        return BlenderInfo(
            available=version_run.returncode == 0 and version is not None,
            executable=executable,
            version=version,
            python_version=python_version,
            error=None if python_run.returncode == 0 else "Could not inspect Blender's bundled Python.",
        )
    except subprocess.TimeoutExpired:
        return BlenderInfo(False, executable, None, None, f"Blender inspection timed out after {timeout}s.")
    except OSError as exc:
        return BlenderInfo(False, executable, None, None, str(exc))
