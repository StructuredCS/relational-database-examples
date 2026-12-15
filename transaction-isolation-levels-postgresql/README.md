# Transaction Isolation Levels in PostgreSQL

[![Watch: Transaction Isolation Levels in PostgreSQL](https://img.youtube.com/vi/VIDEO_ID/maxresdefault.jpg)](https://youtu.be/VIDEO_ID)

▶ **[Watch the video on YouTube](https://youtu.be/VIDEO_ID)**

Three isolation levels, four bugs: which level stops which? Section DB 210-01 has 30 seats and 29 students; Maya
(1030) and Leo (1031) both want the last seat. Every scenario runs in two psql windows on PostgreSQL 19, at
READ COMMITTED, REPEATABLE READ and SERIALIZABLE.

## What PostgreSQL 19 does (from `isolation_matrix.py`)

| Does it happen? | READ COMMITTED | REPEATABLE READ | SERIALIZABLE |
|---|---|---|---|
| Dirty read (tried at READ UNCOMMITTED) | no | no | no |
| The report doesn't add up (seats left + enrolled) | yes: 1 + 30 | no: 1 + 29 | no: 1 + 29 |
| Lost update (read `seats_left`, write it back) | yes: 31 enrolled | no: B gets 40001 | no: B gets 40001 |
| Overbooked (count, then insert) | yes: 31 enrolled | yes: 31 enrolled | no: B gets 40001 |

40001 is a serialization failure: the application must roll back and run the whole transaction again.

## The rule of thumb

- The check fits inside the write → stay at READ COMMITTED and put it in the `UPDATE` (`… AND seats_left > 0`), or lock the parent row first (`SELECT … FOR UPDATE`).
- Several reads must agree with each other (a report) → REPEATABLE READ.
- The rule spans rows (count, then insert) → SERIALIZABLE, and retry on 40001. Every transaction that touches those rows must run SERIALIZABLE.

## The code, step by step

Each scenario file is a list of numbered steps for two windows: `-- 4 B` means step 4 runs in window B.
Run `schema.sql` before each scenario. Each step links to its place in the video.

| Step | In the video | File | Levels |
|---|---|---|---|
| 1. The tables: one section, 30 seats, 29 taken | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `schema.sql` | |
| 2. Dirty read: B reads while A's change is uncommitted | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `0-dirty-read.sql` | READ UNCOMMITTED |
| 3. The registrar's report reads twice while Maya enrolls | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `1-report.sql` | all three |
| 4. Enroll, version 1: read `seats_left`, write it back (lost update) | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `2-lost-update.sql` | all three |
| 5. Enroll, version 2: count, then insert (overbooking) | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `3-overbooking.sql` | all three |
| 6. Fix at READ COMMITTED: the check inside the UPDATE | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `4-fix-in-one-update.sql` | READ COMMITTED |
| 7. Fix at READ COMMITTED: lock the section row, then count | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `5-fix-with-lock.sql` | READ COMMITTED |
| 8. What a level doesn't do: only Maya runs SERIALIZABLE, and the section still overbooks | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `6-mixed-levels.sql` | mixed |

## Run it

Start PostgreSQL 19 and open two psql windows (A and B):

```bash
docker run -d --name pg19 -e POSTGRES_PASSWORD=postgres postgres:19
docker cp . pg19:/isolation
docker exec -it -w /isolation pg19 psql -U postgres -f schema.sql
docker exec -it -w /isolation pg19 psql -U postgres     # window A
docker exec -it -w /isolation pg19 psql -U postgres     # window B, in a second terminal
```

In both windows, pick a level, for example `\set level 'REPEATABLE READ'`, then paste each step into the window it
names, in order. When a step waits for a lock, go on to the next step in the other window. Run `schema.sql`
again before the next scenario.

To replay every scenario at every level and print the table above (Python 3 and psycopg 3):

```bash
pip install "psycopg[binary]"
PGHOST=localhost PGUSER=postgres PGPASSWORD=postgres python3 isolation_matrix.py
```

For that, start the container with `-p 5432:5432` so the script can reach it. Online playgrounds such as dbfiddle
run one session at a time, so they can't show these races.

## Notes

- **PostgreSQL differs from the SQL standard's table** in two places: there are no dirty reads at any level
  (READ UNCOMMITTED behaves like READ COMMITTED), and REPEATABLE READ allows no phantom reads
  (PostgreSQL 19 docs, §13.2, Table 13.1). The lost update isn't in the standard's table at all; PostgreSQL's
  REPEATABLE READ turns it into an error.
- A REPEATABLE READ snapshot starts at the transaction's first query, not at `BEGIN` (§13.2.2).

## Next

**ER Diagram for Library Management System, From Requirements** (coming next).
