#!/usr/bin/env python3
import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.proposals.docx_payload_builder import build_docx_payload_seed_from_opportunity
from scripts.docx.docx_render_from_json import render


def _slug(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("_") or "docx_payload"


def _default_base_name(opportunity: dict) -> str:
    notice_id = (
        opportunity.get("solicitation_number")
        or opportunity.get("source_record_id")
        or opportunity.get("opportunity_id")
        or "unknown_notice"
    )
    return _slug(str(notice_id))


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build a seed/fallback DOCX payload JSON from a stored opportunity.json and optionally "
            "render the final DOCX."
        )
    )
    parser.add_argument("opportunity_json", help="Path to the captured opportunity.json file.")
    parser.add_argument(
        "--out-dir",
        default=str(REPO_ROOT / "tmp" / "docx_from_opportunity"),
        help="Directory for generated payload JSON and DOCX files.",
    )
    parser.add_argument(
        "--json-only",
        action="store_true",
        help="Only write the payload JSON, do not render the DOCX.",
    )
    args = parser.parse_args()

    opportunity_path = Path(args.opportunity_json).resolve()
    if not opportunity_path.exists():
        print(f"Not found: {opportunity_path}")
        return 2

    opportunity = json.loads(opportunity_path.read_text(encoding="utf-8"))
    payload = build_docx_payload_seed_from_opportunity(opportunity)
    base_name = _default_base_name(opportunity)
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    payload_path = out_dir / f"{base_name}.json"
    docx_path = out_dir / f"{base_name}.docx"
    payload_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(payload_path)

    if args.json_only:
        return 0

    render(str(payload_path), str(docx_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
