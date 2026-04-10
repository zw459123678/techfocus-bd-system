import argparse
import json
import os
import sys
from typing import Dict, List

SCRIPT_DIR = os.path.dirname(__file__)
REPO_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from app.pipeline.pipeline_runtime import get_db_conn
from app.rules.rule_engine import evaluate_record, classify_opportunity
from app.scoring.score_persistence import persist_score


def _coalesce(*values):
    for value in values:
        if value not in (None, '', [], {}):
            return value
    return None


def _parse_json(text, default):
    if not text:
        return default
    try:
        return json.loads(text)
    except Exception:
        return default


def _build_record_from_row(row: Dict) -> Dict:
    canonical = _parse_json(row.get('canonical_json'), {})
    if isinstance(canonical, dict) and canonical:
        record = {}
        source_record_id = canonical.get('source_record_id') or row.get('source_record_id') or row.get('notice_id')
        record['_id'] = source_record_id
        record['solicitationNumber'] = canonical.get('solicitation_number') or row.get('solicitation_number') or row.get('notice_id')
        record['title'] = canonical.get('title') or row.get('title')
        record['department'] = canonical.get('agency') or row.get('agency')
        record['subTier'] = canonical.get('sub_agency') or row.get('subagency')
        record['office'] = canonical.get('office') or row.get('office')
        record['naicsCode'] = row.get('naics_code') or ', '.join(canonical.get('naics', []) or [])
        record['typeOfSetAsideDescription'] = row.get('set_aside') or ', '.join(canonical.get('set_aside', []) or [])
        record['publishDate'] = row.get('posted_date')
        record['postedDate'] = row.get('posted_date')
        record['modifiedDate'] = row.get('updated_date') or row.get('last_processed_at')
        record['archiveDate'] = row.get('inactive_date')
        record['responseDate'] = row.get('deadline')
        record['responseDeadline'] = row.get('deadline')
        record['responseDeadLine'] = row.get('deadline')
        record['noticeType'] = row.get('notice_type') or canonical.get('notice_type')
        record['type'] = row.get('notice_type') or canonical.get('notice_type')
        record['description'] = row.get('normalized_description') or row.get('description') or canonical.get('normalized_description') or canonical.get('raw_description')
        record['uiLink'] = row.get('url') or ((canonical.get('links') or {}).get('sam'))
        return record

    return {
        '_id': row.get('source_record_id') or row.get('notice_id'),
        'solicitationNumber': row.get('solicitation_number') or row.get('notice_id'),
        'title': row.get('title'),
        'department': row.get('agency'),
        'subTier': row.get('subagency'),
        'office': row.get('office'),
        'naicsCode': row.get('naics_code'),
        'typeOfSetAsideDescription': row.get('set_aside'),
        'publishDate': row.get('posted_date'),
        'postedDate': row.get('posted_date'),
        'modifiedDate': row.get('updated_date') or row.get('last_processed_at'),
        'archiveDate': row.get('inactive_date'),
        'responseDate': row.get('deadline'),
        'responseDeadline': row.get('deadline'),
        'responseDeadLine': row.get('deadline'),
        'noticeType': row.get('notice_type'),
        'type': row.get('notice_type'),
        'description': row.get('normalized_description') or row.get('description'),
        'uiLink': row.get('url'),
    }


def _derive_reason(rule_eval: Dict, row: Dict) -> str:
    reasons = list(rule_eval.get('reasons') or [])
    if reasons:
        return '; '.join(reasons)
    recommendation = (row.get('last_recommendation') or row.get('go_type') or 'NO-GO').strip()
    notice_type = row.get('notice_type') or 'unknown'
    if recommendation == 'WATCH':
        return f'Historical WATCH backfill; notice type: {notice_type}'
    return f'Historical {recommendation} backfill; no stored scoring reason available; notice type: {notice_type}'


def run(batch_size: int = 100, max_batches: int = 1):
    conn = get_db_conn()
    cur = conn.cursor()
    processed = 0
    for batch_index in range(max_batches):
        cur.execute(
            """
            SELECT
                o.notice_id,
                o.title,
                o.agency,
                o.subagency,
                o.office,
                o.naics_code,
                o.set_aside,
                o.posted_date::text,
                o.updated_date::text,
                o.deadline::text,
                o.inactive_date::text,
                o.description,
                o.url,
                o.last_recommendation,
                o.go_type,
                o.notice_type,
                o.source_record_id,
                o.solicitation_number,
                o.canonical_json,
                o.normalized_description,
                o.last_processed_at::text,
                o.subagency
            FROM opportunities o
            LEFT JOIN opportunity_scores s ON s.notice_id = o.notice_id
            WHERE s.notice_id IS NULL
            ORDER BY o.last_processed_at DESC NULLS LAST, o.created_at DESC NULLS LAST
            LIMIT %s
            """,
            (batch_size,),
        )
        cols = [d[0] for d in cur.description]
        rows = [dict(zip(cols, row)) for row in cur.fetchall()]
        if not rows:
            print('No more opportunities missing score rows.')
            break

        for row in rows:
            record = _build_record_from_row(row)
            rule_eval = evaluate_record(record)
            recommendation = 'WATCH' if rule_eval.get('rule_disposition') == 'watch' else (row.get('last_recommendation') or row.get('go_type') or 'NO-GO')
            classification = classify_opportunity(rule_eval, ai_recommendation=recommendation, score={'total_score': 0})
            combined_reason = _derive_reason(rule_eval, row)
            persist_score(
                cur,
                row['notice_id'],
                rule_eval,
                classification,
                recommendation,
                {
                    'capability_fit': 0,
                    'accessibility': 0,
                    'agency_fit': 0,
                    'timing_actionability': 0,
                    'competition_risk': 0,
                    'contract_type_fit': 0,
                    'strategic_value': 0,
                    'total_score': 0,
                    'win_probability': '',
                    'risks': [],
                    'missing_capabilities': [],
                    'model_version': 'historical_rule_backfill_v1',
                },
                combined_reason,
                '',
                None,
            )
            processed += 1
        conn.commit()
        print(f'Backfilled batch {batch_index + 1}: {len(rows)} score rows.')

    cur.close()
    conn.close()
    print(f'Total backfilled this run: {processed}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Backfill missing opportunity_scores rows for historical opportunities.')
    parser.add_argument('--batch-size', type=int, default=100)
    parser.add_argument('--max-batches', type=int, default=1)
    args = parser.parse_args()
    run(batch_size=args.batch_size, max_batches=args.max_batches)
