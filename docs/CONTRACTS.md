# CONTRATOS DO PROJETO (fonte da verdade): v0.3, rascunho

Nomes, tipos, unidades e assinaturas que todos os arquivos respeitam. Para mudar: descreva o motivo, obtenha aprovação, atualize este arquivo, depois o código e os testes.

Itens marcados com **(proposta)** ainda aguardam confirmação.

## 1. Unidades

| Grandeza | Unidade | Sufixo |
|---|---|---|
| Distância, elevação | metros | `_m` |
| Velocidade | km/h | `_kmh` |
| Tempo | segundos | `_s` |
| Potência | watts | `_w` |
| Frequência cardíaca | bpm | `_bpm` |
| Cadência | rpm | `_rpm` |
| Latitude, longitude | graus decimais | `_deg` |

- Nomes no código em inglês.
- Instantes em UTC (`datetime` com fuso), mais `utc_offset_s`. Totais por semana, mês e ano usam a data local.
- Dado ausente é `None`, nunca zero.

## 2. Dependências entre camadas

| Camada | Pode importar |
|---|---|
| `core/`, `platform/`, `i18n/` | nada do projeto |
| `database/`, `importers/` | `core`, `platform` |
| `services/` | `core`, `database`, `importers`, `platform` |
| `ui/` | `core`, `services`, `i18n` |

## 3. Importação

Formatos: `.gpx` e `.fit`. Só ciclismo ao ar livre. Em lote, cada arquivo é independente.

### GPX

- Leitor: `xml.etree.ElementTree` (biblioteca padrão). XML com `DOCTYPE` é rejeitado.
- Obrigatórios: pontos de trilha (`trkpt`) com posição e horário. Rotas sem horário são rejeitadas.
- `trk/type`: aceita `cycling`; outro valor é rejeitado. Ausente, o usuário confirma.
- Modalidade: o usuário escolhe. Em lote, escolhe uma para todos e pode ajustar cada uma.
- Indoor não é identificável com segurança. Sem posições, é rejeitado. Com menos de 5 km/h de média
  sobre o tempo total, o app avisa e o usuário decide.
- `name` vira o título inicial.
- Sensores: `hr`, `cad` e `power`, quando existirem.
- Horários são UTC, sem offset local. `utc_offset_s` vem do fuso do computador na data da atividade.

### FIT

- Leitor: `fitdecode` (a validar com FITs reais).
- Aceita `sport = cycling`. Rejeita `indoor_cycling`, `spin` e `virtual_activity`.
- `road` é `road`, `gravel_cycling` é `gravel`, `mountain` é `xc`.
- `generic` ou ausente: o usuário escolhe. Outros (ciclocross, pista etc.): rejeitados.
- Obrigatórios: instante de início e duração. GPS e sensores são opcionais.

## 4. Duplicidade

- **Confirmada:** SHA-256 idêntico.
- **Possível:** inícios com até 120 s de diferença, e duração e distância com até 2% (valores a calibrar). Sem distância, comparar só início e duração.
- Nada é excluído automaticamente por semelhança.

## 5. Métricas

| Campo | GPX (calculado pelo app) | FIT (do aparelho) |
|---|---|---|
| `distance_m` | soma (haversine) dos intervalos em movimento, por segmento | total do arquivo |
| `elapsed_time_s` | último menos primeiro horário | `total_elapsed_time` |
| `moving_time_s` | soma dos intervalos com 2 km/h ou mais | `total_timer_time` |
| `elevation_gain_m` | subidas acumuladas com limiar de 1 m | `total_ascent` |
| `avg_speed_kmh` | distância sobre tempo em movimento | idem |
| `max_speed_kmh` | maior média no menor trecho de 10 s ou mais, até 30 s **(a calibrar)** | valor do arquivo |

- Dado ausente fica `None`.
- O dashboard mostra o tempo em movimento. A semana vai de **domingo a sábado**, pela data local.
- `processing_version` é gravado em cada atividade (atual: 2). Mudar uma regra acima muda a versão.

