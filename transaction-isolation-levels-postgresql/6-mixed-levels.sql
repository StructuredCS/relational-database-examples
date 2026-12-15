-- Scenario 6: the overbooking again, but only Maya's transaction runs SERIALIZABLE; Leo's code path uses the default.
-- Two psql windows, A and B. No \set needed: each BEGIN names its level.
-- Each step says which window runs it. Run schema.sql first.

-- 1 A  (Maya, student 1030)
BEGIN ISOLATION LEVEL SERIALIZABLE;
-- 2 A
SELECT count(*) AS enrolled FROM enrollments WHERE section_id = 'DB 210-01';
-- 3 B  (Leo, student 1031)
BEGIN ISOLATION LEVEL READ COMMITTED;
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
-- expect: both commit. SERIALIZABLE only checks transactions that are themselves SERIALIZABLE.
-- 9 A  (count the students)
SELECT count(*) AS enrolled FROM enrollments WHERE section_id = 'DB 210-01';
-- expect: 31
