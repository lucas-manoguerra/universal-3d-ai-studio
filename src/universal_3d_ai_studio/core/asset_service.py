"""Application service shared by the CLI and MCP interfaces."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from universal_3d_ai_studio.blender.process_runner import generate_industrial_crate
from universal_3d_ai_studio.core.job_manager import create_job, update_job
from universal_3d_ai_studio.core.project_manager import read_project


def create_asset(*, project_path: str | Path, name: str = "industrial_crate",
                 asset_type: str = "procedural_crate", width: float = 2.0,
                 height: float = 1.5, depth: float = 1.5, bevel: float = 0.035,
                 resolution: int = 768, runtime_directory: str | Path = "./runtime") -> dict[str, Any]:
    """Generate a bundled procedural asset; never executes caller-supplied code."""
    if asset_type != "procedural_crate":
        raise ValueError("Unsupported asset type. Available: procedural_crate.")
    for key, value in (("width", width), ("height", height), ("depth", depth), ("bevel", bevel)):
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
            raise ValueError(f"{key} must be a positive number.")
    if not 128 <= resolution <= 4096:
        raise ValueError("resolution must be between 128 and 4096.")
    if not name or len(name) > 64 or not name.replace("_", "").replace("-", "").isalnum():
        raise ValueError("Asset name may contain only letters, numbers, '_' and '-'.")

    root = Path(project_path).expanduser().resolve()
    manifest = read_project(root)
    asset_id = f"asset_{uuid.uuid4().hex[:12]}"
    payload = {"asset_id": asset_id, "project_id": manifest["project_id"], "name": name,
               "asset_type": asset_type,
               "parameters": {"width": width, "height": height, "depth": depth,
                              "bevel": bevel, "resolution": resolution}}
    runtime = Path(runtime_directory).expanduser().resolve()
    job = create_job(runtime, "asset_generation", payload)
    update_job(runtime, job["job_id"], "running")
    try:
        result = generate_industrial_crate(root / "assets" / name, name=name, width=width,
            height=height, depth=depth, bevel=bevel, resolution=resolution)
        asset = {"asset_id": asset_id, **payload, "status": "generated", "quality_control": result.get("quality_control", {}),
                 "created_at": datetime.now(timezone.utc).isoformat(), "files": result}
        manifest["assets"].append(asset)
        manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
        (root / "project.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        update_job(runtime, job["job_id"], "completed", result={"asset_id": asset_id, **result})
        return {"success": True, "job_id": job["job_id"], **asset}
    except Exception as exc:
        update_job(runtime, job["job_id"], "failed", error=str(exc))
        raise
