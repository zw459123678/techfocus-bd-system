import json
from pathlib import Path
from typing import Dict, Tuple

from app.doc_generator import build_session_writeback_seed
from app.pipeline.pipeline_helpers import generate_docs_and_package
from app.proposals.proposal_cleanup import clean_generated_docs, enrich_opportunity_header_fields
from app.session_writeback import load_session_writeback_docs, write_session_writeback_template


def build_opportunity_payload_from_json(opportunity: Dict) -> Dict:
    requirements = opportunity.get('parsed_requirements', {}) or {}
    classification = opportunity.get('classification', {}) or {}
    notice_id = opportunity.get('solicitation_number') or opportunity.get('source_record_id') or 'unknown_notice'
    return enrich_opportunity_header_fields(
        {
            'title': opportunity.get('title', ''),
            'notice_id': notice_id,
            'agency': opportunity.get('agency') or '',
            'subagency': opportunity.get('sub_agency') or '',
            'office': opportunity.get('office') or '',
            'naics_code': ((opportunity.get('naics') or [''])[0] if isinstance(opportunity.get('naics'), list) and opportunity.get('naics') else ''),
            'set_aside': ((opportunity.get('set_aside') or [''])[0] if isinstance(opportunity.get('set_aside'), list) and opportunity.get('set_aside') else ''),
            'deadline': opportunity.get('due_date') or '',
            'url': (opportunity.get('links') or {}).get('sam', ''),
            'description': opportunity.get('normalized_description') or opportunity.get('raw_description') or '',
            'notice_type': opportunity.get('notice_type', ''),
            'clearance_required': requirements.get('clearance_required', ''),
            'response_type': requirements.get('response_type', ''),
            'contract_type': requirements.get('contract_type', ''),
            'contract_vehicle': requirements.get('contract_vehicle', ''),
        },
        requirements,
    )


def build_ai_score_from_json(opportunity: Dict, reason: str = 'Manual session writeback draft.') -> Dict:
    return {
        'classification': opportunity.get('classification', {}),
        'requirements': opportunity.get('parsed_requirements', {}),
        'reason': reason,
    }


def create_writeback_template_from_opportunity_json(opportunity_path: str) -> Tuple[str, Dict]:
    opportunity = json.loads(Path(opportunity_path).read_text(encoding='utf-8'))
    payload = build_session_writeback_seed(
        build_opportunity_payload_from_json(opportunity),
        build_ai_score_from_json(opportunity),
    )
    path = write_session_writeback_template(payload['notice_id'], payload['package_type'], payload)
    return path, payload


def validate_writeback_payload(payload: Dict) -> Dict:
    errors = []
    docs = payload.get('docs')
    if not isinstance(docs, dict):
        errors.append('docs must be a JSON object.')
        docs = {}
    if not payload.get('notice_id'):
        errors.append('notice_id is required.')
    if not payload.get('package_type'):
        errors.append('package_type is required.')
    nonempty_docs = {k: str(v).strip() for k, v in docs.items() if v is not None and str(v).strip()}
    if not nonempty_docs:
        errors.append('docs must contain at least one non-empty artifact.')
    return {
        'ok': not errors,
        'errors': errors,
        'doc_keys': sorted(nonempty_docs.keys()),
    }


def finalize_from_writeback(opportunity_path: str, repo_root: str, target_dir: str = None) -> Dict:
    opportunity = json.loads(Path(opportunity_path).read_text(encoding='utf-8'))
    classification = opportunity.get('classification', {}) or {}
    requirements = opportunity.get('parsed_requirements', {}) or {}
    scoring = opportunity.get('scoring', {}) or {}
    notice_id = opportunity.get('solicitation_number') or opportunity.get('source_record_id') or 'unknown_notice'
    folder_name = Path(opportunity_path).resolve().parent.name
    final_target_dir = target_dir or str(Path(opportunity_path).resolve().parent)

    package_type_hint = 'archive_only'
    if classification.get('go_type') == 'GO_CAPTURE':
        package_type_hint = 'capture_response'
    elif classification.get('go_type') == 'GO_BID':
        package_type_hint = 'full_proposal' if classification.get('tier') == 'MUST_BID' else 'fast_bid'
    elif classification.get('go_type') == 'WATCH':
        package_type_hint = 'opportunity_light'
    elif classification.get('go_type') == 'GO_INTEL':
        package_type_hint = 'intel_only'

    session_docs = load_session_writeback_docs(notice_id, package_type_hint)
    validation = validate_writeback_payload({
        'notice_id': notice_id,
        'package_type': package_type_hint,
        'docs': session_docs or {},
    })
    if not validation['ok']:
        raise ValueError('; '.join(validation['errors']))

    recommendation = 'GO' if classification.get('go_type') in {'GO_BID', 'GO_CAPTURE'} else 'WATCH'
    docs, written_docs, submission_package, proposal_docx_path = generate_docs_and_package(
        repo_root=repo_root,
        target_dir=final_target_dir,
        notice_id=notice_id,
        title=opportunity.get('title', ''),
        agency=opportunity.get('agency') or '',
        subagency=opportunity.get('sub_agency') or '',
        office=opportunity.get('office') or '',
        naics_code=((opportunity.get('naics') or [''])[0] if isinstance(opportunity.get('naics'), list) and opportunity.get('naics') else ''),
        set_aside=((opportunity.get('set_aside') or [''])[0] if isinstance(opportunity.get('set_aside'), list) and opportunity.get('set_aside') else ''),
        deadline=opportunity.get('due_date') or '',
        url=(opportunity.get('links') or {}).get('sam', ''),
        description=opportunity.get('normalized_description') or opportunity.get('raw_description') or '',
        classification=classification,
        recommendation=recommendation,
        score={
            'win_probability': scoring.get('win_probability', ''),
            'risks': [],
            'missing_capabilities': [],
        },
        ai_reason='Generated from session writeback docs.',
        suggested_next_step='Session writeback finalize completed.',
        requirements=requirements,
        folder_name=folder_name,
    )
    return {
        'notice_id': notice_id,
        'docs': docs,
        'written_docs': written_docs,
        'submission_package': submission_package,
        'proposal_docx_path': proposal_docx_path,
        'validation': validation,
    }
