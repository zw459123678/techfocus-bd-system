import time

import psycopg2

from app.common.config import POSTGRES_DB, POSTGRES_HOST, POSTGRES_PASSWORD, POSTGRES_PORT, POSTGRES_USER


def get_db_conn(retries=1, retry_delay_seconds=0):
    last_error = None
    attempts = max(1, int(retries))
    for attempt in range(1, attempts + 1):
        try:
            return psycopg2.connect(
                dbname=POSTGRES_DB,
                user=POSTGRES_USER,
                password=POSTGRES_PASSWORD,
                host=POSTGRES_HOST,
                port=POSTGRES_PORT,
            )
        except psycopg2.OperationalError as exc:
            last_error = exc
            if attempt >= attempts:
                break
            print(
                f"Database not ready yet ({attempt}/{attempts}); retrying in {retry_delay_seconds}s...",
                flush=True,
            )
            time.sleep(max(0, retry_delay_seconds))
    raise last_error
