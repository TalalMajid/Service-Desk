from contextlib import contextmanager

import psycopg2
import psycopg2.extras

from config import Config

_schema_ready = False

SCHEMA = """
SELECT pg_advisory_xact_lock(727001);

CREATE TABLE IF NOT EXISTS requests (
    id              SERIAL PRIMARY KEY,
    code            VARCHAR(12) UNIQUE NOT NULL,
    title           VARCHAR(120) NOT NULL,
    description     TEXT NOT NULL,
    requester_name  VARCHAR(80) NOT NULL,
    requester_email VARCHAR(120) NOT NULL,
    category        VARCHAR(40) NOT NULL,
    priority        VARCHAR(10) NOT NULL DEFAULT 'Medium',
    status          VARCHAR(20) NOT NULL DEFAULT 'Pending',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS request_events (
    id          SERIAL PRIMARY KEY,
    request_id  INTEGER NOT NULL REFERENCES requests(id) ON DELETE CASCADE,
    status      VARCHAR(20) NOT NULL,
    note        TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""


def get_conn():
    return psycopg2.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        dbname=Config.DB_NAME,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        connect_timeout=3,
    )


@contextmanager
def cursor():
    """Open a connection, yield a dict cursor, commit on success, roll back on error."""
    conn = get_conn()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                yield cur
    finally:
        conn.close()


def is_available():
    try:
        get_conn().close()
        return True
    except psycopg2.Error:
        return False


def ensure_schema():
    """Create tables on first use, so the app can start before the database exists."""
    global _schema_ready
    if _schema_ready:
        return
    with cursor() as cur:
        cur.execute(SCHEMA)
    _schema_ready = True