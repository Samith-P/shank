import yaml, secrets, json, hashlib
from . import ROOT, VAR
from .db import connection, DB
from .files import roundtrip
from .vector import encode
from bcrypt import hashpw, gensalt


def ingest(c, id, title, parts):
    for start in range(0, len(parts), 12):
        batch = parts[start : start + 12]
        for (loc, line), vec in zip(batch, encode([title + " " + x for _, x in batch])):
            c.execute(
                "insert into chunks values(?,?,?,?)", (id, loc, line, vec.tobytes())
            )


def setup():
    if DB.exists():
        raise SystemExit("Database already exists. Refusing to overwrite.")
    facts = yaml.safe_load((ROOT / "data/facts.yaml").read_text())
    corpus = ROOT / "data/corpus"
    corpus.mkdir(exist_ok=True)
    manifest = []
    with connection() as c:
        c.executescript(
            """
        pragma journal_mode=WAL;
        create table users(id text primary key,name,dept,grade,role,office,password);
        create table sessions(token primary key,uid,expires);
        create table docs(id integer primary key,title,dept,label,grantee,start,end,status,author,kind);
        create table chunks(doc,loc,line,vec);
        create table history(uid,q,answer,refs);
        create table events(ts,uid,action,detail,ms);
        create table claims(uid,amount,status);
        create table invoices(uid,amount,status,client);
        create table projects(uid,client,project);
        """
        )
        n = 0
        with (VAR / "accounts.tsv").open("w") as accounts:
            for dept, count in facts["departments"].items():
                for j in range(count):
                    n += 1
                    uid = f"E{n:03}"
                    name = (
                        "Asha Ravi Dev Tara Neha Jay Aditi Noor Kabir Maya".split()[
                            (n - 1) % 10
                        ]
                        + " "
                        + "Das Rao Shah Roy Singh Bedi Iyer Bose Patel Jain".split()[
                            (n - 1) // 10
                        ]
                    )
                    role = {4: "admin", 5: "auditor"}.get(
                        n, "head" if j == 0 else "reviewer" if j < 3 else "employee"
                    )
                    password = secrets.token_urlsafe(12)
                    print(uid, dept, role, password, sep="\t", file=accounts)
                    c.execute(
                        "insert into users values(?,?,?,?,?,?,?)",
                        (
                            uid,
                            name,
                            dept,
                            "G5" if j == 0 else f"G{j%5+1}",
                            role,
                            ["Pune", "Delhi", "Chennai"][n % 3],
                            hashpw(password.encode(), gensalt(10)),
                        ),
                    )
                    for k, status in enumerate(["approved", "pending", "approved"]):
                        c.execute(
                            "insert into claims values(?,?,?)",
                            (uid, 100 * n + 250 * k, status),
                        )
                    client = ["Cedar", "Indigo", "Maple"][n % 3]
                    c.execute(
                        "insert into invoices values(?,?,?,?)",
                        (uid, 1200 * n, "paid" if n % 2 else "open", client),
                    )
                    c.execute(
                        "insert into projects values(?,?,?)",
                        (uid, client, f"Launch-{n}"),
                    )
        build_sources(c, facts, corpus)
        assert n == 100


def build_sources(c, facts, corpus, refresh=False):
    manifest = []
    examples = yaml.safe_load((ROOT / "data/cases.yaml").read_text(encoding="utf8"))
    if len(examples) != 25:
        raise ValueError("Case registry incomplete")
    for i, (title, ext, *lines) in enumerate(facts["sources"], 1):
        dept = list(facts["departments"])[(i - 1) // 5]
        if isinstance(lines[-1], list):
            values = lines.pop()
            template = lines.pop()
            lines.extend(template.format(k, v) for k, v in enumerate(values, 1))
        lines.extend(facts["guidance"][i - 1])
        path = corpus / f"{i:02}-{title}.{ext}"
        parts = roundtrip(path, title, lines, examples[i - 1])
        lines += examples[i - 1]
        if [line for _, line in parts] != lines:
            raise ValueError(
                (path, [(a, b) for (_, a), b in zip(parts, lines) if a != b])
            )
        old = i in (4, 7, 14)
        start = 2025 if old else 2026
        end = 2025 if old else 9999
        grant = {5: "E002", 10: "E022", 15: "E042", 20: "E062", 25: "E087"}.get(i)
        label = "restricted" if grant else "internal"
        if refresh:
            assert c.execute(
                "select 1 from docs where id=? and author='seed' and title=?",
                (i, title),
            ).fetchone()
            c.execute("delete from chunks where doc=?", (i,))
        c.execute(
            "insert or ignore into docs values(?,?,?,?,?,?,?,'published','seed','policy')",
            (i, title, dept, label, grant, start, end),
        )
        ingest(c, i, title, parts)
        c.execute(
            "create table if not exists examples(doc integer,example text,rule text,primary key(doc,example))"
        )
        c.execute("delete from examples where doc=?", (i,))
        c.executemany(
            "insert into examples values(?,?,?)",
            [
                (i, part[0], parts[n][0])
                for n, part in enumerate(parts[-len(examples[i - 1]) :])
            ],
        )
        manifest.append(
            dict(
                id=i,
                file=path.name,
                owner=dept,
                family=title,
                classification=label,
                grant=grant,
                start=start,
                end=end,
                status="published",
                origin="facts.yaml + cases.yaml",
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                chunks=len(parts),
            )
        )
    assert len(manifest) == 25
    (corpus.parent / "manifest.json").write_text(json.dumps(manifest, indent=2))
    if refresh:
        for rowid, raw in c.execute("select rowid,refs from history").fetchall():
            refs = json.loads(raw)
            for ref in refs:
                if 1 <= ref["doc"] <= 25:
                    match = c.execute(
                        "select loc from chunks where doc=? and line=?",
                        (ref["doc"], ref["line"]),
                    ).fetchone()
                    if match:
                        ref["loc"] = match[0]
            c.execute(
                "update history set refs=? where rowid=?", (json.dumps(refs), rowid)
            )
    print(len(manifest), "sources", sum(x["chunks"] for x in manifest), "passages")


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["--refresh"]:
        with connection() as c:
            c.execute("begin immediate")
            build_sources(
                c,
                yaml.safe_load((ROOT / "data/facts.yaml").read_text()),
                ROOT / "data/corpus",
                True,
            )
    else:
        setup()
