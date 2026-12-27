# Architecture

Modular layered application. Import rules are defined in [docs/CONTRACTS.md](docs/CONTRACTS.md) and verified by `tests/unit/test_architecture.py`.

    ui  ->  services  ->  database, importers  ->  core, platform

`ui/` also uses `core/` (models) and `i18n/`.

## Import flow

1. `ui/` passes the selected paths to `services/`.
2. `importers/` validates and normalizes each GPX or FIT file into the same models.
3. `services/` checks for duplicates in `database/`.
4. `platform/` copies the file into the managed folder using atomic writes.
5. `database/` records the activity inside a transaction.
6. If recording fails, the copy is removed. On startup, the app reconciles unregistered files.

Files and SQLite do not share a transaction, which is why steps 4 through 6 exist.

## Where data lives

| Data | Location |
|---|---|
| Activity files | User-selected folder |
| Database, settings, cache, backups | Internal app data folder |
| Optional map tiles (`tiles/`, not backed up) | Internal app data folder |
| Route copies for the heat map (`routes/`, not backed up) | Internal app data folder |