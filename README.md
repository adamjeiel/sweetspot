# Sweetspot

Aplicativo desktop livre, local-first e offline-first para organizar e analisar atividades de ciclismo (estrada, gravel e XC) no Windows e no Linux.

**Estado:** em desenvolvimento, versões de pré-lançamento.

## Instalar

Baixe na página de [releases](https://github.com/adamjeiel/sweetspot/releases):

- **Windows:** o arquivo `.exe` é portátil, é só executar. Como não é assinado, o Windows pode pedir
  confirmação em "Mais informações" e "Executar assim mesmo".
- **Ubuntu 22.04+, Debian 12+ e derivados:** `sudo apt install ./sweetspot_*_amd64.deb`

## Princípios

- Seus dados ficam no seu computador.
- Sem conta obrigatória e sem telemetria.
- A importação manual de arquivos `.GPX` funciona sem internet. O `.FIT` está planejado.

## Desenvolvimento

Requer Python 3.11+ e [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run ruff check
uv run ruff format --check
uv run mypy src
```

## Documentação

| Arquivo | Conteúdo |
|---|---|
| [AGENTS.md](AGENTS.md) | Regras para agentes de IA |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Camadas e fluxo de dados |
| [docs/SCOPE.md](docs/SCOPE.md) | O que entra no MVP e o que fica fora |
| [docs/CONTRACTS.md](docs/CONTRACTS.md) | Nomes, unidades e modelos |
| [docs/DATABASE.md](docs/DATABASE.md) | Modelo de dados |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Fases e checklist |
| [docs/TESTING.md](docs/TESTING.md) | Estratégia de testes |
| [docs/RELEASE.md](docs/RELEASE.md) | Como publicar uma versão |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Decisões e motivos |

## Licença

GPL-3.0-only. Veja [LICENSE](LICENSE).