### Frequência cardíaca e subida

- `climbing_time_s`: tempo em movimento em trechos de 50 m ou mais com inclinação de 3% ou mais
  **(a calibrar)**. Sem altitude, `None`.
- `hr_seconds`: tempo em movimento em cada batimento. Intervalos com mais de 30 s não contam. Sem FC,
  `None`. Guardar por batimento permite mudar a FC máxima sem recalcular.
- Zonas, em % da FC máxima (padrão, ajustável no perfil): Z1 até 60, Z2 até 70, Z3 até 80, Z4 até 90,
  Z5 acima.
- FC máxima: a informada nas configurações (100 a 230) ou, se `0`, a maior sustentada por 5 s somando
  todos os pedais.
- Potência média de um período: média das atividades que têm o dado, ponderada pelo tempo em movimento.

## 6. Modelos (`core/`)

```python
class Modality(StrEnum):
    ROAD = "road"
    GRAVEL = "gravel"
    XC = "xc"


@dataclass(frozen=True)
class Activity:
    id: int | None
    file_hash: str
    file_path: str  # relative to the activity folder
    source_format: str  # "gpx" or "fit"
    start_time_utc: datetime
    utc_offset_s: int
    modality: Modality
    title: str
    notes: str
    moving_time_s: float | None
    elapsed_time_s: float
    distance_m: float | None
    elevation_gain_m: float | None
    avg_speed_kmh: float | None
    max_speed_kmh: float | None
    avg_heart_rate_bpm: float | None
    avg_power_w: float | None
    avg_cadence_rpm: float | None
    processing_version: int
    climbing_time_s: float | None = None
    hr_seconds: dict[int, float] | None = None
    favorite: bool = False
    bike_id: int | None = None
    feeling: int | None = None  # 1 to 5
    effort: int | None = None  # 1 to 10


@dataclass(frozen=True)
class ActivityImage:
    id: int | None
    activity_id: int
    file_path: str  # relative to the activity folder
    file_hash: str


@dataclass(frozen=True)
class Sample:
    offset_s: float  # since start_time_utc
    distance_m: float | None
    speed_kmh: float | None
    altitude_m: float | None
    latitude_deg: float | None
    longitude_deg: float | None
    heart_rate_bpm: int | None
    power_w: int | None
    cadence_rpm: int | None
```

O usuário pode editar `title`, `notes`, `modality`, `feeling` e `effort`, adicionar e remover fotos
e excluir atividades (com confirmação).

## 7. Armazenamento

- A pasta `AAAA` e o nome do arquivo usam a data local do pedal.
- Médias de sensores: média simples dos pontos que têm o dado.

- O app **copia** o arquivo para a pasta escolhida pelo usuário; o arquivo de origem não é tocado.
- Nome: `AAAA/AAAA-MM-DD_HHMMSS_<8 primeiros do hash>.gpx` (ou `.fit`)..
- SQLite guarda catálogo e resumos. As séries (`Sample`) são lidas do arquivo ao abrir a atividade.
- O backup inclui banco, configurações **e arquivos de atividade**.

Excluir uma atividade move a cópia para a **lixeira do sistema**. Se isso falhar, nada é excluído. A `ui/`
fornece a função `move_to_trash(path) -> bool`, usando `QFile.moveToTrash`.

### Backup

- Um `.zip` com banco, configurações, arquivos de atividade e um SHA-256 de cada item.
- Automático: um por dia de uso, ao abrir o app, mantendo os 7 últimos. Manuais nunca são apagados pelo app.
- Restaurar valida tudo antes, cria um backup de segurança e mantém a pasta de atividades atual.
- Restaurar não apaga arquivos que não estejam no backup.

### Foto do atleta

- `athlete_photo` em `settings.json`: PNG de 256 x 256 em base64, ou texto vazio. Entra nos backups
  junto com as configurações.
- O arquivo escolhido não é alterado. Só os pixels são guardados, sem metadados como a posição GPS.

### Fotos das atividades

