# Banco de dados

SQLite com SQL direto, sem ORM. O esquema abaixo é a migração `0001_initial.sql`.

## Como funcionam as migrações

Arquivos numerados em `src/sweetspot/database/migrations/` (`0001_initial.sql`). O número da última aplicada fica em `PRAGMA user_version`. Uma migração publicada nunca é editada: cria-se outra. Antes de migrar, faz-se backup.

## Tabela `activity`

```sql
CREATE TABLE activity (
    id                  INTEGER PRIMARY KEY,
    file_hash           TEXT    NOT NULL UNIQUE,
    file_path           TEXT    NOT NULL UNIQUE,
    source_format       TEXT    NOT NULL CHECK (source_format IN ('gpx', 'fit')),
    start_time_utc      TEXT    NOT NULL,
    utc_offset_s        INTEGER NOT NULL,
    modality            TEXT    NOT NULL CHECK (modality IN ('road', 'gravel', 'xc')),
    title               TEXT    NOT NULL,
    notes               TEXT    NOT NULL DEFAULT '',
    moving_time_s       REAL,
    elapsed_time_s      REAL    NOT NULL,
    distance_m          REAL,
    elevation_gain_m    REAL,
    avg_speed_kmh       REAL,
    max_speed_kmh       REAL,
    avg_heart_rate_bpm  REAL,
    avg_power_w         REAL,
    avg_cadence_rpm     REAL,
    processing_version  INTEGER NOT NULL
);

CREATE INDEX idx_activity_start ON activity (start_time_utc);
```

## Migração `0002_climbing_and_heart_rate.sql`

```sql
ALTER TABLE activity ADD COLUMN climbing_time_s REAL;
ALTER TABLE activity ADD COLUMN hr_seconds TEXT;  -- JSON: {"150": 42.0}
-- 0003
ALTER TABLE activity ADD COLUMN favorite INTEGER NOT NULL DEFAULT 0;
```

Antes de aplicar, o app guarda o banco antigo em `library-before-v2.db`.

## Para quem está aprendendo

- `PRIMARY KEY`: identifica cada linha.
- `UNIQUE`: impede valores repetidos (aqui, o mesmo arquivo duas vezes).
- `CHECK`: recusa valores fora da lista.
- `NULL`: dado ausente. É diferente de zero.
- Índice: acelera buscas, neste caso por data.

As séries ponto a ponto não vão para o banco; são lidas do arquivo original.
