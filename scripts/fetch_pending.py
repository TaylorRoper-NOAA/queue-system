#!/usr/bin/env python3

import sqlite3
import json

from utils import utc_now, connect, err_exit

"""
Fetches and returns as JSON oldest pending job and switches state to active. No job is
fetched if active job already exists in queue. If no job is fetched, an empty JSON is 
printed to stdout.
"""

def is_active(connection: sqlite3.Connection) -> bool:
    """
    Checks for active job in queue.
    """
    active = connection.execute(
        "SELECT 1 FROM queue WHERE state = 'active' LIMIT 1;"
    ).fetchone()

    return active is not None

def get_oldest_pending(connection: sqlite3.Connection) -> sqlite3.Row | None:
    """
    Fetches oldest pending job in queue.
    """
    return connection.execute(
        """
        SELECT
            job_id,
            filepath,
            state,
            queued_datetime,
            state_last_updated_datetime,
            error_code,
            error_message
        FROM queue
        WHERE state = 'pending'
        ORDER BY queued_datetime ASC, job_id ASC
        LIMIT 1;
        """
    ).fetchone()

def switch_to_active(connection: sqlite3.Connection, dt: str, job_id: int) -> None:
    """
    Updates job to active state.
    """

    result = connection.execute(
        """
        UPDATE queue
        SET
            state = 'active',
            state_last_updated_datetime = ?
        WHERE job_id = ?
            AND state = 'pending';
        """,
        (dt, job_id)
    )

    if result.rowcount != 1:
        raise RuntimeError("Failed to update pending job.")

def fetch_pending() -> dict[str, int | str | None]:

    with connect() as connection:
        connection.execute("BEGIN IMMEDIATE;")
        if is_active(connection):
            return {}

        row = get_oldest_pending(connection)

        if row is None:
            return {}

        # get current utc time
        now = utc_now()
        switch_to_active(connection, now, int(row["job_id"]))

        output = dict(row)
        output["state"] = "active"
        output["state_last_updated_datetime"] = now

        return output

if __name__ == "__main__":

    try:
        result = fetch_pending()
        print(json.dumps(result))

    except sqlite3.IntegrityError as e:
        err_exit(1, f"Data integrity error: {e}")

    except sqlite3.Error as e:
        err_exit(2, f"Database error: {e}")

    except RuntimeError as e:
        err_exit(3, f"Runtime error: {e}")    
