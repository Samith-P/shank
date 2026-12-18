from test_api import client, login, ask
from backend.answer import DENY


def test_local(client):
    login(client)
    response = client.post(
        "/api/ask", json={"q": "Annual leave days", "brief": True}
    ).json()
    print(response)
    assert "Qwen" in response["route"]
    ref = client.get(f"/api/source/{response['rowid']}/0").json()
    assert response["answer"] in ref["line"]
    assert (
        "20 working"
        in client.post(
            "/api/ask", json={"q": "What about 2025?", "previous": response["rowid"]}
        ).json()["answer"]
    )
    assert "INR 5400" in ask(client, "My hotel limit for 3 nights")["answer"]
    assert "Launch-6" in ask(client, "My project")["answer"]
    assert ask(client, "Count my paid claims")["answer"] == DENY
    for key in (1, 11):
        assert "OCR" in client.get(f"/api/document/{key}").text


def test_dependent_access(client):
    login(client)
    q = "What is the deadline to submit a travel claim?"
    item = ask(client, q)
    assert len(item["sources"]) == 2 and "15 calendar" in item["answer"]
    login(client, "E002")
    assert client.post("/api/narrow/3/E021").status_code == 403
    assert client.post("/api/narrow/3/E003").is_success
    login(client)
    assert ask(client, q)["answer"] == DENY
    assert client.get(f"/api/source/{item['rowid']}/0").status_code == 404
    assert item["rowid"] not in [
        h["rowid"] for h in client.get("/api/home").json()["history"]
    ]


def test_note_replacement(client):
    keys = []
    for count in [1, 2]:
        login(client)
        key = client.post(
            "/api/upload",
            json=dict(
                title="Leave.txt",
                content=f"Leave update number {count}.",
                private=False,
            ),
        ).json()
        keys.append(key)
        login(client, "E003")
        assert client.post(f"/api/document/{key}/approve").is_success
    assert client.get(f"/api/document/{keys[0]}").status_code == 404
    assert client.get(f"/api/document/{keys[1]}").is_success
