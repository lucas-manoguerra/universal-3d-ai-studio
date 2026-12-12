"""Create and inspect self-contained asset projects."""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_DIRS = ("assets", "renders", "exports", "reports", "logs", "tmp")


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_]+", "_", value.strip()).strip("_").lower()
    if not slug:
        raise ValueError("Project name must contain at least one letter or number.")
    return slug[:64]


def create_project(name: str, output_directory: str | Path) -> dict[str, Any]:
    slug = _slug(name)
    root = Path(output_directory).expanduser().resolve() / slug
    if root.exists() and any(root.iterdir()):
        raise FileExistsError(f"Project directory already exists and is not empty: {root}")

    root.mkdir(parents=True, exist_ok=True)
    for folder in PROJECT_DIRS:
        (root / folder).mkdir(exist_ok=True)

    now = datetime.now(timezone.utc).isoformat()
    manifest = {
        "schema_version": "1.0",
        "project_id": f"project_{uuid.uuid4().hex[:12]}",
        "name": name.strip(),
        "slug": slug,
        "created_at": now,
        "updated_at": now,
        "application": "Universal 3D AI Studio",
        "application_version": "0.1.0",
        "assets": [],
    }
    manifest_path = root / "project.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return {"success": True, **manifest, "project_path": str(root)}


def read_project(project_path: str | Path) -> dict[str, Any]:
    path = Path(project_path).expanduser().resolve() / "project.json"
    if not path.is_file():
        raise FileNotFoundError(f"No project.json found in {path.parent}")
    return json.loads(path.read_text(encoding="utf-8"))
