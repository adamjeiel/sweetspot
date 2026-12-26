# Testes

| Pasta | O que testa |
|---|---|
| `tests/unit/` | Lógica, sem widgets |
| `tests/ui/` | Tudo que cria `QApplication` ou widget |
| `tests/integration/` | Várias camadas com arquivos reais |

Comandos: `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`, `uv run mypy src`.

## Prioridades

- Importação: válidos, corrompidos, sem horário ou sensores, XML com `DOCTYPE`, lote com falha isolada, indoor e outros esportes.
- Duplicidade: hash igual, semelhança nos limites.
- Falhas: gravação, substituição, transação e restauração interrompidas.
- GPX: pausas longas, gravação espaçada, ruído de elevação.
- Datas: atividade perto da meia-noite e da virada de semana, mês e ano.

Atividades reais podem revelar onde você mora e não entram no repositório.
