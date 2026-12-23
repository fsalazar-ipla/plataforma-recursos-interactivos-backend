import pytest

from scripts import check_architecture


@pytest.fixture
def check(tmp_path, monkeypatch):
    for name in ("users/__init__", "users/router", "courses/__init__", "shared/config"):
        file = tmp_path / "app" / f"{name}.py"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()
    monkeypatch.setattr(check_architecture, "ROOT", tmp_path)

    def run(name, code):
        file = tmp_path / "app" / f"{name}.py"
        file.write_text(code, encoding="utf-8")
        return list(check_architecture.check_file(file))

    return run


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("courses/service", "from app.users import User"),
        ("courses/service", "from app import users"),
        ("courses/service", "from app.shared.config import settings"),
        ("courses/dynamodb", "from pynamodb.models import Model"),
        ("courses/dependencies", "from app.courses.dynamodb import Repo"),
    ],
)
def test_allowed(check, name, code):
    assert check(name, code) == []


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("courses/service", "from app.users.router import router"),
        ("courses/service", "from app.users import router"),
        ("courses/service", "from ..users import router"),
        ("courses/service", "import app.users.router"),
        ("courses/service", "import boto3"),
        ("courses/service", "from .dynamodb import Repo"),
        ("shared/config", "from app.users import User"),
    ],
)
def test_forbidden(check, name, code):
    assert len(check(name, code)) == 1
