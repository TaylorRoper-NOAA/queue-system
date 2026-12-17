#!/usr/bin/env python3

import sys
import json
import sqlite3
from collections.abc import Iterable

from utils import connect, err_exit


def parse_job_ids(job_ids: int | str | Iterable[int | str]) -> list[int]:
    """
    Converts valid job IDs to integers. Invalid entries are ignored, and duplicate jobs are removed.
    """

    if isinstance(job_ids, (int, str)):
        job_ids = [job_ids]

    validated_ids = []

    for job_id in job_ids:
        try:
            validated_ids.append(int(job_id))

        except ValueError:
            continue

    # Remove duplicates while preserving order.
    return list(set(validated_ids))


def cleanup_queue(job_ids: int | str | Iterable[int | str]) -> list[int]:
    """
    Removes jobs from the queue only if their state is complete. Returns all job_ids
    that were removed.
    """

    validated_ids = parse_job_ids(job_ids)
    deleted_ids = []

    if not validated_ids:
        return deleted_ids

    with connect() as connection:
        connection.execute("BEGIN IMMEDIATE;")

        for job_id in validated_ids:
            result = connection.execute(
                """
                DELETE FROM queue
                WHERE job_id = ?
                    AND state = 'complete';
                """,
                (job_id,)
            )

            if result.rowcount == 1:
                deleted_ids.append(job_id)

    return deleted_ids


if __name__ == "__main__":

    argv = sys.argv
    usage = f"Usage: {argv[0]} <job_id | [job_id1,job_id2,...]>"

    if len(argv) != 2:
        err_exit(1, usage)

    job_ids = argv[1].split(",")

    try:
        output = cleanup_queue(job_ids)
        print(json.dumps(output))

    except sqlite3.IntegrityError as e:
        err_exit(2, f"Data integrity error: {e}")

    except sqlite3.Error as e:
        err_exit(3, f"Database error: {e}")