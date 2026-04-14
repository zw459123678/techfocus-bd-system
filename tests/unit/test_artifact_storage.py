import json
from pathlib import Path
from types import SimpleNamespace

from app.common.type_models.proposals import SubmissionPackageResult
from app.proposals.artifact_storage import store_proposal_artifact


def test_store_proposal_artifact_copies_docx_to_local_storage(monkeypatch, tmp_path: Path):
    storage_root = tmp_path / "storage"
    monkeypatch.setattr(
        "app.proposals.artifact_storage.STORAGE",
        SimpleNamespace(
            proposal_storage_enabled=True,
            proposal_storage_provider="local",
            proposal_storage_local_dir=str(storage_root),
            proposal_storage_drive_folder_id="",
        ),
    )

    package_dir = tmp_path / "submissions" / "notice-1"
    package_dir.mkdir(parents=True)
    proposal_docx = package_dir / "notice-1_capture_response.docx"
    proposal_docx.write_text("docx-bytes-placeholder", encoding="utf-8")
    metadata_path = package_dir / "metadata.json"
    metadata_path.write_text(json.dumps({}), encoding="utf-8")
    manifest_path = package_dir / "artifact_manifest.json"
    manifest_path.write_text(json.dumps({}), encoding="utf-8")

    submission_package = SubmissionPackageResult(
        base_dir=str(package_dir),
        package_type="capture_response",
        review_policy={},
        email_subject="subject",
        email_body="body",
        validation={},
        written_files=[str(proposal_docx)],
        metadata_path=str(metadata_path),
        checklist_path=str(package_dir / "checklist.json"),
        manifest_path=str(manifest_path),
        compliance_matrix_path=str(package_dir / "compliance.xlsx"),
        proposal_docx_path=str(proposal_docx),
        proposal_pdf_path=str(package_dir / "notice-1_Capability_Response.pdf"),
    )

    pdf_path = Path(submission_package.proposal_pdf_path)
    pdf_path.write_text("pdf-bytes-placeholder", encoding="utf-8")

    updated = store_proposal_artifact(submission_package, "notice-1", str(proposal_docx), str(pdf_path))

    assert updated.proposal_storage_provider == "local"
    assert updated.proposal_storage_path is not None
    assert Path(updated.proposal_storage_path).exists()
    assert "notice-1" in updated.proposal_storage_path
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    assert metadata["proposal_storage_provider"] == "local"
    assert metadata["proposal_storage_path"] == updated.proposal_storage_path
    assert updated.proposal_pdf_storage_path is not None
    assert Path(updated.proposal_pdf_storage_path).exists()


def test_store_proposal_artifact_can_write_local_and_oss(monkeypatch, tmp_path: Path):
    storage_root = tmp_path / "storage"
    monkeypatch.setattr(
        "app.proposals.artifact_storage.STORAGE",
        SimpleNamespace(
            proposal_storage_enabled=True,
            proposal_storage_provider="local+oss",
            proposal_storage_local_dir=str(storage_root),
            proposal_storage_drive_folder_id="",
            proposal_storage_oss_access_key_id="ak",
            proposal_storage_oss_access_key_secret="sk",
            proposal_storage_oss_bucket="bucket-a",
            proposal_storage_oss_endpoint="oss-cn-hangzhou.aliyuncs.com",
            proposal_storage_oss_prefix="proposals",
            proposal_storage_oss_public_base_url="https://cdn.example.com",
        ),
    )
    monkeypatch.setattr(
        "app.proposals.artifact_storage._store_to_oss",
        lambda notice_id, package_type, proposal_docx_path: (
            f"oss://bucket-a/proposals/{notice_id}/{package_type}/{Path(proposal_docx_path).name}",
            f"https://cdn.example.com/proposals/{notice_id}/{package_type}/{Path(proposal_docx_path).name}",
        ),
    )

    package_dir = tmp_path / "submissions" / "notice-2"
    package_dir.mkdir(parents=True)
    proposal_docx = package_dir / "notice-2_capture_response.docx"
    proposal_docx.write_text("docx-bytes-placeholder", encoding="utf-8")
    metadata_path = package_dir / "metadata.json"
    metadata_path.write_text(json.dumps({}), encoding="utf-8")
    manifest_path = package_dir / "artifact_manifest.json"
    manifest_path.write_text(json.dumps({}), encoding="utf-8")

    submission_package = SubmissionPackageResult(
        base_dir=str(package_dir),
        package_type="capture_response",
        review_policy={},
        email_subject="subject",
        email_body="body",
        validation={},
        written_files=[str(proposal_docx)],
        metadata_path=str(metadata_path),
        checklist_path=str(package_dir / "checklist.json"),
        manifest_path=str(manifest_path),
        compliance_matrix_path=str(package_dir / "compliance.xlsx"),
        proposal_docx_path=str(proposal_docx),
        proposal_pdf_path=str(package_dir / "notice-2_capture_response.pdf"),
    )

    pdf_path = Path(submission_package.proposal_pdf_path)
    pdf_path.write_text("pdf-bytes-placeholder", encoding="utf-8")

    updated = store_proposal_artifact(submission_package, "notice-2", str(proposal_docx), str(pdf_path))

    assert updated.proposal_storage_provider == "local+oss"
    assert updated.proposal_storage_path is not None
    assert Path(updated.proposal_storage_path).exists()
    assert updated.proposal_remote_storage_provider == "oss"
    assert updated.proposal_remote_storage_path == "oss://bucket-a/proposals/notice-2/capture_response/notice-2_capture_response.docx"
    assert updated.proposal_remote_storage_url == "https://cdn.example.com/proposals/notice-2/capture_response/notice-2_capture_response.docx"
    assert updated.proposal_pdf_remote_storage_path == "oss://bucket-a/proposals/notice-2/capture_response/notice-2_capture_response.pdf"
    assert updated.proposal_pdf_remote_storage_url == "https://cdn.example.com/proposals/notice-2/capture_response/notice-2_capture_response.pdf"
