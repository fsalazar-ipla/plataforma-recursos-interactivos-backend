import pytest

from scripts.check_personal_data import find

# Los datos se arman por partes para que el propio detector no marque este archivo.


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("11.111.111" + "-1", "RUT"),
        ("11111111" + "-1", "RUT"),
        ("alguien@" + "correo.cl", "correo"),
        ("+56 9 " + "1234 5678", "teléfono"),
        ("569" + "12345678", "teléfono"),
    ],
)
def test_detects(text, kind):
    assert list(find(f"dato: {text}")) == [(1, kind)]


@pytest.mark.parametrize(
    "text",
    ["11.111.111" + "-2", "alguien@example.com", "@router.get", "fastapi==0.168.4", "2026-12-23"],
)
def test_ignores(text):
    assert list(find(text)) == []
