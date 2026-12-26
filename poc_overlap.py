
import os
import psycopg
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

DB = (
    "host=localhost port=5432 dbname=evma_poc "
    "user=postgres password=" + os.environ["EVMA_DB_PASSWORD"]
)


def setup():
    with psycopg.connect(DB) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS poc_volunteer (
                id INTEGER PRIMARY KEY
            );

            CREATE TABLE IF NOT EXISTS poc_overlap_shift (
                id INTEGER PRIMARY KEY,
                start_at TIME NOT NULL,
                end_at TIME NOT NULL
            );

            CREATE TABLE IF NOT EXISTS poc_overlap_assignment (
                volunteer_id INTEGER NOT NULL,
                shift_id INTEGER NOT NULL,
                PRIMARY KEY (volunteer_id, shift_id)
            );
        """)

        conn.execute(
            "INSERT INTO poc_volunteer VALUES (1) ON CONFLICT DO NOTHING"
        )

        conn.execute("""
            INSERT INTO poc_overlap_shift VALUES
            (1, '09:00', '11:00'),
            (2, '10:00', '12:00')
            ON CONFLICT (id) DO UPDATE
            SET start_at=EXCLUDED.start_at,
                end_at=EXCLUDED.end_at
        """)


def attempt(shift_id, use_lock, barrier, errors):
    try:
        with psycopg.connect(DB) as conn:
            with conn.transaction():
                barrier.wait(timeout=15)

                if use_lock:
                    conn.execute(
                        "SELECT id FROM poc_volunteer WHERE id=1 FOR UPDATE"
                    )

                candidate = conn.execute(
                    """
                    SELECT start_at, end_at
                    FROM poc_overlap_shift WHERE id=%s
                    """,
                    (shift_id,)
                ).fetchone()

                conflict = conn.execute(
                    """
                    SELECT 1
                    FROM poc_overlap_assignment a
                    JOIN poc_overlap_shift s ON s.id=a.shift_id
                    WHERE a.volunteer_id=1
                      AND s.start_at < %s
                      AND s.end_at > %s
                    LIMIT 1
                    """,
                    (candidate[1], candidate[0])
                ).fetchone()

                if conflict:
                    return False

                conn.execute(
                    """
                    INSERT INTO poc_overlap_assignment
                    VALUES (1, %s)
                    """,
                    (shift_id,)
                )
                return True

    except Exception as e:
        errors.append(str(e))
        return False


def run_trial(use_lock):
    with psycopg.connect(DB) as conn:
        conn.execute("DELETE FROM poc_overlap_assignment")

    barrier = Barrier(2)
    errors = []

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(
            lambda shift: attempt(shift, use_lock, barrier, errors),
            (1, 2)
        ))

    with psycopg.connect(DB) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM poc_overlap_assignment"
        ).fetchone()[0]

    return count, sum(results), len(errors)


def main():
    setup()

    for use_lock in (False, True):
        violations = 0
        errors = 0

        for _ in range(100):
            count, successes, error_count = run_trial(use_lock)

            if count > 1:
                violations += 1

            errors += error_count

        label = "WITH LOCK" if use_lock else "WITHOUT LOCK"
        print(
            f"{label}: 100 runs, "
            f"overlap violations={violations}, errors={errors}"
        )


if __name__ == "__main__":
    main()
