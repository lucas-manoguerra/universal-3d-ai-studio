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


def main() -> None:
    """Run the MCP server over stdio (the standard local-agent transport)."""
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
