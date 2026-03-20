import os
from typing import Iterable, Optional


def persist_generated_docs(cur, notice_id: str, items: Iterable):
    for doc_type, path in items:
        with open(path, 'r', encoding='utf-8') as df:
            cur.execute(
                '''INSERT INTO generated_docs (notice_id, doc_type, content) VALUES (%s, %s, %s)''',
                (notice_id, doc_type, df.read())
            )


def persist_artifact_files(cur, notice_id: str, paths: Iterable[str]):
    for artifact_path in paths:
        if artifact_path and os.path.exists(artifact_path):
            with open(artifact_path, 'r', encoding='utf-8') as df:
                cur.execute(
                    '''INSERT INTO generated_docs (notice_id, doc_type, content) VALUES (%s, %s, %s)''',
                    (notice_id, os.path.basename(artifact_path), df.read())
                )
