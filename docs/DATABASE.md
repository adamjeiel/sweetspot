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

Antes de migrar, o app guarda o banco antigo em `library-before-vN.db`.

## Migração `0004_equipment.sql`

- `bike`: especificações de cada bike; `is_default` marca a padrão.
- `maintenance`: tarefas de uma bike (`bike_id`), com `every_km`, `every_days` e `last_done`.
- `activity.bike_id`: bike do pedal, ou `NULL`. A limpeza ao excluir é feita pelo app, em uma
  transação.

## Migração `0005_workouts.sql`

- `workout`: treinos do atleta, com os blocos em JSON.

## Migração `0006_diary_and_images.sql`

- `activity.feeling` (1 a 5) e `activity.effort` (1 a 10), `NULL` se não informado.
- `activity_image`: fotos de um pedal, com o caminho relativo e o SHA-256 da cópia.

## Para quem está aprendendo

- `PRIMARY KEY`: identifica cada linha.
- `UNIQUE`: impede valores repetidos (aqui, o mesmo arquivo duas vezes).
- `CHECK`: recusa valores fora da lista.
- `NULL`: dado ausente. É diferente de zero.
- Índice: acelera buscas, neste caso por data.

As séries ponto a ponto não vão para o banco; são lidas do arquivo original.
