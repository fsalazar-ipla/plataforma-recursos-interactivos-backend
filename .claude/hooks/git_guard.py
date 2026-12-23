"""Hook PreToolUse: nada cambia en git ni en GitHub sin consentimiento.

- Lectura (status, log, diff...): pasa sin preguntar.
- Commit o push directo a main: bloqueado; a main solo se llega por PR.
- Todo lo demás, incluido lo que no reconoce: pide confirmación al usuario.

Evita descuidos del agente; no es una barrera de seguridad. La protección real
de main es la regla de rama en GitHub.
"""

import json
import re
import shlex
import subprocess
import sys

MAIN = "main"
GIT_READ = {
    "blame",
    "cat-file",
    "check-ignore",
    "describe",
    "diff",
    "for-each-ref",
    "grep",
    "help",
    "log",
    "ls-files",
    "ls-remote",
    "ls-tree",
    "merge-base",
    "name-rev",
    "rev-list",
    "rev-parse",
    "shortlog",
    "show",
    "status",
    "version",
    "--version",
    "--help",
}
GIT_COMMITS = {"commit", "cherry-pick", "revert", "am"}
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
PUSH_OPTIONS_WITH_VALUE = {"-o", "--push-option", "--receive-pack", "--exec", "--repo"}
BRANCH_READ_FLAGS = {
    "-a",
    "-r",
    "-v",
    "-vv",
    "-l",
    "--all",
    "--remotes",
    "--list",
    "--show-current",
}
GH_READ = {"view", "list", "diff", "checks", "status", "watch"}
GH_API_WRITE = re.compile(r"^(-X|-f|-F|--method|--field|--raw-field|--input)")
SHELLS = {"bash", "sh", "powershell", "pwsh", "cmd"}
NOT_RUNNERS = {"echo", "grep", "rg", "which", "where", "man", "type", "get-command", "write-output"}
SEPARATORS = ";&|()\n"

ASK, DENY = "ask", "deny"


def segments(command: str) -> list[list[str]]:
    """Separa el comando en órdenes simples respetando las comillas."""
    lexer = shlex.shlex(command.replace("\\", "/"), posix=True, punctuation_chars=SEPARATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    result: list[list[str]] = [[]]
    for token in lexer:
        if token and set(token) <= set(SEPARATORS):
            result.append([])
        elif token.strip("`{}"):
            result[-1].append(token.strip("`{}"))
    return [segment for segment in result if segment]


def program(token: str) -> str:
    return token.rsplit("/", 1)[-1].lower().removesuffix(".exe")


def current_branch(directory: str) -> str:
    result = subprocess.run(
        ["git", "-C", directory, "branch", "--show-current"],
        capture_output=True,
        text=True,
        timeout=5,
    )
    return result.stdout.strip()


def is_git_read(sub: str, args: list[str]) -> bool:
    if sub in GIT_READ:
        return True
    if sub == "branch":
        return all(arg in BRANCH_READ_FLAGS for arg in args)
    if sub == "remote":
        return not args or args[0] in {"-v", "show", "get-url"}
    if sub in {"stash", "worktree"}:
        return args[:1] in (["list"], ["show"])
    if sub == "reflog":
        return args[:1] in ([], ["show"])
    if sub == "tag":
        return not args or args[0] in {"-l", "--list"}
    if sub == "config":
        return args[:1] in (["--get"], ["--list"], ["-l"], ["get"], ["list"])
    return False


def pushes_to_main(args: list[str], branch: str) -> bool:
    positional, skip = [], False
    for arg in args:
        if skip:
            skip = False
        elif arg in PUSH_OPTIONS_WITH_VALUE:
            skip = True
        elif arg in {"--all", "--mirror", "--branches"}:
            return True
        elif not arg.startswith("-"):
            positional.append(arg)
    refs = positional[1:]
    if not refs:
        return branch == MAIN
    for ref in refs:
        target = ref.lstrip("+").rsplit(":", 1)[-1].removeprefix("refs/heads/")
        if target == MAIN or (target in {"HEAD", "@"} and branch == MAIN):
            return True
    return False


def review_git(args: list[str], cwd: str, switched: bool) -> tuple[str, str] | None:
    directory, args = cwd, list(args)
    while args and args[0].startswith("-") and args[0] not in GIT_READ:
        option = args.pop(0)
        if option in GIT_OPTIONS_WITH_VALUE and args:
            value = args.pop(0)
            directory = value if option == "-C" else directory
    if not args:
        return None
    sub, rest = args[0], args[1:]
    if is_git_read(sub, rest):
        return None
    # Si antes se cambia de rama en el mismo comando, la rama actual no sirve.
    branch = "" if switched else current_branch(directory)
    if sub in GIT_COMMITS and branch == MAIN:
        return DENY, f"'git {sub}' en {MAIN}: trabaja en una rama y abre un PR."
    if sub == "push" and pushes_to_main(rest, branch):
        return DENY, f"push directo a {MAIN}: sube tu rama y abre un PR."
    return ASK, f"'git {sub}' modifica el repositorio y necesita tu consentimiento."


def review_gh(args: list[str]) -> tuple[str, str] | None:
    if not args or args[0] in {"--version", "--help", "version", "help", "search", "status"}:
        return None
    if args[0] == "api":
        if not any(GH_API_WRITE.match(arg) for arg in args[1:]):
            return None
    elif args[1:2] and args[1] in GH_READ:
        return None
    return ASK, f"'gh {' '.join(args[:2])}' puede modificar GitHub y necesita tu consentimiento."


def review(command: str, cwd: str) -> tuple[str, str] | None:
    """Devuelve la decisión más estricta para todo el comando."""
    if not re.search(r"\b(git|gh)\b", command, re.IGNORECASE):
        return None
    try:
        parsed = segments(command)
    except ValueError:  # comillas que no se pueden interpretar
        return ASK, "El comando menciona git y no se pudo analizar."
    findings, switched = [], False
    for tokens in parsed:
        names = [program(token) for token in tokens]
        for token in tokens:
            nested = re.findall(r"(?:\$\(|`)\s*((?:git|gh)\s[^)`]*)", token)
            if " " in token and names[0] in SHELLS:
                nested.append(token)
            findings += [review(text, cwd) for text in nested]
        if names[0] in NOT_RUNNERS:
            continue
        index = next((i for i, name in enumerate(names) if name in {"git", "gh"}), None)
        if index is None:
            continue
        args = tokens[index + 1 :]
        if names[index] == "gh":
            findings.append(review_gh(args))
        else:
            findings.append(review_git(args, cwd, switched))
            switched = switched or "switch" in args or "checkout" in args
    findings = [finding for finding in findings if finding]
    return next((f for f in findings if f[0] == DENY), findings[0] if findings else None)


def main() -> None:
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        decision = review(payload["tool_input"].get("command", ""), payload.get("cwd") or ".")
    except Exception as error:  # ante la duda, que decida el usuario
        decision = ASK, f"No se pudo analizar el comando ({error})."
    if decision:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": decision[0],
                        "permissionDecisionReason": decision[1],
                    }
                }
            )
        )


if __name__ == "__main__":
    main()
