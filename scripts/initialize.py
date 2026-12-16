#!/usr/bin/env python3

import os
from pathlib import Path
import sqlite3
import sys

from utils import get_db_path

"""
Initializes the database. No database overwrites are allowed. If recreating the database,
remove database manually before initializing. Database is stored in /path/to/queue-system/db/queue.db.
"""

# defining database schema
SCHEMA = """
BEGIN IMMEDIATE;

CREATE TABLE queue (
    job_id INTEGER PRIMARY KEY,

    filepath TEXT NOT NULL
        CHECK (length(trim(filepath)) > 0),

    state TEXT NOT NULL DEFAULT 'pending'
        CHECK (
            state IN (
                'pending',
                'active',
                'complete',
                'stalled',
                'error'
            )
        ),

    queued_datetime TEXT NOT NULL,

    state_last_updated_datetime TEXT NOT NULL,

    error_code INTEGER,

    error_message TEXT,

    CHECK (
        (state IN ('pending', 'active', 'stalled')
            AND error_code IS NULL)
        OR
        (state = 'complete'
            AND error_code = 0)
        OR
        (state = 'error'
            AND error_code IS NOT NULL
            AND error_code != 0)
    )
);

-- no more than one job can be active at a time
CREATE UNIQUE INDEX idx_single_active
    ON queue (state)
    WHERE state = 'active';

-- retrieval of pending jobs
CREATE INDEX idx_retrieve_pending
    ON queue (queued_datetime, job_id)
    WHERE state = 'pending';

-- stalled-job detection
CREATE INDEX idx_detect_stalled
    ON queue (state_last_updated_datetime)
    WHERE state = 'active';

COMMIT;
"""

def initialize() -> None:
    """
    Creates database path or exits if already exists then intializes database
    with queue table. This should be run once manually at startup.
    """
    db_path = get_db_path()

    # create rw database file only if it doesn't already exist
    try:
        os.open(db_path, os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        print("Database already exists. No overwrites are allowed. Exiting.")
        sys.exit(1)

    connection = None

    try:
        connection = sqlite3.connect(
            str(db_path),
            timeout=30,
        )

        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA synchronous = FULL")
        connection.executescript(SCHEMA)

    except Exception as e:
        if connection is not None:
            connection.rollback()

        for suffix in ("", "-wal", "-shm"):
            path = Path(str(db_path) + suffix)
            if path.exists():
                path.unlink()

        print(f"exception: {e}")

    finally:
        if connection is not None:
            connection.close()

if __name__ == "__main__":
    initialize()
