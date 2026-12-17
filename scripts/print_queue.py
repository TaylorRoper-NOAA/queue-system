#!/usr/bin/env python3

import json
import sqlite3

from utils import connect, err_exit

"""
Prints current queue as JSON to stdout.
"""

def print_queue() -> dict[dict[str, str | int | None], str]:
    """
    Grabs rows from database ordered by queued_datetime and returns as dict.
    """

    with connect() as connection:
        rows = connection.execute(
            "SELECT * FROM queue ORDER BY queued_datetime ASC;"
        ).fetchall()

        return {row["job_id"]: dict(row) for row in rows}


if __name__ == "__main__":

    try:
        output = print_queue()
        print(json.dumps(output))

    except sqlite3.Error as e:
        err_exit(2, f"Database error: {e}")