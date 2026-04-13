import json
from pathlib import Path

from app.proposals.docx_payload_builder import build_docx_payload_seed_from_opportunity


def test_real_knowledge_assets_populate_seed_tables():
    repo_root = Path(__file__).resolve().parents[2]
    opportunity_path = repo_root / "downloads/runs/2026-04-12_145116/GO_Opportunities/9d372e88818f4003868cec5818889602_6525VHA Enterprise Mammography Tracking System VA2/opportunity.json"
    opportunity = json.loads(opportunity_path.read_text(encoding="utf-8"))

    payload = build_docx_payload_seed_from_opportunity(opportunity)
    sections = {section["key"]: section for section in payload["sections"]}

    technical_rows = sections["technical_capability_matrix"]["table"]["rows"]
    personnel_rows = sections["key_personnel"]["table"]["rows"]
    past_performance_rows = sections["past_performance"]["table"]["rows"]

    assert technical_rows
    assert personnel_rows
    assert past_performance_rows
    assert payload["meta"]["selected_company_context"]["company_knowledge_base"]["technical_capabilities"]
