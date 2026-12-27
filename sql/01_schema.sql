PRAGMA foreign_keys = ON;

CREATE TABLE zones (
    zone_id      INTEGER PRIMARY KEY,
    building     TEXT    NOT NULL,
    floor        INTEGER NOT NULL,
    zone_type    TEXT    NOT NULL CHECK (zone_type IN ('silent','quiet','group','computer')),
    capacity     INTEGER NOT NULL CHECK (capacity > 0),
    has_outlets  INTEGER NOT NULL CHECK (has_outlets IN (0,1)),
    near_window  INTEGER NOT NULL CHECK (near_window IN (0,1))
);

CREATE TABLE students (
    student_id  INTEGER PRIMARY KEY,
    faculty     TEXT    NOT NULL,
    year        INTEGER NOT NULL CHECK (year BETWEEN 1 AND 5)
);

CREATE TABLE calendar (
    date           TEXT    PRIMARY KEY,
    week_of_term   INTEGER NOT NULL,
    is_exam_period INTEGER NOT NULL CHECK (is_exam_period IN (0,1)),
    day_of_week    TEXT    NOT NULL
);

CREATE TABLE sessions (
    session_id  INTEGER PRIMARY KEY,
    student_id  INTEGER NOT NULL REFERENCES students(student_id),
    zone_id     INTEGER NOT NULL REFERENCES zones(zone_id),
    check_in    TEXT    NOT NULL,
    check_out   TEXT    NOT NULL,
    CHECK (check_out > check_in)
);

CREATE TABLE turnaways (
    turnaway_id INTEGER PRIMARY KEY,
    zone_id     INTEGER NOT NULL REFERENCES zones(zone_id),
    ts          TEXT    NOT NULL
);

CREATE TABLE feedback (
    feedback_id INTEGER PRIMARY KEY,
    session_id  INTEGER NOT NULL UNIQUE REFERENCES sessions(session_id),
    rating      INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    issue_tag   TEXT    NOT NULL CHECK (issue_tag IN ('noise','no_outlet','wifi','crowded','temperature','none'))
);