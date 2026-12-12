from universal_3d_ai_studio.mcp_server import server, u3d_get_job_status, u3d_get_status


def test_mcp_server_registers_expected_tools():
    names = {tool.name for tool in server._tool_manager.list_tools()}
    assert {"u3d_get_status", "u3d_create_asset", "u3d_get_job_status"} <= names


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
