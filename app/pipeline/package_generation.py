from dataclasses import replace
import json
import os
import shutil
from typing import Callable, Dict, List

from app.common.type_models.proposals import ProposalOpportunityResult, SubmissionPackageResult
from app.common.type_models.rules import ClassificationResult
from app.common.type_models.serialization import to_serializable
from app.proposals.doc_generation import generate_go_docs as default_generate_go_docs, write_generated_docs as default_write_generated_docs
from app.proposals.proposal_cleanup import clean_generated_docs
from app.proposals.proposal_docx import build_proposal_docx
from app.proposals.proposal_input import build_proposal_opportunity, build_proposal_score_payload
from app.opportunity.requirement_extractor import extract_requirements
from app.workflow.workflow import assemble_submission_package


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


def _build_submission_opportunity(notice_id: str, opportunity_payload: ProposalOpportunityResult, defaults: Dict) -> Dict:
    if isinstance(opportunity_payload, ProposalOpportunityResult):
        opportunity_payload = opportunity_payload.payload
    else:
        opportunity_payload = to_serializable(opportunity_payload) or {}
    return {
        'notice_id': notice_id,
        'title': opportunity_payload.get('title', defaults.get('title', '')),
        'agency': opportunity_payload.get('agency', defaults.get('agency', '')),
        'subagency': opportunity_payload.get('subagency', defaults.get('subagency', '')),
        'office': opportunity_payload.get('office', defaults.get('office', '')),
        'set_aside': opportunity_payload.get('set_aside', defaults.get('set_aside', '')),
        'naics_code': opportunity_payload.get('naics_code', defaults.get('naics_code', '')),
        'deadline': opportunity_payload.get('deadline', defaults.get('deadline', '')),
        'url': opportunity_payload.get('url', defaults.get('url', '')),
    }


def _attach_proposal_docx(submission_package: SubmissionPackageResult, proposal_docx_path: str) -> SubmissionPackageResult:
    if not (proposal_docx_path and os.path.exists(proposal_docx_path)):
        return submission_package

    package_docx_path = os.path.join(submission_package.base_dir, os.path.basename(proposal_docx_path))
    shutil.copy2(proposal_docx_path, package_docx_path)
    written_files = list(submission_package.written_files) + [package_docx_path]
    updated_submission_package = replace(
        submission_package,
        written_files=written_files,
        proposal_docx_path=package_docx_path,
    )

    metadata_path = updated_submission_package.metadata_path
    if metadata_path and os.path.exists(metadata_path):
        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        metadata['written_files'] = updated_submission_package.written_files
        metadata['final_proposal_docx'] = package_docx_path
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

    manifest_path = updated_submission_package.manifest_path
    if manifest_path and os.path.exists(manifest_path):
        with open(manifest_path, 'r', encoding='utf-8') as f:
            manifest = json.load(f)
        manifest['artifacts'] = [
            {'path': path, 'filename': os.path.basename(path)}
            for path in updated_submission_package.written_files
        ]
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
    return updated_submission_package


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
    generate_go_docs_fn: Callable = default_generate_go_docs,
    write_generated_docs_fn: Callable = default_write_generated_docs,
):
    if not isinstance(classification, ClassificationResult):
        classification = ClassificationResult.from_dict(classification)
    notice_type = (classification.classification_basis or {}).get('notice_type', '')
    opportunity_payload = build_proposal_opportunity(
        {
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
        },
        requirements,
        notice_type=notice_type,
    )
    opportunity_payload_dict = opportunity_payload.payload if isinstance(opportunity_payload, ProposalOpportunityResult) else (to_serializable(opportunity_payload) or {})
    docs = clean_generated_docs(
        generate_go_docs_fn(
            opportunity_payload,
            build_proposal_score_payload(
                recommendation=recommendation,
                score=score,
                ai_reason=ai_reason,
                suggested_next_step=suggested_next_step,
                classification=classification,
                requirements=requirements,
            ),
        ),
        opportunity_payload,
    )
    written_docs = write_generated_docs_fn(os.path.join(target_dir, 'generated_docs'), docs)
    submission_package = assemble_submission_package(
        repo_root,
        _build_submission_opportunity(
            notice_id,
            opportunity_payload,
            {
                'title': title,
                'agency': agency,
                'subagency': subagency,
                'office': office,
                'set_aside': set_aside,
                'naics_code': naics_code,
                'deadline': deadline,
                'url': url,
            },
        ),
        classification,
        docs,
        requirements,
    )
    proposal_docx_path = None
    final_package_type = submission_package.package_type or 'full_proposal'
    proposal_docx_path = build_proposal_docx(
        repo_root,
        {
            'notice_id': notice_id,
            'title': opportunity_payload_dict.get('title', title),
            'agency': opportunity_payload_dict.get('agency', agency),
            'set_aside': opportunity_payload_dict.get('set_aside', set_aside),
            'naics_code': opportunity_payload_dict.get('naics_code', naics_code),
            'url': opportunity_payload_dict.get('url', url),
            'office': opportunity_payload_dict.get('office', office),
            'deadline': opportunity_payload_dict.get('deadline', deadline),
            'notice_type': opportunity_payload_dict.get('notice_type', notice_type),
            'clearance_required': opportunity_payload_dict.get('clearance_required', requirements.get('clearance_required', '')),
            'response_type': opportunity_payload_dict.get('response_type', requirements.get('response_type', '')),
            'contract_type': opportunity_payload_dict.get('contract_type', requirements.get('contract_type', '')),
            'contract_vehicle': opportunity_payload_dict.get('contract_vehicle', requirements.get('contract_vehicle', '')),
        },
        docs,
        folder_name,
        final_package_type,
    )
    submission_package = _attach_proposal_docx(submission_package, proposal_docx_path)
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
