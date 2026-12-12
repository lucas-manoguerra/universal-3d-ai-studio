"""Model Context Protocol server exposing safe, typed studio operations."""
from __future__ import annotations

import os
import platform
import sys
from pathlib import Path
from typing import Any

from mcp.server import MCPServer

from universal_3d_ai_studio import __version__
from universal_3d_ai_studio.blender.detection import detect_blender
from universal_3d_ai_studio.core.asset_service import create_asset
from universal_3d_ai_studio.core.job_manager import get_job


def runtime_dir() -> Path:
    return Path(os.environ.get("U3D_RUNTIME_DIR", "./runtime")).expanduser().resolve()


server = MCPServer(
    "Universal 3D AI Studio",
    instructions=("Local 3D asset production tools powered by Blender. Use u3d_get_status "
                  "to inspect the environment, u3d_create_asset to generate supported assets, "
                  "and u3d_get_job_status to inspect a generation job. Asset generation uses "
                  "bundled scripts and validated parameters; arbitrary code is not accepted."),
    version=__version__,
)


@server.tool()
def u3d_get_status() -> dict[str, Any]:
    """Return host and Blender availability information."""
    blender = detect_blender()
    return {
        "success": True,
        "application": "Universal 3D AI Studio",
        "version": __version__,
        "platform": platform.platform(),
        "host_python": sys.version.split()[0],
        "blender": blender.to_dict(),
        "runtime_directory": str(runtime_dir()),
    }


@server.tool()
def u3d_create_asset(
    project_path: str,
    name: str = "industrial_crate",
    asset_type: str = "procedural_crate",
    width: float = 2.0,
    height: float = 1.5,
    depth: float = 1.5,
    bevel: float = 0.035,
    resolution: int = 768,
) -> dict[str, Any]:
    """Generate a procedural sci-fi industrial crate in an existing project.

    Returns asset and job IDs plus paths to the editable .blend, preview PNG and report.
    Supported asset_type: procedural_crate. Dimensions must be positive; resolution 128-4096.
    """
    return create_asset(project_path=project_path, name=name, asset_type=asset_type,
        width=width, height=height, depth=depth, bevel=bevel, resolution=resolution,
        runtime_directory=runtime_dir())


@server.tool()
def u3d_get_job_status(job_id: str) -> dict[str, Any]:
    """Get the persisted status, result or error for a generation job ID."""
    return {"success": True, **get_job(runtime_dir(), job_id)}


@server.tool()
def u3d_validate_asset(project_path: str, asset_name: str = "industrial_crate") -> dict[str, Any]:
    """Validate an already generated asset's GLB container and quality report."""
    import json
    import struct

    if not asset_name or len(asset_name) > 64 or not asset_name.replace("_", "").replace("-", "").isalnum():
        raise ValueError("Invalid asset name.")
    root = Path(project_path).expanduser().resolve()
    asset_dir = root / "assets" / asset_name
    glb_path = asset_dir / f"{asset_name}.glb"
    report_path = asset_dir / f"{asset_name}.report.json"
    if not glb_path.is_file() or not report_path.is_file():
        raise FileNotFoundError("GLB or generation report is missing for this asset.")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    data = glb_path.read_bytes()
    if len(data) < 20:
        raise ValueError("GLB file is too small to contain a valid header and JSON chunk.")
    magic, version, declared_length = struct.unpack_from("<4sII", data, 0)
    checks = {
        "glb_magic_valid": magic == b"glTF",
        "glb_version_supported": version == 2,
        "glb_length_matches_file": declared_length == len(data),
    }
    if not all(checks.values()):
        raise ValueError(f"Invalid GLB container: {[k for k,v in checks.items() if not v]}")
    chunk_length, chunk_type = struct.unpack_from("<II", data, 12)
    checks["json_chunk_present"] = chunk_type == 0x4E4F534A and 20 + chunk_length <= len(data)
    if not checks["json_chunk_present"]:
        raise ValueError("GLB JSON chunk is missing or malformed.")
    gltf = json.loads(data[20:20 + chunk_length].decode("utf-8").rstrip(" \x00"))
    meshes = gltf.get("meshes", [])
    primitives = [primitive for mesh in meshes for primitive in mesh.get("primitives", [])]
    checks["gltf_meshes_present"] = bool(meshes and primitives)
    checks["gltf_materials_present"] = bool(gltf.get("materials"))
    checks["gltf_normals_present"] = bool(primitives) and all("NORMAL" in p.get("attributes", {}) for p in primitives)
    checks["gltf_uvs_present"] = bool(primitives) and all("TEXCOORD_0" in p.get("attributes", {}) for p in primitives)
    checks["gltf_material_assignments_present"] = bool(primitives) and all("material" in p for p in primitives)
    checks["generation_quality_passed"] = report.get("quality_control", {}).get("status") == "passed"
    return {
        "success": all(checks.values()),
        "asset_name": asset_name,
        "glb_file": str(glb_path),
        "glb_bytes": len(data),
        "mesh_count": len(gltf.get("meshes", [])),
        "material_count": len(gltf.get("materials", [])),
        "primitive_count": len(primitives),
        "checks": checks,
        "issues": [key for key, value in checks.items() if not value],
        "quality_control": report.get("quality_control", {}),
    }


def main() -> None:
    """Run the MCP server over stdio (the standard local-agent transport)."""
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
