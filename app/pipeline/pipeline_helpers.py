import json
import os
import shutil
import time
from typing import Dict, List, Optional, Tuple

import requests

from app.doc_generator import generate_go_docs, write_generated_docs
from app.proposals.proposal_docx import build_proposal_docx
from app.proposals.proposal_cleanup import clean_generated_docs, enrich_opportunity_header_fields
from app.requirement_extractor import extract_requirements
from app.workflow.workflow import assemble_submission_package


def _requests_get_with_retry(url: str, headers: Dict, verify=True, timeout: int = 60, attempts: int = 3, delay_seconds: int = 2):
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return requests.get(url, headers=headers, verify=verify, timeout=timeout)
        except requests.exceptions.RequestException as exc:
            last_error = exc
            if attempt >= attempts:
                break
            print(f"Attachment fetch failed ({attempt}/{attempts}) for {url}: {exc}; retrying in {delay_seconds}s...")
            time.sleep(delay_seconds)
    raise last_error


def _requests_get_with_tls_fallback(url: str, headers: Dict, timeout: int = 60, attempts: int = 3, delay_seconds: int = 2):
    try:
        return _requests_get_with_retry(url, headers=headers, verify=True, timeout=timeout, attempts=attempts, delay_seconds=delay_seconds)
    except requests.exceptions.SSLError as first_exc:
        print(f"TLS-verified fetch failed for {url}: {first_exc}; falling back to verify=False")
        return _requests_get_with_retry(url, headers=headers, verify=False, timeout=timeout, attempts=attempts, delay_seconds=delay_seconds)


def fetch_attachment_text(opp_id: str, headers: Dict, downloads_dir: str, extract_pdf_text_func) -> Tuple[str, List[str], List[Dict]]:
    res_url = f"https://sam.gov/api/prod/opps/v3/opportunities/{opp_id}/resources"
    try:
        attach_res = _requests_get_with_tls_fallback(res_url, headers=headers, timeout=60)
    except requests.exceptions.RequestException:
        return '', [], []
    pdf_text = ''
    downloaded_files: List[str] = []
    attachments: List[Dict] = []
    if attach_res.status_code != 200:
        return pdf_text, downloaded_files, attachments

    data = attach_res.json()
    lists = data.get('_embedded', {}).get('opportunityAttachmentList', [])
    for lst in lists:
        for att in lst.get('attachments', []):
            res_id = att.get('resourceId')
            name = att.get('name')
            down_url = f"https://sam.gov/api/prod/opps/v3/opportunities/resources/files/{res_id}/download" if res_id else ''
            attachments.append({
                'name': name,
                'url': down_url,
                'mime_type': att.get('mimeType'),
                'resource_id': res_id,
            })
            if att.get('mimeType') != '.pdf':
                continue
            try:
                pdf_req = _requests_get_with_tls_fallback(
                    down_url,
                    headers={'User-Agent': headers['User-Agent'], 'Accept': '*/*'},
                    timeout=120,
                )
            except requests.exceptions.RequestException:
                continue
            if pdf_req.status_code == 200:
                path = os.path.join(downloads_dir, f"{opp_id}_{name}")
                with open(path, 'wb') as f:
                    f.write(pdf_req.content)
                pdf_text += extract_pdf_text_func(path) + '\n\n'
                downloaded_files.append(path)
    return pdf_text, downloaded_files, attachments


def move_downloaded_files(downloaded_files: List[str], target_dir: str):
    for f_path in downloaded_files:
        if os.path.exists(f_path):
            new_path = os.path.join(target_dir, os.path.basename(f_path))
            os.rename(f_path, new_path)


def build_target_dir(run_downloads_dir: str, recommendation: str, folder_name: str) -> str:
    if recommendation == 'GO':
        target_dir = os.path.join(run_downloads_dir, 'GO_Opportunities', folder_name)
    elif recommendation == 'WATCH':
        target_dir = os.path.join(run_downloads_dir, 'WATCH_Opportunities', folder_name)
    else:
        target_dir = os.path.join(run_downloads_dir, 'NOGO_Opportunities', folder_name)
    os.makedirs(target_dir, exist_ok=True)
    return target_dir


def generate_requirements(title: str, description: str, pdf_text: str) -> Dict:
    return extract_requirements(title, description, pdf_text)


