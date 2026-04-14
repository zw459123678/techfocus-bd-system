from dataclasses import replace
import json
import os
import shutil
from typing import Callable, Dict, List

from app.common.type_models.proposals import ProposalOpportunityResult, SubmissionPackageResult
from app.common.type_models.rules import ClassificationResult
from app.proposals.doc_generation import generate_go_docs as default_generate_go_docs, write_generated_docs as default_write_generated_docs
from app.proposals.artifact_storage import store_proposal_artifact
from app.proposals.pdf_conversion import convert_docx_to_pdf
from app.proposals.proposal_cleanup import clean_generated_docs
from app.proposals.proposal_docx import build_proposal_docx
from app.proposals.proposal_input import build_proposal_opportunity, build_proposal_score_payload
from app.opportunity.requirement_extractor import extract_requirements
from app.workflow.workflow import assemble_submission_package


def build_target_dir(run_downloads_dir: str, recommendation: str, folder_name: str) -> str:
    if recommendation == 'GO':
        target_dir = os.path.join(run_downloads_dir, 'GO_Opportunities', folder_name)
    else:
        target_dir = os.path.join(run_downloads_dir, 'NOGO_Opportunities', folder_name)
    os.makedirs(target_dir, exist_ok=True)
    return target_dir


def generate_requirements(title: str, description: str, pdf_text: str) -> Dict:
    return extract_requirements(title, description, pdf_text)


def _build_submission_opportunity(notice_id: str, opportunity_payload: ProposalOpportunityResult, defaults: Dict) -> Dict:
    return {
        'notice_id': notice_id,
        'title': opportunity_payload.title or defaults.get('title', ''),
        'agency': opportunity_payload.agency or defaults.get('agency', ''),
        'subagency': opportunity_payload.subagency or defaults.get('subagency', ''),
        'office': opportunity_payload.office or defaults.get('office', ''),
        'set_aside': opportunity_payload.set_aside or defaults.get('set_aside', ''),
        'naics_code': opportunity_payload.naics_code or defaults.get('naics_code', ''),
        'deadline': opportunity_payload.deadline or defaults.get('deadline', ''),
        'url': opportunity_payload.url or defaults.get('url', ''),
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


def _attach_proposal_pdf(submission_package: SubmissionPackageResult) -> SubmissionPackageResult:
    proposal_docx_path = submission_package.proposal_docx_path
    if not (proposal_docx_path and os.path.exists(proposal_docx_path)):
        return submission_package

    package_pdf_path = convert_docx_to_pdf(proposal_docx_path)
    if not (package_pdf_path and os.path.exists(package_pdf_path)):
        return submission_package

    written_files = list(submission_package.written_files)
    if package_pdf_path not in written_files:
        written_files.append(package_pdf_path)

    updated_submission_package = replace(
        submission_package,
        written_files=written_files,
        proposal_pdf_path=package_pdf_path,
    )

    metadata_path = updated_submission_package.metadata_path
    if metadata_path and os.path.exists(metadata_path):
        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        metadata['written_files'] = updated_submission_package.written_files
        metadata['final_proposal_pdf'] = package_pdf_path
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
    classification: ClassificationResult,
    recommendation: str,
    score: Dict,
    ai_reason: str,
    suggested_next_step: str,
    requirements: Dict,
    folder_name: str,
    generate_go_docs_fn: Callable = default_generate_go_docs,
    write_generated_docs_fn: Callable = default_write_generated_docs,
    docs_override: Dict[str, str] = None,
    strict_docs_override: bool = False,
):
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
            docs_override=docs_override,
            strict_override=strict_docs_override,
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
            'title': opportunity_payload.title or title,
            'agency': opportunity_payload.agency or agency,
            'set_aside': opportunity_payload.set_aside or set_aside,
            'naics_code': opportunity_payload.naics_code or naics_code,
            'url': opportunity_payload.url or url,
            'office': opportunity_payload.office or office,
            'deadline': opportunity_payload.deadline or deadline,
            'notice_type': opportunity_payload.notice_type or notice_type,
            'clearance_required': opportunity_payload.clearance_required or requirements.get('clearance_required', ''),
            'response_type': opportunity_payload.response_type or requirements.get('response_type', ''),
            'contract_type': opportunity_payload.contract_type or requirements.get('contract_type', ''),
            'contract_vehicle': opportunity_payload.contract_vehicle or requirements.get('contract_vehicle', ''),
        },
        docs,
        folder_name,
        final_package_type,
    )
    submission_package = _attach_proposal_docx(submission_package, proposal_docx_path)
    submission_package = _attach_proposal_pdf(submission_package)
    submission_package = store_proposal_artifact(
        submission_package,
        notice_id,
        submission_package.proposal_docx_path,
        submission_package.proposal_pdf_path,
    )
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
