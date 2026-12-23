"""Busca RUT, correos y teléfonos que parezcan reales en los archivos del repo.

Uso:  python scripts/check_personal_data.py
Sale con 0 si no encuentra nada y con 1 si hay algo que revisar.

Con --hook lo ejecuta Claude Code tras escribir un archivo: sale con 2 para que
el agente lo corrija. No muestra el dato encontrado, solo dónde está. No detecta
nombres de personas: eso depende de quien revisa el PR.
"""

import json
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUT = re.compile(r"(?<![\w.])(\d{1,2}\.?\d{3}\.?\d{3})-([\dkK])(?!\w)")
EMAIL = re.compile(r"\b([\w.+-]+)@((?:[\w-]+\.)+[a-zA-Z]{2,})\b")
PHONE = re.compile(r"(?<![\w+])(?:\+?56[ -]?9[ -]?\d{4}[ -]?\d{4}|9[ -]\d{4}[ -]\d{4})(?!\w)")
FAKE_DOMAINS = re.compile(r"(^|\.)(example\.(com|org|net)|example|test|invalid)$", re.IGNORECASE)
TECHNICAL_USERS = {"git", "noreply"}


def is_valid_rut(number: str, digit: str) -> bool:
    digits = number.replace(".", "")
    total = sum(int(d) * (2 + i % 6) for i, d in enumerate(reversed(digits)))
    return "0123456789K0"[11 - total % 11] == digit.upper()


def find(text: str) -> Iterator[tuple[int, str]]:
    for number, line in enumerate(text.splitlines(), start=1):
        if any(is_valid_rut(*match) for match in RUT.findall(line)):
            yield number, "RUT"
        for user, domain in EMAIL.findall(line):
            if user not in TECHNICAL_USERS and not FAKE_DOMAINS.search(domain):
                yield number, "correo"
        if PHONE.search(line):
            yield number, "teléfono"


def repo_files() -> list[Path]:
    """Archivos versionados y nuevos, sin los que ignora git."""
    output = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    return [ROOT / name for name in output.split("\0") if name]


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    as_hook = "--hook" in sys.argv
    if as_hook:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        files = [Path(payload["tool_input"]["file_path"])]
    else:
        files = repo_files()

    problems = []
    for path in files:
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="ignore")
            problems += [f"{path.name}:{line}: posible {kind}" for line, kind in find(text)]
    if problems:
        print("Posibles datos personales; usa datos ficticios (example.com):", file=sys.stderr)
        print("\n".join(problems), file=sys.stderr)
        return 2 if as_hook else 1
    if not as_hook:
        print("Datos personales OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
