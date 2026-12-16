#!/usr/bin/env python3

import sys
import sqlite3
import json

from utils import utc_now, connect, err_exit

"""
Add a given job ID and filepath to queue with state pending. Any job added to
queue is printed as JSON to stdout.
"""

def add_to_queue(job_id: int, filepath: str) -> dict[str, int | str]:
    """
    Add given job ID and filepath to queue with state pending if job is
    not already in queue.

    Returns:
        dict: added row; empty dict if no row is added
    """

    # get UTC datetime
    now = utc_now()

    output = {}

    with connect() as connection:
        result = connection.execute(
            """
            INSERT INTO queue (
                job_id,
                filepath,
                state,
                queued_datetime,
                state_last_updated_datetime
            )
            VALUES (?, ?, 'pending', ?, ?)
            ON CONFLICT(job_id) DO NOTHING
            """,
            (job_id, filepath, now, now)
        )

        if result.rowcount == 1:
            output = {"job_id": job_id,
                      "filepath": filepath,
                      "state": "pending",
                      "queued_datetime": now,
                      "state_last_updated_datetime": now}
    
    return output

if __name__ == "__main__":

    usage = "Usage: queue_file.py <job_id> <filepath>"
    argv = sys.argv[1:]

    # check number of args
    if len(argv) != 2:
        err_exit(1, usage)

    # validate ID
    try:
        job_id = int(argv[0])
    except ValueError:
        msg = "Error: ID must be an integer.\n" + usage
        err_exit(1, msg)

    filepath = argv[1]

    # attempt adding file to queue
    try:
        result = add_to_queue(job_id, filepath)
        print(json.dumps(result))

    except sqlite3.IntegrityError as e:
        err_exit(1, f"Data integrity error: {e}")

    except sqlite3.Error as e:
        err_exit(2, f"Database error: {e}")
