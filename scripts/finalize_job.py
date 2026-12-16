#!/usr/bin/env python3

import sys
import json
import sqlite3

from utils import utc_now, connect, err_exit

"""
Finalize an active job in queue. Error code of zero switches state to complete while
nonzero error code switches state to error. Returns updated job info as JSON.
"""

def finalize_job(job_id: int, error_code: int, error_message: str | None = None) -> dict[str, int | str]:
    """
    Finalize an active job in queue. Error code of zero switches state to complete while
    nonzero error code switches state to error.
    """

    output = {}

    with connect() as connection:
        connection.execute("BEGIN IMMEDIATE;")

        # verify that job exists and is currently active
        row = connection.execute(
            """
            SELECT *
            FROM queue
            WHERE job_id = ?;
            """,
            (job_id,)
        ).fetchone()

        if row is None:
            err_exit(3, f"Job ID {job_id} does not exist.")

        if row["state"] != "active":
            err_exit(4, f"Job ID {job_id} is currently in {row['state']} state and is not active.")

        now = utc_now()

        # update job state
        updated_state = "complete" if error_code == 0 else "error"
        row = connection.execute(
            """
            UPDATE queue
            SET
                state = ?,
                state_last_updated_datetime = ?,
                error_code = ?,
                error_message = ?
            WHERE job_id = ?
                AND state = 'active';
            """,
            (updated_state, now, error_code, error_message, job_id)
        )

        if row.rowcount != 1:
            raise RuntimeError(f"Failed to finalize job {job_id}.")

        output = dict(row)

    output["job_id"] = job_id
    output["state"] = updated_state
    output["state_last_updated_datetime"] = now
    output["error_code"] = error_code
    output["error_message"] = error_message

    return output

if __name__ == "__main__":

    usage = "Usage: finalize_job.py <job_id> <error_code> [error_message]"
    argv = sys.argv[1:]

    # check number of args
    if len(argv) not in (2, 3):
        err_exit(1, usage)

    # validate ID and error_code
    try:
        job_id = int(argv[0])
        error_code = int(argv[1])
    except ValueError:
        msg = "Error: ID and error code must be integers.\n" + usage
        err_exit(1, msg)

    error_message = argv[2] if len(argv) == 3 else None

    # finalize job
    try:
        result = finalize_job(job_id, error_code, error_message)
        print(json.dumps(result))

    except sqlite3.IntegrityError as e:
        err_exit(1, f"Data integrity error: {e}")

    except sqlite3.Error as e:
        err_exit(2, f"Database error: {e}")
