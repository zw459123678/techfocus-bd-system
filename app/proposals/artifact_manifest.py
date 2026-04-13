import json
import os
from datetime import datetime
from typing import Dict, List

from app.common.type_models.serialization import to_serializable


def build_artifact_manifest(
    opportunity: Dict,
    classification: Dict,
    package_type: str,
    requirements: Dict,
    written_files: List[str],
    email_subject: str,
    review_policy: Dict,
    generator_version: str = 'v1',
) -> Dict:
    return {
        'manifest_version': '1.0',
        'generator_version': generator_version,
        'created_at': datetime.utcnow().isoformat() + 'Z',
        'opportunity': {
            'notice_id': opportunity.get('notice_id'),
            'title': opportunity.get('title'),
            'agency': opportunity.get('agency'),
            'url': opportunity.get('url'),
        },
        'classification_snapshot': to_serializable(classification),
        'package_type': package_type,
        'requirements_snapshot': to_serializable(requirements) or {},
        'review_policy': to_serializable(review_policy),
        'email_subject': email_subject,
        'artifacts': [
            {
                'path': path,
                'filename': os.path.basename(path),
            }
            for path in written_files
        ],
    }


def write_manifest(path: str, manifest: Dict):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
