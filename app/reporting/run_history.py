from datetime import datetime
from typing import Iterable, List, Sequence, Tuple


RUN_HISTORY_HEADERS = (
    "run_id",
    "started_at",
    "finished_at",
    "raw_hits",
    "unique_hits",
    "go_count",
    "watch_count",
    "no_go_count",
    "processing_error_count",
    "go_emails_sent",
    "summary_email_sent",
)


def fetch_recent_pipeline_runs(cur, limit: int = 10) -> List[Tuple]:
    if _has_processing_error_count(cur):
        cur.execute(
            """
            SELECT
                run_id,
                started_at,
                finished_at,
                raw_hits,
                unique_hits,
                go_count,
                watch_count,
                no_go_count,
                processing_error_count,
                go_emails_sent,
                summary_email_sent
            FROM pipeline_runs
            ORDER BY started_at DESC
            LIMIT %s
            """,
            (limit,),
        )
    else:
        cur.execute(
            """
            SELECT
                run_id,
                started_at,
                finished_at,
                raw_hits,
                unique_hits,
                go_count,
                watch_count,
                no_go_count,
                0 AS processing_error_count,
                go_emails_sent,
                summary_email_sent
            FROM pipeline_runs
            ORDER BY started_at DESC
            LIMIT %s
            """,
            (limit,),
        )
    return list(cur.fetchall())


def persist_run_history(cur, run_id: str, notice_id: str, recommendation: str, content_hash: str, was_emailed: bool, email_reason: str):
    cur.execute(
        '''
        INSERT INTO opportunity_run_history (run_id, notice_id, recommendation, content_hash, was_emailed, email_reason)
        VALUES (%s, %s, %s, %s, %s, %s)
        ''',
        (run_id, notice_id, recommendation, content_hash, was_emailed, email_reason)
    )


def format_recent_pipeline_runs(rows: Sequence[Tuple]) -> str:
    if not rows:
        return "No pipeline runs found."

    table_rows = [RUN_HISTORY_HEADERS]
    for row in rows:
        table_rows.append(
            (
                row[0],
                _format_ts(row[1]),
                _format_ts(row[2]),
                str(row[3]),
                str(row[4]),
                str(row[5]),
                str(row[6]),
                str(row[7]),
                str(row[8]),
                str(row[9]),
                "yes" if row[10] else "no",
            )
        )

    widths = _column_widths(table_rows)
    return "\n".join(_render_row(row, widths) for row in table_rows)


def _format_ts(value) -> str:
    if value is None:
        return "-"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


def _column_widths(rows: Iterable[Tuple[str, ...]]) -> List[int]:
    widths: List[int] = []
    for row in rows:
        if not widths:
            widths = [0] * len(row)
        for idx, value in enumerate(row):
            widths[idx] = max(widths[idx], len(value))
    return widths


def _render_row(row: Tuple[str, ...], widths: Sequence[int]) -> str:
    return "  ".join(value.ljust(widths[idx]) for idx, value in enumerate(row))


def _has_processing_error_count(cur) -> bool:
    cur.execute(
        """
        SELECT 1
        FROM information_schema.columns
        WHERE table_name = 'pipeline_runs' AND column_name = 'processing_error_count'
        """
    )
    return cur.fetchone() is not None
