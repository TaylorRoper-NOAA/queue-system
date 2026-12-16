#!/usr/bin/env python3

from datetime import datetime, timezone
from pathlib import Path
import sys
from contextlib import contextmanager
import sqlite3

def get_db_path() -> Path:
    """
    Returns database path based on queue-system directory 
    path as /path/to/queue-system/db/queue.db.
    """

    db_path = Path(__file__).resolve().parent.parent / "db" / "queue.db"
    return db_path

def utc_now() -> str:
    """
    Returns the current UTC datetime as %Y-%m-%dT%H:%M:%S.%fZ.
    """
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f") + "Z"

def err_exit(err_code: int, msg: None | str = None) -> None:
    if msg:
        print(msg)
    sys.exit(err_code)

@contextmanager
def connect():
    """
    Provides a SQLite database connection with all-or-nothing updates. The database 
    must already exist.
    """

    db_path = get_db_path()

    if not db_path.is_file():
        raise FileNotFoundError("Database does not exist. Run initialize.py first.")

    db_uri = get_db_path().as_uri()

    connection = sqlite3.connect(
        db_uri,
        uri=True,
        timeout=30,
    )

    connection.row_factory = sqlite3.Row

    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")

        yield connection

        connection.commit()

    except BaseException:
        connection.rollback()
        raise

    finally:
        connection.close()
