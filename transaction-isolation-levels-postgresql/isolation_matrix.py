"""Replay each scenario at every isolation level, two sessions in lockstep, and print what happened.

Usage:  python3 isolation_matrix.py            (connects with libpq defaults: PGHOST, PGPORT, PGUSER, PGDATABASE)
Needs:  pip install "psycopg[binary]"

Each scenario file lists numbered steps ("-- 4 B" = step 4, session B). The script runs schema.sql,
then the steps in order on two connections. A statement that has to wait for a lock is left waiting
while the other session carries on, exactly as in two psql windows. Steps marked "retry" run only
if session B's transaction failed with a serialization error (SQLSTATE 40001).
"""
import re
import sys
import threading
from pathlib import Path

import psycopg

HERE = Path(__file__).parent
LEVELS = ["READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"]
STEP = re.compile(r"^-- (\d+) ([AB])( retry)?\b")


def parse(path):
    """Return [(number, session, is_retry, sql)] from a scenario file."""
    steps, current = [], None
    for line in path.read_text().splitlines():
        m = STEP.match(line)
        if m:
            current = [int(m[1]), m[2], bool(m[3]), ""]
            steps.append(current)
        elif current and line.strip() and not line.startswith("--"):
            current[3] += line + "\n"
    return [tuple(s) for s in steps]


class Session:
    """One connection; runs a statement in a thread so a lock wait doesn't stop the other session."""

    def __init__(self, name):
        self.name = name
        self.conn = psycopg.connect(autocommit=True)  # BEGIN/COMMIT come from the scenario
        self.thread = None
        self.failed = False  # set when this transaction hit SQLSTATE 40001
        self.log = []

    def start(self, number, sql):
        self.finish()
        self.thread = threading.Thread(target=self._run, args=(number, sql))
        self.thread.start()
        self.thread.join(0.5)  # give it half a second; if it's still running, it's waiting for a lock
        if self.thread.is_alive():
            self.log.append((number, "waits for a lock"))

    def _run(self, number, sql):
        try:
            cur = self.conn.execute(sql)
            result = cur.fetchone()[0] if cur.description else cur.statusmessage
            self.log.append((number, result))
        except psycopg.Error as e:
            if e.sqlstate == "40001":
                self.failed = True
            self.log.append((number, f"ERROR {e.sqlstate}: {e.diag.message_primary}"))

    def finish(self):
        if self.thread:
            self.thread.join()
            self.thread = None


def run(path, level):
    with psycopg.connect(autocommit=True) as setup:
        setup.execute((HERE / "schema.sql").read_text())
    a, b = Session("A"), Session("B")
    sessions = {"A": a, "B": b}
    for number, name, is_retry, sql in parse(path):
        if is_retry and not b.failed:
            continue
        if is_retry:
            b.finish()
        sessions[name].start(number, sql.replace(":level", level))
    a.finish()
    b.finish()
    for s in (a, b):
        s.conn.close()
    return a.log, b.log


def enrolled():
    with psycopg.connect() as c:
        return c.execute("SELECT count(*) FROM enrollments WHERE section_id = 'DB 210-01'").fetchone()[0]


def main():
    verbose = "-v" in sys.argv
    rows = []

    a, b = run(HERE / "0-dirty-read.sql", "READ UNCOMMITTED")
    seen = dict(b)[4]
    rows.append(("Dirty read (tried at READ UNCOMMITTED)", *(["no"] * 3)))
    if verbose:
        print("0-dirty-read  READ UNCOMMITTED  A", a, " B", b)
    assert seen == 1, seen

    report, lost, overbook = [], [], []
    for level in LEVELS:
        a, b = run(HERE / "1-report.sql", level)
        seats, count = dict(a)[2], dict(a)[7]
        report.append(f"yes: {seats} + {count}" if seats + count != 30 else f"no: {seats} + {count}")
        if verbose:
            print("1-report", level, " A", a, " B", b)

        a, b = run(HERE / "2-lost-update.sql", level)
        n = enrolled()
        lost.append(f"yes: {n} enrolled" if n > 30 else "no: B gets 40001")
        if verbose:
            print("2-lost-update", level, " A", a, " B", b, " enrolled", n)

        a, b = run(HERE / "3-overbooking.sql", level)
        n = enrolled()
        overbook.append(f"yes: {n} enrolled" if n > 30 else "no: B gets 40001")
        if verbose:
            print("3-overbooking", level, " A", a, " B", b, " enrolled", n)

    rows.append(("Report doesn't add up (seats left + enrolled)", *report))
    rows.append(("Lost update (read seats_left, write it back)", *lost))
    rows.append(("Overbooked (count, then insert)", *overbook))

    a, b = run(HERE / "4-fix-in-one-update.sql", "READ COMMITTED")
    fix_update = f"B: {dict(b)[4]}, {enrolled()} enrolled"
    a, b = run(HERE / "5-fix-with-lock.sql", "READ COMMITTED")
    fix_lock = f"B counts {dict(b)[8]}, {enrolled()} enrolled"
    a, b = run(HERE / "6-mixed-levels.sql", "")  # each BEGIN in this file names its own level
    mixed = enrolled()
    if verbose:
        print("4/5 fixes at READ COMMITTED:", fix_update, "|", fix_lock, "| 6 mixed:", mixed)

    widths = [46, 20, 20, 20]
    header = ("Does it happen?", *LEVELS)
    print("  ".join(h.ljust(w) for h, w in zip(header, widths)).rstrip())
    print("  ".join("-" * w for w in widths))
    for row in rows:
        print("  ".join(str(c).ljust(w) for c, w in zip(row, widths)).rstrip())
    print()
    print("Fixes at READ COMMITTED")
    print(f"  Check inside the UPDATE (seats_left > 0):  {fix_update}")
    print(f"  Lock the section row, then count:          {fix_lock}")
    print()
    print(f"Overbooking with only Maya at SERIALIZABLE, Leo at READ COMMITTED: {mixed} enrolled")


if __name__ == "__main__":
    main()
