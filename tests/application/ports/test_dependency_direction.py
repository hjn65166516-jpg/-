from __future__ import annotations

import ast
from pathlib import Path


PROJECT_ROOT = Path(__file__).parents[3]
DOMAIN_ROOT = PROJECT_ROOT / "backend" / "app" / "domain"
PORTS_ROOT = PROJECT_ROOT / "backend" / "app" / "application" / "ports"


def imported_modules(path: Path) -> list[str]:
    modules: list[str] = []
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            modules.append(node.module or "")
    return modules


def test_domain_does_not_depend_on_application() -> None:
    violations = [
        f"{path.name}: {module}"
        for path in DOMAIN_ROOT.glob("*.py")
        for module in imported_modules(path)
        if module.startswith("backend.app.application")
    ]

    assert violations == []


def test_ports_depend_only_on_stdlib_and_domain() -> None:
    allowed_roots = {
        "__future__",
        "collections",
        "dataclasses",
        "typing",
    }
    violations: list[str] = []

    for path in PORTS_ROOT.glob("*.py"):
        for module in imported_modules(path):
            if module.startswith("backend.app.domain"):
                continue
            if module.startswith("backend.app.application.ports"):
                continue
            if module.split(".", 1)[0] in allowed_roots:
                continue
            violations.append(f"{path.name}: {module}")

    assert violations == []


def test_application_tree_matches_closed_task004_allowlist() -> None:
    accepted_port_files = {
        "backend/app/application/ports/__init__.py",
        "backend/app/application/ports/agent_stack.py",
        "backend/app/application/ports/device_transport.py",
        "backend/app/application/ports/quest_provider.py",
        "backend/app/application/ports/verifier.py",
        "backend/app/application/ports/world_repository.py",
    }
    actual_port_files = {
        path.relative_to(PROJECT_ROOT).as_posix()
        for path in PORTS_ROOT.glob("*.py")
    }

    assert actual_port_files == accepted_port_files

    approved_application_files = {
        "backend/app/application/__init__.py",
        *accepted_port_files,
        "backend/app/application/use_cases/__init__.py",
        "backend/app/application/use_cases/find_green.py",
    }
    actual_application_files = {
        path.relative_to(PROJECT_ROOT).as_posix()
        for path in (PROJECT_ROOT / "backend" / "app" / "application").rglob("*.py")
    }

    assert actual_application_files <= approved_application_files


def test_ports_source_contains_no_frozen_integration_runtime() -> None:
    forbidden_markers = {
        "com15",
        "agent_link",
        "rorolee",
        "httpx",
        "requests",
        "authorization",
        "ndjson",
        "serial",
        "bluetooth",
        "tidb",
        "firmware",
    }
    violations: list[str] = []

    for path in PORTS_ROOT.glob("*.py"):
        source = path.read_text(encoding="utf-8").casefold()
        for marker in forbidden_markers:
            if marker in source:
                violations.append(f"{path.name}: {marker}")

    assert violations == []
