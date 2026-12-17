#!/usr/bin/env python3

import os
from pathlib import Path
import sqlite3
import sys

from utils import get_db_path, err_exit

"""
Initializes the database. No database overwrites are allowed. If recreating the database,
remove database manually before initializing. Database is stored in /path/to/queue-system/db/queue.db.
The database is automatically initialized when building the Docker image.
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
    Attempts to create database path and intializes database
    with queue table.
    """
    db_path = get_db_path()
    db_created = False
    connection = None

    # create rw database file only if it doesn't already exist
    try:
        os.makedirs(db_path.parent, exist_ok=True)
        
        db_file = os.open(db_path, os.O_CREAT | os.O_EXCL, 0o600)
        os.close(db_file)
        db_created = True

        connection = sqlite3.connect(
            str(db_path),
            timeout=5,
        )

        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA synchronous = FULL")
        connection.executescript(SCHEMA)

    except BaseException:
        if connection is not None:
            connection.rollback()
            connection.close()
            connection = None

        if db_created:
            for suffix in ("", "-wal", "-shm"):
                path = Path(str(db_path) + suffix)
                if path.exists():
                    path.unlink()

        raise

    finally:
        if connection is not None:
            connection.close()

if __name__ == "__main__":

    try:
        initialize()

    except FileExistsError:
        err_exit(1, "Database already exists. No overwrites are allowed. Exiting.")

    except (sqlite3.Error, OSError) as e:
        err_exit(2, f"Database initialization error: {e}")
