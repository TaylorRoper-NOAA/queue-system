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
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")

def err_exit(err_code: int, msg: None | str = None) -> None:
    if msg:
        print(msg)
    sys.exit(err_code)

def exception_handler(exception: Exception):
    """
    Handles application and database exceptions by passing appropriate
    exit code and error message to err_exit().
    """

    if isinstance(exception, ValueError):
        err_exit(1, str(exception))

    elif isinstance(exception, sqlite3.IntegrityError):
        err_exit(1, f"Data integrity error: {exception}")

    elif isinstance(exception, FileExistsError):
        err_exit(1, "Database already exists. No overwrites are allowed.")

    elif isinstance(exception, sqlite3.Error):
        err_exit(2, f"Database error: {exception}")

    elif isinstance(exception, LookupError):
        err_exit(3, str(exception))

    elif isinstance(exception, RuntimeError):
        err_exit(3, f"Application error: {exception}")

    else:
        err_exit(5, f"Unexpected error: {exception}")

@contextmanager
def connect():
    """
    Provides a SQLite database connection with all-or-nothing updates. The database 
    must already exist.
    """

    db_path = get_db_path()

    if not db_path.is_file():
        raise FileNotFoundError("Database does not exist. Run initialize.py first.")

    db_uri = db_path.as_uri()

    connection = sqlite3.connect(
        db_uri,
        uri=True,
        timeout=5,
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
