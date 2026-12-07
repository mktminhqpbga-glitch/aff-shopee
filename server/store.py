"""Durable local storage. Every write operation runs in a SQLite transaction."""
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

DATA = Path(os.environ.get('AFF_DATA_DIR', '.data')).resolve()
DATA.mkdir(parents=True, exist_ok=True, mode=0o700)
MEDIA = DATA / 'media'
MEDIA.mkdir(exist_ok=True, mode=0o700)


def now():
    return datetime.now(timezone.utc).isoformat()


def uid(prefix):
    return f'{prefix}_{uuid4().hex[:16]}'


@contextmanager
def transaction(write=True):
    con = sqlite3.connect(DATA / 'studio.sqlite', timeout=30)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA foreign_keys=ON')
    try:
        con.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def init():
    # WAL lets polling readers and background writes make progress independently.
    with sqlite3.connect(DATA / 'studio.sqlite', timeout=30) as con:
        con.execute('PRAGMA journal_mode=WAL')
    with transaction() as con:
        con.executescript('''
        CREATE TABLE IF NOT EXISTS records (
            kind TEXT NOT NULL, id TEXT NOT NULL, body TEXT NOT NULL,
            PRIMARY KEY(kind, id)
        );
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, item_id TEXT NOT NULL, kind TEXT NOT NULL,
            status TEXT NOT NULL, input TEXT NOT NULL, error TEXT,
            created TEXT NOT NULL, updated TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS jobs_queue ON jobs(status, created);
        CREATE UNIQUE INDEX IF NOT EXISTS active_job ON jobs(item_id, kind)
            WHERE status IN ('queued', 'running');
        ''')
        con.execute('CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value INTEGER NOT NULL)')
        con.execute("INSERT OR IGNORE INTO metadata(key,value) VALUES('revision',0)")
        for table in ('records', 'jobs'):
            for event in ('INSERT', 'UPDATE', 'DELETE'):
                con.execute(f'''CREATE TRIGGER IF NOT EXISTS revision_{table}_{event}
                    AFTER {event} ON {table} BEGIN
                    UPDATE metadata SET value=value+1 WHERE key='revision'; END''')
        # Processes are not retained when the Cloud machine restarts.
        con.execute("UPDATE jobs SET status='failed', error='Tiến trình đã dừng. Có thể chạy lại tác vụ.', updated=? WHERE status='running'", (now(),))


def get(con, kind, id):
    row = con.execute('SELECT body FROM records WHERE kind=? AND id=?', (kind, id)).fetchone()
    if not row:
        raise ValueError('Không tìm thấy bản ghi.')
    return json.loads(row['body'])


def all_records(con, kind):
    return [json.loads(row['body']) for row in con.execute('SELECT body FROM records WHERE kind=? ORDER BY rowid DESC', (kind,))]


def put(con, kind, body):
    con.execute('INSERT INTO records(kind,id,body) VALUES(?,?,?) ON CONFLICT(kind,id) DO UPDATE SET body=excluded.body',
                (kind, body['id'], json.dumps(body, ensure_ascii=False)))