def generate_docs_and_package(
    repo_root: str,
    target_dir: str,
    notice_id: str,
    title: str,
    agency: str,
    subagency: str,
    office: str,
    naics_code: str,
    set_aside: str,
    deadline: str,
    url: str,
    description: str,
    classification: Dict,
    recommendation: str,
    score: Dict,
    ai_reason: str,
    suggested_next_step: str,
    requirements: Dict,
    folder_name: str,
):
    notice_type = (classification.get('classification_basis') or {}).get('notice_type', '')
    opportunity_payload = enrich_opportunity_header_fields({
        'title': title,
        'notice_id': notice_id,
        'agency': agency,
        'subagency': subagency,
        'office': office,
        'naics_code': naics_code,
        'set_aside': set_aside,
        'deadline': deadline,
        'url': url,
        'description': description,
        'notice_type': notice_type,
        'clearance_required': requirements.get('clearance_required', ''),
        'response_type': requirements.get('response_type', ''),
        'contract_type': requirements.get('contract_type', ''),
        'contract_vehicle': requirements.get('contract_vehicle', ''),
    }, requirements)
    docs = clean_generated_docs(generate_go_docs(opportunity_payload, {
        'recommendation': recommendation,
        'win_probability': score.get('win_probability', ''),
        'reason': ai_reason,
        'risks': score.get('risks', []),
        'missing_capabilities': score.get('missing_capabilities', []),
        'suggested_next_step': suggested_next_step,
        'classification': classification,
        'requirements': requirements,
    }), opportunity_payload)
    written_docs = write_generated_docs(os.path.join(target_dir, 'generated_docs'), docs)
    submission_package = assemble_submission_package(
        repo_root,
        {
            'notice_id': notice_id,
            'title': opportunity_payload.get('title', title),
            'agency': opportunity_payload.get('agency', agency),
            'subagency': opportunity_payload.get('subagency', subagency),
            'office': opportunity_payload.get('office', office),
            'set_aside': opportunity_payload.get('set_aside', set_aside),
            'naics_code': opportunity_payload.get('naics_code', naics_code),
            'deadline': opportunity_payload.get('deadline', deadline),
            'url': opportunity_payload.get('url', url),
        },
        classification,
        docs,
        requirements,
    )
    proposal_docx_path = None
    final_package_type = submission_package.get('package_type', 'full_proposal')
    if final_package_type != 'intel_only':
        proposal_docx_path = build_proposal_docx(
            repo_root,
            {
                'notice_id': notice_id,
                'title': opportunity_payload.get('title', title),
                'agency': opportunity_payload.get('agency', agency),
                'set_aside': opportunity_payload.get('set_aside', set_aside),
                'naics_code': opportunity_payload.get('naics_code', naics_code),
                'url': opportunity_payload.get('url', url),
                'office': opportunity_payload.get('office', office),
                'deadline': opportunity_payload.get('deadline', deadline),
                'notice_type': opportunity_payload.get('notice_type', notice_type),
                'clearance_required': opportunity_payload.get('clearance_required', requirements.get('clearance_required', '')),
                'response_type': opportunity_payload.get('response_type', requirements.get('response_type', '')),
                'contract_type': opportunity_payload.get('contract_type', requirements.get('contract_type', '')),
                'contract_vehicle': opportunity_payload.get('contract_vehicle', requirements.get('contract_vehicle', '')),
            },
            docs,
            folder_name,
            final_package_type,
        )
        if proposal_docx_path and os.path.exists(proposal_docx_path):
            package_docx_path = os.path.join(submission_package['base_dir'], os.path.basename(proposal_docx_path))
            shutil.copy2(proposal_docx_path, package_docx_path)
            submission_package['written_files'].append(package_docx_path)
            submission_package['proposal_docx_path'] = package_docx_path

            metadata_path = submission_package.get('metadata_path')
            if metadata_path and os.path.exists(metadata_path):
                with open(metadata_path, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                metadata['written_files'] = submission_package['written_files']
                metadata['final_proposal_docx'] = package_docx_path
                with open(metadata_path, 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, ensure_ascii=False, indent=2)

            manifest_path = submission_package.get('manifest_path')
            if manifest_path and os.path.exists(manifest_path):
                with open(manifest_path, 'r', encoding='utf-8') as f:
                    manifest = json.load(f)
                manifest['artifacts'] = [
                    {'path': path, 'filename': os.path.basename(path)}
                    for path in submission_package['written_files']
                ]
                with open(manifest_path, 'w', encoding='utf-8') as f:
                    json.dump(manifest, f, ensure_ascii=False, indent=2)
    return docs, written_docs, submission_package, proposal_docx_path


def write_opportunity_description(target_dir: str, run_id: str, title: str, opp_id: str, naics: str, set_aside: str, rule_notes: List[str], desc: str):
    with open(os.path.join(target_dir, 'opportunity_description.txt'), 'w', encoding='utf-8') as f:
        f.write(
            f"Run ID: {run_id}\n"
            f"Title: {title}\n"
            f"URL: https://sam.gov/opp/{opp_id}/view\n"
            f"NAICS: {naics}\n"
            f"Set-Aside: {set_aside}\n"
            f"Rule Notes: {'; '.join(rule_notes)}\n\n"
            f"Description:\n{desc}"
        )
