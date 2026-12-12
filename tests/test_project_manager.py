import json

import pytest

from universal_3d_ai_studio.core.project_manager import create_project, read_project


def test_create_project_creates_workspace(tmp_path):
    result = create_project("Sci-Fi Assets", tmp_path)
    root = tmp_path / "sci_fi_assets"
    assert result["success"] is True
    assert (root / "project.json").is_file()
    assert (root / "assets").is_dir()
    assert read_project(root)["project_id"] == result["project_id"]


def test_create_project_refuses_nonempty_directory(tmp_path):
    root = tmp_path / "existing"
    root.mkdir()
    (root / "keep.txt").write_text("keep")
    with pytest.raises(FileExistsError):
        create_project("existing", tmp_path)
    assert (root / "keep.txt").read_text() == "keep"
