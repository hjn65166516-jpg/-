from __future__ import annotations

import ast
from pathlib import Path


PROJECT_ROOT = Path(__file__).parents[3]
DOMAIN_ROOT = PROJECT_ROOT / "backend" / "app" / "domain"
PORTS_ROOT = PROJECT_ROOT / "backend" / "app" / "application" / "ports"
USE_CASES_ROOT = PROJECT_ROOT / "backend" / "app" / "application" / "use_cases"


def imported_modules(path: Path) -> list[str]:
    modules: list[str] = []
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            modules.append(node.module or "")
    return modules


def test_only_approved_use_case_production_files_exist() -> None:
    files = {
        path.relative_to(PROJECT_ROOT).as_posix()
        for path in USE_CASES_ROOT.rglob("*.py")
    }

    assert files == {
        "backend/app/application/use_cases/__init__.py",
        "backend/app/application/use_cases/find_green.py",
    }


def test_use_cases_depend_only_on_stdlib_ports_and_domain() -> None:
    allowed_stdlib = {
        "__future__",
        "collections",
        "datetime",
        "uuid",
    }
    violations: list[str] = []

    for path in USE_CASES_ROOT.glob("*.py"):
        for module in imported_modules(path):
            if module.startswith("backend.app.application.ports"):
                continue
            if module.startswith("backend.app.application.use_cases"):
                continue
            if module.startswith("backend.app.domain"):
                continue
            if module.split(".", 1)[0] in allowed_stdlib:
                continue
            violations.append(f"{path.name}: {module}")

    assert violations == []


def test_domain_and_ports_do_not_depend_on_use_cases() -> None:
    violations = [
        f"{path.relative_to(PROJECT_ROOT).as_posix()}: {module}"
        for root in (DOMAIN_ROOT, PORTS_ROOT)
        for path in root.glob("*.py")
        for module in imported_modules(path)
        if module.startswith("backend.app.application.use_cases")
    ]

    assert violations == []


def test_find_green_has_no_concrete_infrastructure_imports() -> None:
    modules = imported_modules(USE_CASES_ROOT / "find_green.py")
    forbidden_roots = {
        "aiohttp",
        "bleak",
        "cv2",
        "fastapi",
        "httpx",
        "requests",
        "serial",
        "sqlalchemy",
    }

    assert not any(module.split(".", 1)[0] in forbidden_roots for module in modules)
    assert not any("agent_stack" in module for module in modules)


def test_find_green_does_not_use_deferred_domain_actions_or_events() -> None:
    source = (USE_CASES_ROOT / "find_green.py").read_text(encoding="utf-8")

    assert "QUEST_STARTED" not in source
    assert "QUEST_COMPLETED" not in source
    assert "SHOW_HINT" not in source
