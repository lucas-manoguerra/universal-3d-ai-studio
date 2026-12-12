from universal_3d_ai_studio.mcp_server import server, u3d_get_job_status, u3d_get_status


def test_mcp_server_registers_expected_tools():
    names = {tool.name for tool in server._tool_manager.list_tools()}
    assert {"u3d_get_status", "u3d_create_asset", "u3d_get_job_status", "u3d_validate_asset"} <= names


def test_status_tool_returns_blender_and_runtime_fields():
    result = u3d_get_status()
    assert result["success"] is True
    assert "blender" in result
    assert "runtime_directory" in result


def test_job_status_rejects_invalid_id():
    try:
        u3d_get_job_status("../../etc/passwd")
    except ValueError as exc:
        assert "Invalid job ID" in str(exc)
    else:
        raise AssertionError("Invalid job ID should be rejected")


def test_validate_asset_checks_glb_container_and_mesh_attributes(tmp_path):
    import json
    import struct
    from pathlib import Path
    from universal_3d_ai_studio.mcp_server import u3d_validate_asset

    asset_dir = tmp_path / "assets" / "crate"
    asset_dir.mkdir(parents=True)
    gltf = {
        "meshes": [{"primitives": [{"attributes": {
            "POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2
        }, "material": 0}]}],
        "materials": [{}],
    }
    chunk = json.dumps(gltf).encode("utf-8")
    chunk += b" " * ((4 - len(chunk) % 4) % 4)
    total = 12 + 8 + len(chunk)
    (asset_dir / "crate.glb").write_bytes(
        struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<II", len(chunk), 0x4E4F534A) + chunk
    )
    (asset_dir / "crate.report.json").write_text(json.dumps({
        "quality_control": {"status": "passed"}
    }))

    result = u3d_validate_asset(str(tmp_path), "crate")
    assert result["success"] is True
    assert result["mesh_count"] == 1
    assert result["checks"]["gltf_normals_present"] is True
    assert result["checks"]["gltf_uvs_present"] is True


def test_validate_asset_rejects_invalid_glb_header(tmp_path):
    import json
    from universal_3d_ai_studio.mcp_server import u3d_validate_asset

    asset_dir = tmp_path / "assets" / "crate"
    asset_dir.mkdir(parents=True)
    (asset_dir / "crate.glb").write_bytes(b"not a glb file at all")
    (asset_dir / "crate.report.json").write_text(json.dumps({
        "quality_control": {"status": "passed"}
    }))
    try:
        u3d_validate_asset(str(tmp_path), "crate")
    except ValueError as exc:
        assert "Invalid GLB" in str(exc)
    else:
        raise AssertionError("Malformed GLB should be rejected")
