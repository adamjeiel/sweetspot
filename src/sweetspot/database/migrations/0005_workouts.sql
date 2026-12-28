CREATE TABLE workout (
    id      INTEGER PRIMARY KEY,
    name    TEXT NOT NULL,
    notes   TEXT NOT NULL DEFAULT '',
    blocks  TEXT NOT NULL  -- JSON: [[repeat, work_s, work_pct, rest_s, rest_pct], ...]
);
