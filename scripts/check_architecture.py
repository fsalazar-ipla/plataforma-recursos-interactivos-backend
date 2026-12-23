"""Comprueba las reglas del monolito modular descritas en CLAUDE.md.

Uso:  python scripts/check_architecture.py
Sale con 0 si todo cumple y con 1 si hay infracciones.

Con --stop-hook lo ejecuta Claude Code al terminar cada turno: sale con 2 para
que el agente corrija la infracción antes de dar el trabajo por terminado.
"""

import ast
import json
import sys
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
SHARED = "shared"
DB_LIBRARIES = {"pynamodb", "boto3", "botocore", "aioboto3", "aiobotocore"}
DB_FILE = "dynamodb"  # único archivo de cada módulo que conoce la base de datos
WIRING_FILE = "dependencies"  # único archivo que elige la implementación


def is_submodule(dotted: str) -> bool:
    path = ROOT.joinpath(*dotted.split("."))
    return path.with_suffix(".py").is_file() or path.is_dir()


def imported_names(tree: ast.AST, package: list[str]) -> Iterator[tuple[int, str]]:
    """Devuelve (línea, ruta absoluta con puntos) de cada import del archivo."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parents = package[: len(package) - node.level + 1]
                base = ".".join([*parents, *filter(None, [node.module])])
            for alias in node.names:
                full = f"{base}.{alias.name}"
                yield node.lineno, full if is_submodule(full) else base


def check_file(path: Path) -> Iterator[str]:
    relative = path.relative_to(ROOT)
    package = list(relative.parent.parts)
    owner = package[1] if len(package) > 1 else None
    try:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    except SyntaxError as error:
        yield f"{relative.as_posix()}:{error.lineno}: error de sintaxis: {error.msg}"
        return

    for line, name in imported_names(tree, package):
        where = f"{relative.as_posix()}:{line}"
        parts = name.split(".")

        if parts[0] in DB_LIBRARIES and path.stem != DB_FILE:
            yield f"{where}: '{parts[0]}' solo se puede importar en {DB_FILE}.py"

        if parts[0] != "app" or len(parts) < 2 or owner is None:
            continue
        target = parts[1]
        if owner == SHARED and target != SHARED:
            yield f"{where}: app/{SHARED} no puede depender del módulo '{target}'"
        elif target not in (owner, SHARED) and len(parts) > 2:
            yield (
                f"{where}: '{name}' es interno del módulo '{target}'; "
                f"usa solo lo que exporta app/{target}/__init__.py"
            )
        elif target == owner != SHARED and DB_FILE in parts[2:]:
            if path.stem not in (WIRING_FILE, DB_FILE):
                yield (
                    f"{where}: solo {WIRING_FILE}.py puede importar {DB_FILE}.py; "
                    "depende de la interfaz de repository.py"
                )


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    as_hook = "--stop-hook" in sys.argv
    if as_hook and json.load(sys.stdin).get("stop_hook_active"):
        return 0  # ya se avisó en este turno: evita un bucle

    problems = [p for path in sorted(APP.rglob("*.py")) for p in check_file(path)]
    if problems:
        print("Arquitectura: hay infracciones (reglas en CLAUDE.md)", file=sys.stderr)
        print("\n".join(problems), file=sys.stderr)
        return 2 if as_hook else 1
    if not as_hook:
        print("Arquitectura OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
