import base64

import pytest


def create(client, course_id="curso-1", title="Video"):
    response = client.post("/resources", json={"course_id": course_id, "title": title})
    assert response.status_code == 201
    return response.json()


def test_create_and_get(client):
    created = create(client)
    response = client.get(f"/resources/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_missing_returns_404(client):
    assert client.get("/resources/no-existe").status_code == 404


def test_list_only_returns_the_course(client):
    expected = create(client, "curso-1")
    create(client, "curso-2")
    page = client.get("/resources", params={"course_id": "curso-1"}).json()
    assert page == {"items": [expected], "next_cursor": None}


def test_pagination_returns_everything_newest_first(client):
    created = [create(client, title=f"Recurso {n}")["id"] for n in range(5)]
    seen, cursor = [], None
    for _ in range(5):
        params = {"course_id": "curso-1", "limit": 2}
        if cursor:
            params["cursor"] = cursor
        page = client.get("/resources", params=params).json()
        assert len(page["items"]) <= 2
        seen += [item["id"] for item in page["items"]]
        cursor = page["next_cursor"]
        if cursor is None:
            break
    assert cursor is None
    assert seen == created[::-1]


@pytest.mark.parametrize("raw", [b"basura", b"[1, 2]", b'["a"]', b"7", b"\xff"])
def test_invalid_cursor_returns_400(client, raw):
    cursor = base64.urlsafe_b64encode(raw).decode()
    response = client.get("/resources", params={"course_id": "curso-1", "cursor": cursor})
    assert response.status_code == 400


def test_empty_title_is_rejected(client):
    assert client.post("/resources", json={"course_id": "c", "title": ""}).status_code == 422


def test_database_failure_returns_503(client_without_tables):
    assert client_without_tables.get("/resources/x").status_code == 503
    params = {"course_id": "curso-1"}
    assert client_without_tables.get("/resources", params=params).status_code == 503
