-- Scenario 5: fix the overbooking at READ COMMITTED by locking the section row before counting.
-- Two psql windows, A and B. In both: \set level 'READ COMMITTED'
-- Each step says which window runs it. Run schema.sql first.

-- 1 A  (Maya, student 1030)
BEGIN ISOLATION LEVEL :level;
-- 2 A  (lock the section; every enrollment for it now takes turns)
SELECT capacity FROM sections WHERE section_id = 'DB 210-01' FOR UPDATE;
-- 3 A
SELECT count(*) AS enrolled FROM enrollments WHERE section_id = 'DB 210-01';
-- 4 B  (Leo, student 1031; waits for A's lock)
BEGIN ISOLATION LEVEL :level;
-- 5 B
SELECT capacity FROM sections WHERE section_id = 'DB 210-01' FOR UPDATE;
-- 6 A  (29 is under 30, so enroll Maya)
INSERT INTO enrollments VALUES ('DB 210-01', 1030);
-- 7 A
COMMIT;
-- 8 B  (B got the lock after A committed; its count is a new statement, so it sees Maya)
SELECT count(*) AS enrolled FROM enrollments WHERE section_id = 'DB 210-01';
-- expect: 30, so the app refuses Leo
-- 9 B
ROLLBACK;
