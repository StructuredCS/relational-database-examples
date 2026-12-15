-- Course registration: one section with 30 seats, 29 of them taken.
-- Run before each scenario: psql -f schema.sql
DROP TABLE IF EXISTS enrollments, sections;

CREATE TABLE sections (
  section_id text PRIMARY KEY,
  title      text NOT NULL,
  capacity   int  NOT NULL,
  seats_left int  NOT NULL CHECK (seats_left >= 0)
);

CREATE TABLE enrollments (
  section_id text REFERENCES sections,
  student_id int,
  PRIMARY KEY (section_id, student_id)
);

INSERT INTO sections VALUES ('DB 210-01', 'Database Systems', 30, 1);
INSERT INTO enrollments
SELECT 'DB 210-01', g FROM generate_series(1001, 1029) g;  -- 29 students
