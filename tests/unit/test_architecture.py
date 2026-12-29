# SPDX-License-Identifier: GPL-3.0-only
"""Check that each layer only imports what docs/CONTRACTS.md allows."""

import ast
from pathlib import Path

PACKAGE = Path(__file__).parents[2] / "src" / "sweetspot"
ALLOWED = {
    "core": set(),
    "platform": set(),
    "i18n": set(),
    "database": {"core", "platform"},
    "importers": {"core", "platform"},
    "integrations": {"core", "platform"},
    "services": {"core", "database", "importers", "integrations", "platform"},
    "ui": {"core", "services", "i18n"},
}


def imported_modules(path: Path) -> list[str]:
    """Return the absolute names of everything a file imports."""
    package = ["sweetspot", *path.relative_to(PACKAGE).parts[:-1]]
    names: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = package[: len(package) - node.level + 1] if node.level else []
            module = ".".join([*base, *([node.module] if node.module else [])])
            names.extend(f"{module}.{alias.name}" for alias in node.names)
    return names


def test_layers_respect_boundaries() -> None:
    problems = []
    for layer, allowed in ALLOWED.items():
        for path in (PACKAGE / layer).rglob("*.py"):
            for name in imported_modules(path):
                parts = name.split(".")
                if parts[0] == "PySide6" and layer != "ui":
                    problems.append(f"{path.name}: Qt outside ui/")
                if parts[0] == "sweetspot" and len(parts) > 1:
                    if parts[1] in ALLOWED and parts[1] not in allowed | {layer}:
                        problems.append(f"{path.name}: {layer} imports {parts[1]}")
    assert not problems, problems
