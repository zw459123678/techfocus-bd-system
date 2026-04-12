import psycopg2

from app.db.connection import get_db_conn


def test_get_db_conn_retries_until_success(monkeypatch):
    attempts = []
    sleeps = []
    expected_conn = object()

    def fake_connect(**kwargs):
        attempts.append(kwargs)
        if len(attempts) < 3:
            raise psycopg2.OperationalError("db not ready")
        return expected_conn

    monkeypatch.setattr("app.db.connection.psycopg2.connect", fake_connect)
    monkeypatch.setattr("app.db.connection.time.sleep", lambda seconds: sleeps.append(seconds))

    conn = get_db_conn(retries=3, retry_delay_seconds=2)

    assert conn is expected_conn
    assert len(attempts) == 3
    assert sleeps == [2, 2]


def test_get_db_conn_raises_last_operational_error(monkeypatch):
    monkeypatch.setattr(
        "app.db.connection.psycopg2.connect",
        lambda **kwargs: (_ for _ in ()).throw(psycopg2.OperationalError("still down")),
    )

    try:
        get_db_conn(retries=2, retry_delay_seconds=0)
    except psycopg2.OperationalError as exc:
        assert "still down" in str(exc)
    else:
        raise AssertionError("Expected OperationalError")
