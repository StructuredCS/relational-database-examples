-- Scenario 4: fix the lost update at READ COMMITTED by putting the check inside the UPDATE.
-- Two psql windows, A and B. In both: \set level 'READ COMMITTED'
-- Each step says which window runs it. Run schema.sql first.

-- 1 A  (Maya, student 1030)
BEGIN ISOLATION LEVEL :level;
-- 2 A  (take a seat only if one is left)
UPDATE sections SET seats_left = seats_left - 1 WHERE section_id = 'DB 210-01' AND seats_left > 0;
-- 3 B  (Leo, student 1031)
BEGIN ISOLATION LEVEL :level;
-- 4 B  (same statement; it waits for A's row lock)
UPDATE sections SET seats_left = seats_left - 1 WHERE section_id = 'DB 210-01' AND seats_left > 0;
-- 5 A  (A got "UPDATE 1", so enroll Maya)
INSERT INTO enrollments VALUES ('DB 210-01', 1030);
-- 6 A
COMMIT;
-- expect: B's UPDATE re-checks the committed row, sees seats_left = 0 and reports UPDATE 0, so the app refuses Leo
-- 7 B
ROLLBACK;
-- 8 A  (count the students)
SELECT count(*) AS enrolled FROM enrollments WHERE section_id = 'DB 210-01';
-- expect: 30
