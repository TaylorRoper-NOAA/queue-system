#!/usr/bin/env python3

import sys
import json
import sqlite3

from utils import utc_now, connect, err_exit

"""
Either resets a job to pending or forcibly removes it. Prints the updated or removed job as a JSON to stdout.
"""

def reset_job(connection: sqlite3.Connection, row: dict[str, str | int | None]) -> dict[str, str | int | None]:
    """
    Resets job to pending while preserving original queued_datetime. Returns updated job as dict.
    """

    job_id = row["job_id"]
    now = utc_now()

    result = connection.execute(
        """
        UPDATE queue
        SET
            state = 'pending',
            state_last_updated_datetime = ?,
            error_code = NULL,
            error_message = NULL
        WHERE job_id = ?;
        """,
        (now, job_id)
    )

    if result.rowcount != 1:
        raise RuntimeError(f"Failed to reset job {job_id} to pending.")

    row["state"] = "pending"
    row["state_last_updated_datetime"] = now
    row["error_code"] = None
    row["error_message"] = None

    return row

def force_remove(connection: sqlite3.Connection, job_id: int) -> dict[str, int]:
    """
    Completely removes job from queue database. Returns removed job as dict. Returns
    removed job id as dict.
    """

    result = connection.execute(
        """
        DELETE FROM queue
        WHERE job_id = ?;
        """,
        (job_id,)
    )

    if result.rowcount != 1:
        raise RuntimeError(f"Failed to remove job {job_id}.")

    return {"job_id": job_id}


def change_job_state(job_id: int, operation: str) -> dict[str, str | int | None]:
    """
    Either resets a job to pending or forcibly removes it. Returns the updated or removed job as a dictionary.
    """

    with connect() as connection:
        connection.execute("BEGIN IMMEDIATE;")

        # get requested job
        row = connection.execute(
            """
            SELECT *
            FROM queue
            WHERE job_id = ?;
            """,
            (job_id,)
        ).fetchone()

        if row is None:
            return {}

        row_to_change = dict(row)

        if operation == "pending":
            result = reset_job(connection, row_to_change)

        elif operation == "REMOVE":
            result = force_remove(connection, row_to_change["job_id"])

        return result

if __name__ == "__main__":

    argv = sys.argv
    usage = f"Usage: {argv[0]} <job_id> <pending | REMOVE>"

    if len(argv) != 3:
        err_exit(1, usage)

    try:
        job_id = int(argv[1])

    except ValueError:
        err_exit(1, usage)

    operation = argv[2]

    if operation not in ("pending", "REMOVE"):
        err_exit(1, usage)

    try:
        output = change_job_state(job_id, operation)
        print(json.dumps(output))

    except sqlite3.IntegrityError as e:
        err_exit(1, f"Data integrity error: {e}")

    except sqlite3.Error as e:
        err_exit(2, f"Database error: {e}")

    except RuntimeError as e:
        err_exit(3, f"Application error: {e}")
