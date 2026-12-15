-- Scenario 0: can one transaction read another's uncommitted change?
-- Two psql windows, A and B. In both: \set level 'READ UNCOMMITTED'
-- Each step says which window runs it. Run schema.sql first.

-- 1 A  (an admin starts closing the section, but hasn't committed)
BEGIN ISOLATION LEVEL :level;
-- 2 A
UPDATE sections SET seats_left = 0 WHERE section_id = 'DB 210-01';
-- 3 B  (a student checks for an open seat, at the lowest level there is)
BEGIN ISOLATION LEVEL :level;
-- 4 B
SELECT seats_left FROM sections WHERE section_id = 'DB 210-01';
-- expect: 1 (PostgreSQL never shows uncommitted data; READ UNCOMMITTED acts as READ COMMITTED)
-- 5 A
ROLLBACK;
-- 6 B
COMMIT;
