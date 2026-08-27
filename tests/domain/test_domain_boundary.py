from __future__ import annotations

import ast
from pathlib import Path

from backend.app.domain.base import StrictDomainModel
from backend.app.domain.constants import SCHEMA_VERSION


DOMAIN_ROOT = Path(__file__).parents[2] / "backend" / "app" / "domain"
SCHEMAS_ROOT = Path(__file__).parents[2] / "backend" / "app" / "schemas"


def descendants(model: type[StrictDomainModel]) -> set[type[StrictDomainModel]]:
    found: set[type[StrictDomainModel]] = set()
    pending = list(model.__subclasses__())
    while pending:
        child = pending.pop()
        if child not in found:
            found.add(child)
            pending.extend(child.__subclasses__())
    return found


def test_every_domain_model_is_strict_and_forbids_extra_fields() -> None:
    models = descendants(StrictDomainModel)

    assert models
    assert all(model.model_config.get("strict") is True for model in models)
    assert all(model.model_config.get("extra") == "forbid" for model in models)


def test_schema_version_has_one_literal_source() -> None:
    occurrences: list[tuple[Path, int]] = []
    for path in DOMAIN_ROOT.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and node.value == "1.0":
                occurrences.append((path, node.lineno))

    assert SCHEMA_VERSION == "1.0"
    assert occurrences == [(DOMAIN_ROOT / "constants.py", 3)]


def test_domain_imports_are_limited_to_stdlib_pydantic_and_domain() -> None:
    allowed_roots = {"__future__", "datetime", "enum", "typing", "uuid", "pydantic"}
    invalid_imports: list[str] = []

    for path in DOMAIN_ROOT.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            else:
                continue

            for name in names:
                root = name.split(".", 1)[0]
                if root in allowed_roots:
                    continue
                if name.startswith("backend.app.domain"):
                    continue
                invalid_imports.append(f"{path.name}: {name}")

    assert invalid_imports == []


def test_schemas_directory_contains_no_python_domain_models() -> None:
    assert list(SCHEMAS_ROOT.glob("*.py")) == []
