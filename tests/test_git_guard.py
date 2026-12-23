import importlib.util
from pathlib import Path

import pytest

HOOK = Path(__file__).parent.parent / ".claude" / "hooks" / "git_guard.py"
spec = importlib.util.spec_from_file_location("git_guard", HOOK)
git_guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(git_guard)


def decide(monkeypatch, command, branch):
    monkeypatch.setattr(git_guard, "current_branch", lambda directory: branch)
    decision = git_guard.review(command, ".")
    return decision[0] if decision else "pass"


@pytest.mark.parametrize(
    "command",
    [
        "git status",
        "git log --oneline | head",
        "git --no-pager diff",
        "git branch -a",
        "git stash list",
        "cat .gitignore",
        "echo git push",
        "gh pr view 1",
        "gh api repos/a/b",
    ],
)
def test_reading_is_free(monkeypatch, command):
    assert decide(monkeypatch, command, "main") == "pass"


@pytest.mark.parametrize(
    "command",
    [
        "git add .",
        "git switch -c feat/x",
        "git branch -D x",
        "git commit -m 'x'",
        "git commit -m @'\nit's a test\n'@",
        "git commit -m \"$(cat <<'EOF'\nfix: no usar git push origin main\nEOF\n)\"",
        "git push",
        "git push -u origin feat/x",
        "git push origin main-fix",
        "if ($?) { git push }",
        'x="$(git push)"',
        "gh pr create --fill",
        "gh pr merge 1",
        "gh api repos/a/b -X DELETE",
    ],
)
def test_changes_ask_on_a_branch(monkeypatch, command):
    assert decide(monkeypatch, command, "feat/x") == "ask"


@pytest.mark.parametrize(
    ("command", "branch"),
    [
        ("git commit -m x", "main"),
        ('git add . && git commit -m "a; b"', "main"),
        ("git push", "main"),
        ("git push -u origin HEAD", "main"),
        ("git push origin main", "feat/x"),
        ("git push origin HEAD:main", "feat/x"),
        ("git push --force origin +main", "feat/x"),
        ("git status\ngit push origin main", "feat/x"),
        ('bash -c "git push origin main"', "feat/x"),
        (r'& "C:\Program Files\Git\bin\git.exe" push origin main', "feat/x"),
    ],
)
def test_direct_changes_to_main_are_denied(monkeypatch, command, branch):
    assert decide(monkeypatch, command, branch) == "deny"


def test_commit_after_creating_a_branch_asks(monkeypatch):
    assert decide(monkeypatch, "git switch -c feat/x && git commit -m x", "main") == "ask"
