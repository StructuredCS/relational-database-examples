-- Scenario 1: the registrar's report reads twice while a student enrolls.
-- Two psql windows, A and B. In both: \set level 'READ COMMITTED' (then REPEATABLE READ, SERIALIZABLE)
-- Each step says which window runs it. Run schema.sql first.

-- 1 A  (the report starts)
BEGIN ISOLATION LEVEL :level;
-- 2 A  (how many seats are left?)
SELECT seats_left FROM sections WHERE section_id = 'DB 210-01';
-- 3 B  (Maya, student 1030, enrolls and commits)
BEGIN ISOLATION LEVEL :level;
-- 4 B
UPDATE sections SET seats_left = seats_left - 1 WHERE section_id = 'DB 210-01';
-- 5 B
INSERT INTO enrollments VALUES ('DB 210-01', 1030);
-- 6 B
COMMIT;
-- 7 A  (how many students are enrolled?)
SELECT count(*) AS enrolled FROM enrollments WHERE section_id = 'DB 210-01';
-- expect: READ COMMITTED 30 (1 seat left + 30 enrolled = 31 in a 30-seat section); REPEATABLE READ and SERIALIZABLE 29
-- 8 A
COMMIT;
