# Arquitetura

Aplicativo modular em camadas. As regras de import estão em [docs/CONTRACTS.md](docs/CONTRACTS.md) e são verificadas por `tests/unit/test_architecture.py`.

```
ui  ->  services  ->  database, importers  ->  core, platform
```

A `ui/` também usa `core/` (modelos) e `i18n/`.

## Fluxo de importação

1. A `ui/` entrega os caminhos escolhidos a `services/`.
2. `importers/` valida e normaliza cada GPX ou FIT para os mesmos modelos.
3. `services/` verifica duplicidade no `database/`.
4. `platform/` copia o arquivo para a pasta gerenciada, com escrita atômica.
5. `database/` registra a atividade em uma transação.
6. Se o registro falhar, a cópia é removida. Na abertura, o app reconcilia arquivos sem registro.

Arquivos e SQLite não compartilham transação, por isso os passos 4 a 6 existem.

## Onde os dados ficam

| Dado | Local |
|---|---|
| Arquivos de atividade | Pasta escolhida pelo usuário |
| Banco, configurações, cache, backups | Pasta interna de dados do app |
