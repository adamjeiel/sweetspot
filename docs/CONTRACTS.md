# CONTRATOS DO PROJETO (fonte da verdade): v0.1, rascunho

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

- Leitor: `fitdecode` (a validar com FITs reais).
- Aceita apenas `sport = cycling`, ao ar livre.
- Rejeita outros esportes e `sub_sport` indoor (`indoor_cycling`, `spin`, `virtual_activity`).

| `sub_sport` | Modalidade |
|---|---|
| `road` | `road` |
| `gravel_cycling` | `gravel` |
| `mountain` | `xc` |
| `generic` ou ausente | o usuário escolhe **(proposta)** |
| qualquer outro | rejeitado **(proposta)** |

- Obrigatórios: instante de início e duração. GPS e sensores são opcionais.
- Lote: cada arquivo é independente.

## 4. Duplicidade

- **Confirmada:** SHA-256 idêntico.
- **Possível:** inícios com até 120 s de diferença, e duração e distância com até 2% (valores a calibrar). Sem distância, comparar só início e duração.
- Nada é excluído automaticamente por semelhança.

## 5. Métricas

- `moving_time_s`: `total_timer_time` do FIT **(proposta)**. É o tempo exibido no dashboard.
- `elapsed_time_s`: `total_elapsed_time`.
- `elevation_gain_m`: `total_ascent` do aparelho; ausente fica `None` **(proposta)**.
- `processing_version` é gravado em cada atividade.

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
    file_path: str  # relative to the FIT folder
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

- O app **copia** o FIT para a pasta escolhida pelo usuário; o arquivo de origem não é tocado.
- Nome: `AAAA/AAAA-MM-DD_HHMMSS_<8 primeiros do hash>.fit`.
- SQLite guarda catálogo e resumos. As séries (`Sample`) são lidas do FIT ao abrir a atividade.
- O backup inclui banco, configurações **e FITs**.

## 8. Erros

- Falhas esperadas herdam de `SweetspotError(message_key, **params)`; a `ui/` traduz.
- `ImportRejectedError`: arquivo inválido ou fora do escopo.
- `DuplicateActivityError`: hash já cadastrado.
- `BackupError`: backup ou restauração falhou; os dados atuais permanecem.

## 9. Assinaturas

Serão definidas módulo a módulo, depois de validar o leitor com os FITs reais.
