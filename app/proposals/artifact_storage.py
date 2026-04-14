from __future__ import annotations

import json
import os
import shutil
from dataclasses import replace
from importlib import import_module
from pathlib import Path
from typing import Optional, Tuple

from app.common.config import STORAGE
from app.common.type_models.proposals import SubmissionPackageResult


def _safe_segment(value: str, default: str) -> str:
    text = str(value or "").strip()
    if not text:
        text = default
    return "".join(ch if ch.isalnum() or ch in {"-", "_", "."} else "_" for ch in text)


def _update_json_file(path: str, updater) -> None:
    if not (path and os.path.exists(path)):
        return
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    updater(payload)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def _store_locally(notice_id: str, package_type: str, artifact_path: str) -> Optional[str]:
    local_root = Path(STORAGE.proposal_storage_local_dir)
    target_dir = local_root / _safe_segment(notice_id, "unknown_notice") / _safe_segment(package_type, "proposal")
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / os.path.basename(artifact_path)
    shutil.copy2(artifact_path, target_path)
    return str(target_path)


def _normalized_endpoint(endpoint: str) -> str:
    text = str(endpoint or "").strip()
    return text.replace("https://", "").replace("http://", "")


def _store_to_oss(notice_id: str, package_type: str, artifact_path: str) -> Tuple[Optional[str], Optional[str]]:
    if not (
        STORAGE.proposal_storage_oss_access_key_id
        and STORAGE.proposal_storage_oss_access_key_secret
        and STORAGE.proposal_storage_oss_bucket
        and STORAGE.proposal_storage_oss_endpoint
    ):
        raise RuntimeError("OSS storage is not fully configured")

    try:
        oss2 = import_module("oss2")
    except Exception as exc:
        raise RuntimeError("oss2 package is required for OSS proposal storage") from exc

    object_key = "/".join(
        part.strip("/")
        for part in (
            STORAGE.proposal_storage_oss_prefix,
            _safe_segment(notice_id, "unknown_notice"),
            _safe_segment(package_type, "proposal"),
            os.path.basename(artifact_path),
        )
        if part
    )
    auth = oss2.Auth(
        STORAGE.proposal_storage_oss_access_key_id,
        STORAGE.proposal_storage_oss_access_key_secret,
    )
    endpoint = STORAGE.proposal_storage_oss_endpoint
    bucket = oss2.Bucket(auth, endpoint, STORAGE.proposal_storage_oss_bucket)
    bucket.put_object_from_file(object_key, artifact_path)

    public_base = str(STORAGE.proposal_storage_oss_public_base_url or "").strip().rstrip("/")
    if public_base:
        public_url = f"{public_base}/{object_key}"
    else:
        normalized_endpoint = _normalized_endpoint(endpoint)
        public_url = f"https://{STORAGE.proposal_storage_oss_bucket}.{normalized_endpoint}/{object_key}"
    return f"oss://{STORAGE.proposal_storage_oss_bucket}/{object_key}", public_url


def _store_single_artifact(
    notice_id: str,
    package_type: str,
    artifact_path: Optional[str],
):
    if not (artifact_path and os.path.exists(artifact_path)):
        return None, None, None, None

    provider = STORAGE.proposal_storage_provider
    stored_path: Optional[str] = None
    remote_provider: Optional[str] = None
    remote_path: Optional[str] = None
    remote_url: Optional[str] = None

    if provider in {"local", "local+oss"}:
        stored_path = _store_locally(notice_id, package_type, artifact_path)
    elif provider == "oss":
        try:
            remote_path, remote_url = _store_to_oss(notice_id, package_type, artifact_path)
            remote_provider = "oss"
            stored_path = artifact_path
        except Exception as exc:
            print(f"[proposal-storage] OSS upload failed for {notice_id}: {exc}")
            return None, None, None, None
    else:
        return None, None, None, None

    if provider == "local+oss":
        try:
            remote_path, remote_url = _store_to_oss(notice_id, package_type, artifact_path)
            remote_provider = "oss"
        except Exception as exc:
            print(f"[proposal-storage] OSS upload failed for {notice_id}: {exc}")

    return stored_path, remote_provider, remote_path, remote_url


def store_proposal_artifact(
    submission_package: SubmissionPackageResult,
    notice_id: str,
    proposal_docx_path: Optional[str],
    proposal_pdf_path: Optional[str] = None,
) -> SubmissionPackageResult:
    if not STORAGE.proposal_storage_enabled:
        return submission_package
    if not (
        (proposal_docx_path and os.path.exists(proposal_docx_path))
        or (proposal_pdf_path and os.path.exists(proposal_pdf_path))
    ):
        return submission_package

    provider = STORAGE.proposal_storage_provider
    stored_path, remote_provider, remote_path, remote_url = _store_single_artifact(
        notice_id,
        submission_package.package_type,
        proposal_docx_path,
    )
    pdf_stored_path, _pdf_remote_provider, pdf_remote_path, pdf_remote_url = _store_single_artifact(
        notice_id,
        submission_package.package_type,
        proposal_pdf_path,
    )

    if not any((stored_path, remote_path, pdf_stored_path, pdf_remote_path)):
        return submission_package

    updated_submission_package = replace(
        submission_package,
        proposal_storage_provider=provider,
        proposal_storage_path=stored_path,
        proposal_remote_storage_provider=remote_provider,
        proposal_remote_storage_path=remote_path,
        proposal_remote_storage_url=remote_url,
        proposal_pdf_path=proposal_pdf_path,
        proposal_pdf_storage_path=pdf_stored_path,
        proposal_pdf_remote_storage_path=pdf_remote_path,
        proposal_pdf_remote_storage_url=pdf_remote_url,
    )

    _update_json_file(
        updated_submission_package.metadata_path,
        lambda payload: payload.update(
            {
                "proposal_storage_provider": provider,
                "proposal_storage_path": stored_path,
                "proposal_remote_storage_provider": remote_provider,
                "proposal_remote_storage_path": remote_path,
                "proposal_remote_storage_url": remote_url,
                "proposal_pdf_path": proposal_pdf_path,
                "proposal_pdf_storage_path": pdf_stored_path,
                "proposal_pdf_remote_storage_path": pdf_remote_path,
                "proposal_pdf_remote_storage_url": pdf_remote_url,
            }
        ),
    )
    _update_json_file(
        updated_submission_package.manifest_path,
        lambda payload: payload.update(
            {
                "proposal_storage_provider": provider,
                "proposal_storage_path": stored_path,
                "proposal_remote_storage_provider": remote_provider,
                "proposal_remote_storage_path": remote_path,
                "proposal_remote_storage_url": remote_url,
                "proposal_pdf_path": proposal_pdf_path,
                "proposal_pdf_storage_path": pdf_stored_path,
                "proposal_pdf_remote_storage_path": pdf_remote_path,
                "proposal_pdf_remote_storage_url": pdf_remote_url,
            }
        ),
    )

    return updated_submission_package
