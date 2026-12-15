-- Scenario 3: the app counts enrollments, then inserts if the count is under capacity.
-- Two psql windows, A and B. In both: \set level 'READ COMMITTED' (then REPEATABLE READ, SERIALIZABLE)
-- Each step says which window runs it. Run schema.sql first.

-- 1 A  (Maya, student 1030)
BEGIN ISOLATION LEVEL :level;
-- 2 A
SELECT count(*) AS enrolled FROM enrollments WHERE section_id = 'DB 210-01';
-- 3 B  (Leo, student 1031)
BEGIN ISOLATION LEVEL :level;
-- 4 B
SELECT count(*) AS enrolled FROM enrollments WHERE section_id = 'DB 210-01';
-- 5 A  (29 is under 30, so enroll Maya)
INSERT INTO enrollments VALUES ('DB 210-01', 1030);
-- 6 B  (29 is under 30, so enroll Leo; a different row, so nothing waits)
INSERT INTO enrollments VALUES ('DB 210-01', 1031);
-- 7 A
COMMIT;
-- 8 B
COMMIT;
-- expect: READ COMMITTED and REPEATABLE READ: both commit. SERIALIZABLE: B gets
--   ERROR:  could not serialize access due to read/write dependencies among transactions (SQLSTATE 40001)
-- 9 A  (count the students)
SELECT count(*) AS enrolled FROM enrollments WHERE section_id = 'DB 210-01';
-- expect: READ COMMITTED and REPEATABLE READ 31; SERIALIZABLE 30
-- 10 B retry  (only if B failed: Leo's app runs the whole transaction again)
BEGIN ISOLATION LEVEL :level;
-- 11 B retry
SELECT count(*) AS enrolled FROM enrollments WHERE section_id = 'DB 210-01';
-- expect: 30, so the app tells Leo the section is full
-- 12 B retry
ROLLBACK;
