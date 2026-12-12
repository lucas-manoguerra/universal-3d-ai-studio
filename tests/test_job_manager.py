from universal_3d_ai_studio.core.job_manager import create_job, get_job, update_job


def test_job_lifecycle_is_persisted(tmp_path):
    job = create_job(tmp_path, "asset_generation", {"asset_name": "crate"})
    assert job["status"] == "queued"
    updated = update_job(tmp_path, job["job_id"], "running")
    assert updated["status"] == "running"
    assert get_job(tmp_path, job["job_id"])["status"] == "running"


def test_job_id_path_traversal_is_rejected(tmp_path):
    import pytest

    with pytest.raises(ValueError, match="Invalid job ID"):
        get_job(tmp_path, "../../project.json")
