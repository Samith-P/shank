from test_api import client, login, ask
from backend import ROOT, VAR
from backend.answer import DENY
import time, json, math


def test_holdout(client):
    login(client)
    results = []
    for i, (q, expected, *extra) in enumerate(
        json.loads((ROOT / "tests/holdout.json").read_text())
    ):
        start = time.perf_counter()
        response = ask(client, q)
        ms = round((time.perf_counter() - start) * 1000, 2)
        refs = [
            client.get(f"/api/source/{response['rowid']}/{j}").json()
            for j in range(len(response["sources"]))
        ]
        answer = response["answer"]
        ok = (
            answer == DENY and not refs
            if expected is None
            else (
                expected in answer
                and DENY not in answer
                and all(x["line"] in answer for x in refs)
                and len(refs) == (2 if 23 <= i < 31 or 39 <= i < 45 else 1)
            )
        )
        for item in extra:
            ok = ok and (
                item in answer
                if isinstance(item, str)
                else any(x["doc"] == item for x in refs)
            )
        if not ok:
            print(q, answer)
        results.append(
            dict(q=q, answer=answer, ok=ok, ms=ms, sources=response["sources"])
        )
    for a, b in [(0, 15), (15, 23), (23, 31), (31, 39), (39, 45), (45, 60), (0, 60)]:
        group = results[a:b]
        timings = sorted(x["ms"] for x in group)
        print(
            a,
            b,
            sum(x["ok"] for x in group),
            [timings[math.ceil(p * len(group)) - 1] for p in (0.5, 0.95, 1)],
        )
    (VAR / "repeat-evaluation.json").write_text(json.dumps(results, indent=2))