- Migração 0006: tabela `activity_image` e colunas `activity.feeling` (1 a 5) e `activity.effort`
  (1 a 10). O texto do caderno é a coluna `notes`.
- Cópia em JPEG (qualidade 85), lado maior até 2048 px, em `images/` na pasta de atividades:
  `images/<8 do hash do pedal>_<16 do hash da foto>.jpg`. Só os pixels são guardados, sem EXIF, GPS
  ou comentários. O arquivo escolhido não é alterado.
- Até 12 por pedal; a mesma foto duas vezes é guardada uma só.
- Entram no backup, na restauração e na troca da pasta. Remover a foto ou excluir o pedal manda a
  cópia para a lixeira. Ao excluir o pedal, uma foto que não puder ir para a lixeira fica na pasta.
- Versões anteriores do app recusam um banco com a migração 0006.

### Configurações danificadas

- O app oferece recuperar `settings.json` do backup mais recente ou começar com o padrão. O arquivo
  danificado é renomeado para `settings-damaged-<data>.json`, nunca apagado.

### Perfil

- Em `settings.json`: `weight_kg` (30 a 250), `height_cm` (100 a 230) e `ftp_w` (50 a 600); `0` é
  "não informado".
- `hr_zone_limits`: 4 percentuais crescentes da FC máxima (padrão 60, 70, 80, 90).
  `power_zone_limits`: 6 percentuais crescentes do FTP (padrão 55, 75, 90, 105, 120, 150).
- `hidden_metrics`: métricas escondidas no Dashboard, para que uma métrica nova apareça por padrão.
- Versões anteriores do app tratam essas chaves como configurações danificadas.

### Equipamentos

- Migração 0004: tabelas `bike` e `maintenance` e a coluna `activity.bike_id` (opcional).
- Peso (4 a 40 kg), largura (18 a 130 mm) e calibragem (5 a 160 psi); `0` é "não informado".
- Só uma bike padrão; ela é marcada nos pedais importados depois.
- Excluir uma bike apaga as tarefas dela; os pedais continuam, sem bike.
- Uma tarefa vence quando passam os km ou os dias. Contam os pedais com data local posterior à
  data em que foi feita.

### Potência

- Se algum ponto tem potência medida, ela vale e nada é estimado.
- Estimativa: rolamento, gravidade, ar e aceleração, com transmissão de 97%. Sem vento. Janela de
  4 s para cada lado na velocidade e de 30 m na inclinação **(valores a calibrar com medidor)**.
- Massa: peso do atleta mais o da bike (sem bike: 9, 10,5 ou 12 kg por modalidade). Sem o peso do
  atleta não há estimativa.
- O tipo do pedal define o piso; guidão define a área frontal; pneu define o rolamento.
- Médias e zonas contam o tempo em movimento, com roda livre como 0 W.
- É calculada ao abrir o pedal e não é gravada. O Dashboard mostra só potência medida.

### Modo avançado

- Semana atual e 5 anteriores, de domingo a sábado.
- Série de 1 s por trecho; uma pausa de mais de 30 s abre um novo trecho.
- Potência normalizada: média de quarta potência das médias móveis de 30 s. IF = NP / FTP.
  TSS = horas x IF² x 100.
- Melhores potências: 5 s, 1, 5, 20 e 60 min, sem pausas no meio.
- Lê os arquivos só quando a tela é aberta; nada é gravado.

### Treinos

- Migração 0005: tabela `workout`, com os blocos em JSON.
- Bloco: repetições (1 a 50), esforço e pausa em segundos (10 s a 6 h; pausa 0 = sem pausa) e alvos
  em % do FTP (30 a 300).
- Modelos prontos ficam no código; salvar um modelo cria uma cópia do atleta.
- Exportação `.zwo` com escrita atômica.

### IA com a chave do usuário

- Primeira integração, em `integrations/gemini.py` (só biblioteca padrão):
  `ask(key, model, instructions, turns) -> str`, via `POST .../v1beta/models/{model}:generateContent`,
  chave no cabeçalho `x-goog-api-key`, sem seguir redirecionamentos.
