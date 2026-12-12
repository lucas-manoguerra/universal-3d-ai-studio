# Universal 3D AI Studio

Local, model-agnostic 3D asset production toolkit powered by Blender.

## Current capabilities (0.1 + 0.2 foundation)

- Blender discovery and embedded Python inspection.
- Project workspaces with JSON manifests.
- Persistent JSON job registry.
- CLI for local automation and Remote Desktop Commander.
- MCP server (official Python SDK) with typed status, asset-generation and job-status tools over stdio.
- Procedural sci-fi industrial crate generation in a separate Blender process.
- Editable .blend scene, PNG preview, GLB export and JSON quality report.

## Requirements

- Linux
- Python 3.13+ for the host application (3.14 is also currently working)
- Blender 5.x (tested with 5.3.1; bundled Python 3.13.13)
- Git, uv and GitHub CLI (gh, for repository publishing)

The host Python and Blender's embedded Python are intentionally isolated.

## Setup

```bash
cd ~/projects/universal-3d-ai-studio
uv venv --python /usr/bin/python3 .venv
uv pip install --python .venv/bin/python -e '.[dev]'
source .venv/bin/activate
```

## Quick start

```bash
u3d status
u3d project create --name sci_fi_assets --output-directory ./runtime/projects
u3d asset create --project-path ./runtime/projects/sci_fi_assets --name industrial_crate
pytest
```

The generator writes its .blend, .png and .report.json under the project's assets directory. Blender is launched using a bundled, parameterized script; arbitrary agent-supplied Python is never executed.

## MCP server (Claude, Gemini and other MCP hosts)

Install the project and start its local stdio server:

```bash
uv sync --extra dev
u3d mcp
# or: u3d-mcp
```

Configure your MCP host to launch `u3d-mcp` with the project virtual environment's executable on `PATH`, or use the absolute command `/home/USER/projects/universal-3d-ai-studio/.venv/bin/u3d-mcp`. Set the working directory to the repository root so the default `./runtime` directory is stable. `U3D_RUNTIME_DIR` can override the runtime location.

Available MCP tools:

- `u3d_get_status`: inspect the host and Blender installation.
- `u3d_create_asset`: generate a supported procedural crate in an existing project.
- `u3d_get_job_status`: retrieve a persisted job by ID.
- `u3d_validate_asset`: inspect GLB structure and the generator quality report.

The MCP server uses the same application service as the CLI. It does not import Blender's `bpy` module or accept executable code from the model. Asset generation currently runs synchronously; job records are persisted before and after execution.

## Project layout

Generated projects contain assets/, renders/, exports/, reports/, logs/, tmp/ and project.json. Job records are stored under runtime/jobs/.

## Security

- No arbitrary agent-supplied Python execution.
- Bundled Blender scripts only, with validated parameters.
- Blender runs in a separate background process.
- Runtime outputs, local configuration, virtual environments and binary assets are excluded from Git.

## Roadmap

- 0.3: MCP server and typed tool contracts (implemented).
- 0.4: geometry/material validation and GLB export (implemented; initial checks).
- 0.5: Unity and Unreal integration adapters.
