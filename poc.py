
import os
import threading
from concurrent.futures import ThreadPoolExecutor
import psycopg

DB = "host=localhost port=5432 dbname=evma_poc user=postgres password=" + os.environ["EVMA_DB_PASSWORD"]

def setup():
    with psycopg.connect(DB) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS poc_shift (
                id INTEGER PRIMARY KEY,
                capacity INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS poc_assignment (
                id SERIAL PRIMARY KEY,
                volunteer_id INTEGER NOT NULL,
                shift_id INTEGER NOT NULL
            );
        """)
        conn.commit()

def attempt(volunteer_id, use_lock, barrier):
    try:
        with psycopg.connect(DB) as conn:
            with conn.transaction():
                barrier.wait(timeout=15)

                if use_lock:
                    conn.execute(
                        "SELECT id FROM poc_shift WHERE id=1 FOR UPDATE"
                    )

                count = conn.execute(
                    "SELECT COUNT(*) FROM poc_assignment WHERE shift_id=1"
                ).fetchone()[0]

                if count < 1:
                    conn.execute(
                        "INSERT INTO poc_assignment (volunteer_id, shift_id) VALUES (%s, 1)",
                        (volunteer_id,)
                    )
                    return True

        return False

    except Exception as e:
        print("ERROR:", repr(e))
        return False
def run_trial(use_lock):
    with psycopg.connect(DB) as conn:
        conn.execute("DELETE FROM poc_assignment")
        conn.execute("""
            INSERT INTO poc_shift (id, capacity)
            VALUES (1, 1)
            ON CONFLICT (id) DO UPDATE SET capacity=1
        """)
        conn.commit()

    barrier = threading.Barrier(10)

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(
            lambda i: attempt(i, use_lock, barrier),
            range(10)
        ))

    with psycopg.connect(DB) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM poc_assignment WHERE shift_id=1"
        ).fetchone()[0]

    return count, sum(results)

def main():
    setup()

    for use_lock in (False, True):
        violations = 0
        errors = 0

        for _ in range(100):
            count, successes = run_trial(use_lock)
            if count > 1:
                violations += 1
            if successes != count:
                errors += 1

        label = "WITH LOCK" if use_lock else "WITHOUT LOCK"
        print(f"{label}: 100 runs, violations={violations}, errors={errors}")

if __name__ == "__main__":
    main()

