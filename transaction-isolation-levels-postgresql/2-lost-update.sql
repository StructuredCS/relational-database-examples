-- Scenario 2: two students take the last seat; the app reads seats_left, then writes the new value.
-- Two psql windows, A and B. In both: \set level 'READ COMMITTED' (then REPEATABLE READ, SERIALIZABLE)
-- Each step says which window runs it. Run schema.sql first.

-- 1 A  (Maya, student 1030)
BEGIN ISOLATION LEVEL :level;
-- 2 A
SELECT seats_left FROM sections WHERE section_id = 'DB 210-01';
-- 3 B  (Leo, student 1031)
BEGIN ISOLATION LEVEL :level;
-- 4 B
SELECT seats_left FROM sections WHERE section_id = 'DB 210-01';
-- 5 A  (the app saw 1 seat, so it writes 1 - 1 = 0 and enrolls Maya)
UPDATE sections SET seats_left = 0 WHERE section_id = 'DB 210-01';
-- 6 A
INSERT INTO enrollments VALUES ('DB 210-01', 1030);
-- 7 B  (the app also saw 1 seat; this UPDATE waits for A's row lock)
UPDATE sections SET seats_left = 0 WHERE section_id = 'DB 210-01';
-- 8 A
COMMIT;
-- expect: READ COMMITTED: B's UPDATE now goes through. REPEATABLE READ, SERIALIZABLE: B gets
--   ERROR:  could not serialize access due to concurrent update (SQLSTATE 40001)
-- 9 B
INSERT INTO enrollments VALUES ('DB 210-01', 1031);
-- 10 B
COMMIT;
-- 11 A  (count the students)
SELECT count(*) AS enrolled FROM enrollments WHERE section_id = 'DB 210-01';
-- expect: READ COMMITTED 31; REPEATABLE READ and SERIALIZABLE 30 (Leo's transaction was rolled back; his retry sees 0 seats)
-- 12 B retry  (only if B failed: Leo's app runs the whole transaction again)
BEGIN ISOLATION LEVEL :level;
-- 13 B retry
SELECT seats_left FROM sections WHERE section_id = 'DB 210-01';
-- expect: 0, so the app tells Leo the section is full
-- 14 B retry
ROLLBACK;
