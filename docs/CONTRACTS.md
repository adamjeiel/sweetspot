# CONTRATOS DO PROJETO (fonte da verdade): v0.2, rascunho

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
- `trk/type`: aceita `cycling`; outro valor é rejeitado. Ausente, o usuário confirma **(proposta)**.
- Modalidade: o usuário escolhe. Em lote, escolhe uma para todos e pode ajustar cada uma.
- Indoor não é identificável com segurança. Sem posições, é rejeitado. Com menos de 5 km/h de média
  sobre o tempo total, o app avisa e o usuário decide **(proposta)**.
- `name` vira o título inicial.
- Sensores: `hr`, `cad` e `power`, quando existirem.
- Horários são UTC, sem offset local. `utc_offset_s` vem do fuso do computador na data da atividade **(proposta)**.

### FIT

- Leitor: `fitdecode` (a validar com FITs reais).
- Aceita `sport = cycling`. Rejeita `indoor_cycling`, `spin` e `virtual_activity`.
- `road` é `road`, `gravel_cycling` é `gravel`, `mountain` é `xc`.
- `generic` ou ausente: o usuário escolhe **(proposta)**. Outros: rejeitados **(proposta)**.
- Obrigatórios: instante de início e duração. GPS e sensores são opcionais.

## 4. Duplicidade

- **Confirmada:** SHA-256 idêntico.
- **Possível:** inícios com até 120 s de diferença, e duração e distância com até 2% (valores a calibrar). Sem distância, comparar só início e duração.
- Nada é excluído automaticamente por semelhança.

## 5. Métricas

| Campo | GPX (calculado pelo app) | FIT (do aparelho) |
|---|---|---|
| `distance_m` | soma entre pontos consecutivos (haversine), por segmento | total do arquivo |
| `elapsed_time_s` | último menos primeiro horário | `total_elapsed_time` |
| `moving_time_s` | soma dos intervalos com 2 km/h ou mais **(proposta)** | `total_timer_time` |
| `elevation_gain_m` | subidas acumuladas com limiar de 3 m **(proposta)** | `total_ascent` |
| `avg_speed_kmh` | distância sobre tempo em movimento | idem |
| `max_speed_kmh` | maior média em janela de 5 s ou mais **(proposta)** | valor do arquivo |

- Dado ausente fica `None`.
- O dashboard mostra o tempo em movimento.
- `processing_version` é gravado em cada atividade. Mudar uma regra acima muda a versão.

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

O usuário pode editar `title`, `notes` e `modality`, e excluir atividades (com confirmação).

## 7. Armazenamento

- O app **copia** o arquivo para a pasta escolhida pelo usuário; o arquivo de origem não é tocado.
- Nome: `AAAA/AAAA-MM-DD_HHMMSS_<8 primeiros do hash>.gpx` (ou `.fit`)..
- SQLite guarda catálogo e resumos. As séries (`Sample`) são lidas do arquivo ao abrir a atividade.
- O backup inclui banco, configurações **e arquivos de atividade**.

## 8. Erros

- Falhas esperadas herdam de `SweetspotError(message_key, **params)`; a `ui/` traduz.
- `ImportRejectedError`: arquivo inválido ou fora do escopo.
- `DuplicateActivityError`: hash já cadastrado.
- `BackupError`: backup ou restauração falhou; os dados atuais permanecem.

## 9. Assinaturas

Serão definidas módulo a módulo, depois de validar os leitores com arquivos reais.
