# Sweetspot

Free, local-first, and offline-first desktop app for organizing and analyzing cycling activities (road, gravel, and XC) on Windows and Linux.

**Status:** in development, pre-release builds.

## Install

Download from the [releases](https://github.com/adamjeiel/sweetspot/releases) page:

- **Windows:** the `.exe` file is portable; just run it. Because it is unsigned, Windows may ask for confirmation under "More info" and "Run anyway".
- **Ubuntu 22.04+, Debian 12+, and derivatives:** `sudo apt install ./sweetspot_*_amd64.deb`

## Principles

- Your data stays on your computer. The optional map is off by default; when on, the map server
  learns the area of the rides you open.
- No mandatory account and no telemetry.
- Manual `.GPX` file import works offline. `.FIT` is planned.

## Development

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run ruff check
uv run ruff format --check
uv run mypy src
```

## Documentation

| File | Contents |
|---|---|
| [AGENTS.md](AGENTS.md) | Rules for AI agents |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Layers and data flow |
| [docs/SCOPE.md](docs/SCOPE.md) | What is in scope for MVP and what is out |
| [docs/CONTRACTS.md](docs/CONTRACTS.md) | Names, units, and models |
| [docs/DATABASE.md](docs/DATABASE.md) | Data model |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Phases and checklist |
| [docs/TESTING.md](docs/TESTING.md) | Testing strategy |
| [docs/RELEASE.md](docs/RELEASE.md) | How to publish a release |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Decisions and rationale |

## License

GPL-3.0-only. See [LICENSE](LICENSE).