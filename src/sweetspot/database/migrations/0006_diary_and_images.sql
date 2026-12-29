-- Training notebook: how the ride felt. The text is the notes column.
ALTER TABLE activity ADD COLUMN feeling INTEGER CHECK (feeling BETWEEN 1 AND 5);
ALTER TABLE activity ADD COLUMN effort INTEGER CHECK (effort BETWEEN 1 AND 10);

CREATE TABLE activity_image (
    id           INTEGER PRIMARY KEY,
    activity_id  INTEGER NOT NULL,
    file_path    TEXT    NOT NULL UNIQUE,  -- relative to the activity folder
    file_hash    TEXT    NOT NULL
);
CREATE INDEX idx_activity_image ON activity_image (activity_id);