- `services/assistant.py`: `Selection` (um pedal ou todos, período, campos), `data_text` (texto exato
  enviado: totais, médias e CSV), `save_config`, `load_config`, `remove_config`, `answer`.
- Campos possíveis: somente os de `FIELDS`. Nunca posição, fotos, nomes de arquivo ou nome do atleta.
  Título e notas vêm desmarcados.
- Chave e modelo em `gemini.json` na pasta de dados (só o dono lê, no Linux), fora de
  `settings.json`, dos backups e do log. Sem criptografia.
- Confirmação antes de enviar cada conjunto novo de dados. O histórico fica só na memória e vai
  junto em cada pergunta; "Nova conversa" o apaga.

### Integrações futuras (ainda não implementadas)

Regras para qualquer uma: opcional, desligada por padrão, pede confirmação antes de enviar dados,
o app continua funcionando offline e o arquivo original nunca é alterado. Cada uma precisa de
aprovação própria.

| Integração | Sentido | Contrato |
|---|---|---|
| Ciclocomputador / outros programas | treino sai | `core/workout.py::WorkoutExporter`: `extension` e `encode(workout) -> bytes` |
| FIT (atividade) | entra | mesmo caminho do GPX: bytes -> trilha validada -> `Preview`; duplicata por hash. Exige leitor (dependência a aprovar) |
| FIT (treino) | sai | um `WorkoutExporter` |
| Strava / Garmin | entra | baixa o arquivo original e usa a importação normal; guardar token fora dos backups |
| Strava / Garmin | sai | só com ação do usuário, um item por vez |

### Mapa

- `show_map` (padrão `false`) e `tile_url` (modelo `https://.../{z}/{x}/{y}.pbf`) em `settings.json`.
  As chaves antigas `online_map` e `map_url` são ignoradas: o consentimento não passa de um servidor
  para outro.
- Dados vetoriais do OpenFreeMap (camadas OpenMapTiles), desenhados pelo app.
- Só pede o pedal visível na tela, no máximo 24 quadros por desenho, até o zoom 14.
- `User-Agent` próprio, cache conforme `Cache-Control`/`Expires` (7 dias se não houver), revalidação
  com `ETag` e crédito "OpenFreeMap © OpenMapTiles · Data © OpenStreetMap contributors".
- O cache fica em `tiles/` na pasta de dados, fora dos backups, e pode ser apagado nas configurações.

### Mapa de calor

- Offline. Conta em quantos pedais cada trecho de ~60 m aparece (uma vez por pedal).
- Mostra a região com mais pedais (raio de ~50 km) e informa quantos ficaram de fora.
- Guarda uma cópia reduzida de cada rota em `routes/` na pasta de dados, fora dos backups, apagada
  quando a atividade é excluída.

### Consistência diária

- 14 semanas de domingo a sábado, até hoje, pela data local do início de cada pedal.
- Cor pelo tempo em movimento do dia: até 1 h, até 2 h, até 3 h e 3 h ou mais.

### Favoritos e comparação

- `favorite` (migração 0003) marca um pedal. O banco é copiado antes de migrar. O arquivo original
  não muda.
- A variação percentual compara o período atual com o anterior até o mesmo número de dias. Sem valor
  anterior, não aparece.

### Atualização e recálculo

- Antes de migrar um banco existente, o app copia para `library-before-vN.db`.
- Ao abrir e depois de restaurar, atividades com versão antiga têm só os valores novos calculados a
  partir do arquivo. Arquivo ausente fica para a próxima abertura.

### Pesquisa

Por palavras no título e nas notas (sem diferenciar maiúsculas e acentos; todas precisam aparecer),
modalidade e intervalo de datas locais, com os dois dias incluídos.

### Recuperação

- Nada é apagado. Banco e configurações danificados são renomeados antes de restaurar.
- Órfãos: só arquivos com o padrão de nome do app. São listados e, com confirmação, movidos para `recovered/`.

### Troca da pasta de atividades

