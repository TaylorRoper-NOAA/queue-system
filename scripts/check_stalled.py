#!/usr/bin/env python3

import sys
import json
import sqlite3
from datetime import datetime

from utils import utc_now, connect, err_exit

"""
Checks if there is a currently active job and if so, checks how many seconds since the 
job's state_last_updated_datetime. If the time exceeds max_runtime_seconds, the job's state
is updated to stalled. Default max runtime is one hour. Prints updated row as JSON to stdout.
"""

def find_stalled_job(connection: sqlite3.Connection, max_runtime_seconds: int, now: datetime) -> dict[str, int | str | None]:
    """
    If a job is active, check its last updated time is more than max_runtime_seconds ago.
    Returns any stalled job as dict.
    """

    # get active job if any
    row = connection.execute(
        """
        SELECT *
        FROM queue
        WHERE state = 'active'
        LIMIT 1;
        """
    ).fetchone()

    if row is None:
        return {}

    # check if job is stalled
    last_updated = datetime.strptime(row["state_last_updated_datetime"], "%Y-%m-%dT%H:%M:%S.%fZ")
    elapsed_seconds = (now - last_updated).total_seconds()

    if elapsed_seconds <= max_runtime_seconds:
        return {}
    
    return dict(row)

def update_stalled_job(connection: sqlite3.Connection, job_id: int, now: str) -> None:
    """
    Updates active job to stalled.
    """

    # update job to stalled state
    result = connection.execute(
        """
        UPDATE queue
        SET
            state = 'stalled',
            state_last_updated_datetime = ?
        WHERE job_id = ?
            AND state = 'active';
        """,
        (now, job_id)
    )
    
    if result.rowcount != 1:
        raise RuntimeError(f"Failed to update job {job_id} as stalled.")

def check_stalled(max_runtime_seconds: int) -> dict[str, int | str | None]:
    """
    Checks if there is a currently active job and if so, checks how many seconds since the 
    job's state_last_updated_datetime. If the time exceeds max_runtime_seconds, the job's state
    is updated to stalled. Default max runtime is one hour. Returns updated job as dict.
    """

    with connect() as connection:
        connection.execute("BEGIN IMMEDIATE;")

        # find stalled job
        now = utc_now()

        stalled_job = find_stalled_job(connection, max_runtime_seconds, datetime.strptime(now, "%Y-%m-%dT%H:%M:%S.%fZ"))

        if not stalled_job:
            return {}

        # update job to stalled state
        update_stalled_job(connection, int(stalled_job["job_id"]), now)

        stalled_job["state"] = "stalled"
        stalled_job["state_last_updated_datetime"] = now

        return stalled_job

if __name__ == "__main__":

    argv = sys.argv
    usage = f"Usage: {argv[0]} [max_runtime_seconds]"
    
    if len(argv) > 2:
        err_exit(1, usage)

    # default max_runtime_seconds
    max_runtime_seconds = 3600

    if len(sys.argv) == 2:
        try:
            max_runtime_seconds = int(argv[1])
            if max_runtime_seconds < 0:
                err_exit(1, "Maximum runtime must be a non-negative integer.")

        except ValueError:
            err_exit(1, usage)

    try:
        output = check_stalled(max_runtime_seconds)
        print(json.dumps(output))

    except sqlite3.IntegrityError as e:
        err_exit(1, f"Data integrity error: {e}")

    except sqlite3.Error as e:
        err_exit(2, f"Database error: {e}")

    except RuntimeError as e:
        err_exit(3, f"Application error: {e}")

    except ValueError as e:
        err_exit(4, str(e))
