CREATE TABLE bike (
    id                 INTEGER PRIMARY KEY,
    name               TEXT    NOT NULL,
    kind               TEXT    NOT NULL CHECK (kind IN ('road', 'gravel', 'xc')),
    model              TEXT    NOT NULL DEFAULT '',
    frame              TEXT    NOT NULL DEFAULT '',
    handlebar          TEXT    NOT NULL CHECK (handlebar IN ('drop', 'flat', 'aero')),
    size               TEXT    NOT NULL DEFAULT '',
    weight_kg          REAL    NOT NULL DEFAULT 0,
    tyre_model         TEXT    NOT NULL DEFAULT '',
    tyre_type          TEXT    NOT NULL CHECK (tyre_type IN ('clincher', 'tubeless', 'tubular')),
    tread              TEXT    NOT NULL CHECK (tread IN ('slick', 'semi', 'knobby')),
    tyre_width_mm      INTEGER NOT NULL DEFAULT 0,
    tyre_pressure_psi  INTEGER NOT NULL DEFAULT 0,
    notes              TEXT    NOT NULL DEFAULT '',
    is_default         INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE maintenance (
    id          INTEGER PRIMARY KEY,
    bike_id     INTEGER NOT NULL,
    title       TEXT    NOT NULL,
    every_km    INTEGER NOT NULL DEFAULT 0,
    every_days  INTEGER NOT NULL DEFAULT 0,
    last_done   TEXT    NOT NULL
);

ALTER TABLE activity ADD COLUMN bike_id INTEGER;
