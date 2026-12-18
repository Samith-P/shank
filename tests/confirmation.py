"""Post-checkpoint sample. Preserve the original report before any further tuning."""

from test_api import client, login
from backend import db, VAR
from backend.answer import resolve
from math import log2
import json, time

CASES = [
    ("When does the automatic screen lock activate?", 11, "five minutes"),
    ("What if I lose my badge?", 19, "temporary pass"),
    ("When should I report a lost device?", 11, "immediately"),
    ("What happens if I return early from leave?", 1, "reopen"),
    ("How much leave for a July starter?", 1, "12 days"),
    ("What if a course spans December and January?", 2, "start date"),
    ("Who claims a shared room?", 3, "employee who paid"),
    ("Can personal fines be reimbursed?", 6, "excluded"),
    ("What if a receipt is lost?", 6, "signed declaration"),
    ("How do we handle a sole supplier exception?", 8, "market search"),
    ("How often does a sponsor review access?", 12, "every quarter"),
    ("Who owns a declined handover?", 17, "outgoing lead"),
    ("How do we log a lost deal?", 21, "competitor outcome"),
    ("What is the probability of closed won deals?", 23, "100 percent"),
    ("How are promotional credits treated?", 24, "total concession"),
]


def test_confirmation(client):
    login(client)
    user = client.get("/api/home").json()["user"]
    output = []
    for q, doc, fragment in CASES:
        ranking = []
        with db.connection() as c:
            resolve(c, user, q, ranking)
        rank = next(
            (
                i
                for i, x in enumerate(ranking, 1)
                if x["doc"] == doc and fragment in x["line"]
            ),
            0,
        )
        t = time.perf_counter()
        response = client.post("/api/ask", json={"q": q, "brief": True}).json()
        ms = round(1000 * (time.perf_counter() - t))
        refs = [
            client.get(f"/api/source/{response['rowid']}/{i}").json()
            for i in range(len(response["sources"]))
        ]
        output.append(
            dict(
                question=q,
                rank=rank,
                ms=ms,
                route=response["route"],
                answer=response["answer"],
                correct=fragment in response["answer"]
                and any(x["doc"] == doc for x in refs),
                quote=any(response["answer"] in x["line"] for x in refs),
                cited_lines=bool(refs) and all(any(line in x["line"] for x in refs) for line in response["answer"].splitlines()),
            )
        )
    ranks = [x["rank"] for x in output if x["rank"]]
    n = len(output)
    print(
        "R1,R5,MRR,nDCG10",
        sum(r == 1 for r in ranks) / n,
        sum(r <= 5 for r in ranks) / n,
        sum(1 / r for r in ranks) / n,
        sum(1 / log2(r + 1) for r in ranks) / n,
    )
    print(
        "correct,quote",
        sum(x["correct"] for x in output),
        sum(x["quote"] for x in output),
    )
    print("ms", sorted(x["ms"] for x in output))
    print(
        "model calls returning verified output",
        sum("Qwen" in x["route"] for x in output),
    )
    path = VAR / "confirmation.json"
    if path.exists():
        path = VAR / "confirmation-repeat.json"
    path.write_text(json.dumps(output, indent=2))