Copia e confere todos os arquivos antes de salvar a nova pasta. A antiga fica intacta. Em falha, só as
cópias novas são removidas. Pastas uma dentro da outra são recusadas.

### Inicialização

Logs em `logs/sweetspot.log` (rotativo). Falha no backup automático avisa, mas não impede a abertura.

## 8. Erros

- Falhas esperadas herdam de `SweetspotError(message_key, **params)`; a `ui/` traduz.
- `ImportRejectedError`: arquivo inválido ou fora do escopo.
- `DuplicateActivityError`: hash já cadastrado.
- `BackupError`: backup ou restauração falhou; os dados atuais permanecem.

## 9. Assinaturas

| Arquivo | Assinatura |
|---|---|
| `services/edit_activity.py` | `edit_activity(connection, activity_id, title, notes, modality) -> Activity` |
| `services/delete_activity.py` | `delete_activity(connection, library, activity_id, move_to_trash) -> None` |
| `services/import_batch.py` | `prepare_batch(connection, paths)`, `save_batch(connection, library, choices)` |
| `services/dashboard.py` | `load_dashboard(connection, day) -> Dashboard` |
| `services/settings.py` | `load_settings(data_folder)`, `save_settings(data_folder, settings)` |
| `services/backup.py` | `create_backup`, `automatic_backup`, `restore_backup` |
| `services/search.py` | `search_activities(connection, filters) -> list[Activity]` |
| `services/activity_details.py` | `load_series(connection, library, activity_id) -> list[list[Sample]]` |
| `services/recovery.py` | `open_library`, `restore_damaged_library`, `find_orphans`, `set_aside_orphans` |
| `i18n/translator.py` | `set_language(language)`, `tr(key, **params) -> str` |
| `services/startup.py` | `start(data_folder, now) -> Session` |
| `services/library_folder.py` | `change_library_folder(connection, data_folder, new_folder) -> Settings` |
| `services/dashboard.py` | `count_activities(connection) -> int` |
| `services/dashboard.py` | `estimated_max_heart_rate(connection) -> int \| None` |
| `services/dashboard.py` | `latest_activity(connection) -> Activity \| None` |
| `services/reprocess.py` | `reprocess_library(connection, library) -> int` |
| `core/zones.py` | `zone_seconds(hr_seconds, max_bpm, limits)`, `main_zone`, `zone_floors`, `valid_limits`, `estimate_max_hr` |
| `services/backup.py` | `last_backup(data_folder) -> datetime \| None` |
| `services/first_use.py` | `complete_setup(connection, data_folder, athlete_name, language, library_folder, **profile)` |
| `services/images.py` | `add_image`, `remove_image`, `activity_images` |
| `services/diary.py` | `save_diary(connection, activity_id, notes, feeling, effort)`, `diary_entries` |
| `services/activity_details.py` | `load_activity(connection, activity_id) -> Activity` |
| `importers/gpx.py` | `read_gpx(path: Path) -> GpxTrack` |
| `core/metrics.py` | `compute_metrics(segments: Sequence[Segment]) -> Metrics` |
| `database/connection.py` | `open_database(path: Path) -> Connection` |
| `database/activities.py` | `add_activity(connection, activity) -> Activity`, `list_activities(connection) -> list[Activity]` |
| `importers/gpx.py` | `parse_gpx(data: bytes) -> GpxTrack` |
| `services/import_activity.py` | `prepare_gpx(connection, path) -> Preview`, `save_activity(connection, library, preview, modality) -> Activity` |

`GpxTrack`: `title`, `activity_type`, `start_time_utc`, `segments` (listas de `Sample`).
No leitor, `distance_m` e `speed_kmh` de cada `Sample` ficam `None`; `load_series` os preenche.
A distância recomeça em zero em cada segmento, e a velocidade usa a mesma janela da velocidade máxima.
- `advanced_mode` (padrão `false`) em `settings.json`: liga o visual colorido e a tela de análise.
- `theme` (`default`, `eink`, `gruvbox` ou `catppuccin`) e `dark_mode` (padrão `false`) em
  `settings.json`.
