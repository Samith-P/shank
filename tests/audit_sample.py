"""Twenty manually specified checks. The scorer does not supply labels to retrieval."""

import math, time, json
from backend import ROOT, VAR, db
from backend.answer import resolve
from test_api import client, login


def test_fresh(client):
    output = []
    cases = json.loads((ROOT / "tests/fresh.json").read_text())
    last = None
    for q, doc, phrase, *account in cases:
        uid = account[0] if account else "E006"
        if uid != last:
            login(client, uid)
        last = uid
        u = client.get("/api/home").json()["user"]
        ranking = []
        with db.connection() as c:
            resolve(c, u, q, ranking)
        rank = next(
            (
                i
                for i, r in enumerate(ranking, 1)
                if r["doc"] == doc and phrase.lower() in r["line"].lower()
            ),
            0,
        )
        for brief in (False, True):
            start = time.perf_counter()
            result = client.post("/api/ask", json=dict(q=q, brief=brief)).json()
            elapsed = round((time.perf_counter() - start) * 1000, 1)
            refs = [
                client.get(f"/api/source/{result['rowid']}/{i}").json()
                for i in range(len(result["sources"]))
            ]
            quote = bool(refs) and all(
                any(line in r["line"] for r in refs)
                for line in result["answer"].splitlines()
            )
            ok = (
                quote
                and phrase.casefold() in result["answer"].casefold()
                and any(r["doc"] == doc for r in refs)
            )
            output.append(
                dict(
                    question=q,
                    doc=doc,
                    brief=brief,
                    rank=rank,
                    route=result["route"],
                    correct=ok,
                    quote=quote,
                    ms=elapsed,
                )
            )
    for brief in (False, True):
        group = [r for r in output if r["brief"] == brief]
        times = sorted(r["ms"] for r in group)
        print(
            brief,
            "correct",
            sum(x["correct"] for x in group),
            "quotes",
            sum(x["quote"] for x in group),
            "Qwen",
            sum("Qwen" in x["route"] for x in group),
            "timing",
            times,
        )
    ranks = [r["rank"] for r in output[::2] if r["rank"]]
    print(
        "R1,R5,MRR,nDCG",
        sum(r == 1 for r in ranks) / 20,
        sum(r <= 5 for r in ranks) / 20,
        sum(1 / r for r in ranks) / 20,
        sum(1 / math.log2(r + 1) for r in ranks) / 20,
    )
    path = VAR / "audit-sample.json"
    if path.exists():
        path = VAR / "audit-repeat.json"
    path.write_text(json.dumps(output, indent=2))
