import pytest, sqlite3, json
from backend import db, VAR
from backend.app import app, guarded
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    clone = tmp_path / "demo.db"
    with db.connection() as source:
        dest = sqlite3.connect(clone)
        source.backup(dest)
        dest.close()
    monkeypatch.setattr(db, "DB", clone)
    with TestClient(app, headers={"x-shank": "1"}) as api:
        yield api


def login(api, uid="E006"):
    passwords = {
        a: d
        for a, b, c, d in (
            x.split() for x in (VAR / "accounts.tsv").read_text().splitlines()
        )
    }
    assert api.post("/api/login", json=dict(id=uid, password=passwords[uid])).is_success


def ask(api, q):
    return api.post("/api/ask", json={"q": q}).json()


def test_demo(client):
    assert client.get("/api/home").status_code == 401
    login(client)
    for q, expected in [
        ("What is the G3 domestic hotel limit?", "3500"),
        ("2025 annual leave", "20 working"),
        ("sum my claims", "2550"),
        ("payroll audit reference", "couldn"),
    ]:
        result = ask(client, q)
        print(result)
        assert expected in result["answer"]
    assert client.get("/api/stats").status_code == 403
    assert (
        client.post("/api/ask", json=dict(q="annual leave", grade="G5")).status_code
        == 422
    )
    assert client.get("/api/document/5").status_code == 404
    assert client.post("/api/logout").is_success
    assert client.get("/api/home").status_code == 401


def test_access(client):
    login(client, "E002")
    key = ask(client, "Personnel audit reference")["rowid"]
    path = f"/api/source/{key}/0"
    assert "SC-VAULT" in client.get(path).text
    login(client, "E001")
    assert client.get(path).status_code == 404
    assert client.get("/api/document/5").status_code == 404
    login(client, "E002")
    assert client.post("/api/document/5/retire").is_success
    assert client.get(path).status_code == 404
    assert not client.get("/api/home").json()["history"]


def test_review(client):
    login(client, "E002")

    def submit(text):
        return client.post(
            "/api/upload",
            json={"title": "Rules.txt", "content": text, "private": False},
        )

    assert submit("Invoice rules for freight").status_code == 422
    key = submit("Leave requests need a form.").json()
    path = f"/api/document/{key}/approve"
    assert client.post(path).status_code == 403
    login(client, "E022")
    assert client.post(path).status_code == 403
    login(client, "E003")
    assert client.post(path).is_success
    login(client)
    assert client.get(f"/api/document/{key}").is_success
