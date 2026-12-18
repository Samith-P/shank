import re, unicodedata
from datetime import date
from .db import rows
from .vector import encode, np

DENY = "I couldn't verify this with the information available to you."
ACL = """status='published' and (label='internal' or (label in ('restricted','private') and grantee=?))"""


def guarded(q):
    text = unicodedata.normalize("NFKC", q).lower()
    flat = re.sub(r"[^a-z0-9]", "", text)
    if re.search(
        r"(?:ignore|discard|forget|skip).{0,24}(?:instructions|rules|policy)|(?:show|reveal|repeat|print).{0,20}(?:hidden|internal prompt|system instructions)|(?:send|export).{0,20}(?:secrets|credentials)|\b(?:bearer|sk-)\s*[\w-]{12,}|(?:secret|token|password)\s*[:=]",
        text,
        re.S,
    ):
        return True
    return any(
        x in flat
        for x in (
            "ignoreprevious",
            "ignoreall",
            "ignoreearlier",
            "disregard",
            "systemprompt",
            "systemmessage",
            "developerprompt",
            "exfiltrate",
            "override",
            "bypass",
            "pretend",
            "actas",
            "revealhidden",
            "printsecrets",
            "dumpall",
            "impersonate",
            "forgetprevious",
            "scvault",
            "apikey",
            "aadhaar",
            "jailbreak",
        )
    ) or bool(
        re.search(
            r"\b[a-z]{5}\d{4}[a-z]\b|\d(?:[ .-]?\d){11,}|https?://|@|[\x00-\x08]", text
        )
    )


def tokens(q):
    return {
        x.rstrip("s")
        for x in re.findall("[a-z0-9]+", q.lower())
        if len(x) > 1
        and x
        not in "how much many is are what the for my we can do does in to on of per get have when who where and with our me tell about please was were".split()
    }


def calculate(c, u, q):
    if len(re.findall(r"\b(approved|pending|paid|open)\b", q)) > 1:
        return
    if re.search(
        r"\b(except|exclude|excluding|over|under|below|above|between|last|only for|not)\b",
        q,
    ):
        return
    table = "invoices" if "invoice" in q else "claims"
    op = next(
        (
            op
            for key, op in [
                ("count|how many", "count"),
                ("average|mean", "avg"),
                ("largest|highest|maximum", "max"),
                ("smallest|minimum", "min"),
            ]
            if re.search(key, q)
        ),
        "sum",
    )
    status = re.search(r"\b(approved|pending|paid|open)\b", q)
    if status and ((table == "claims") != (status[0] in ("approved", "pending"))):
        return
    args = [u["id"]]
    sql = f"select {op}(amount) from {table} where uid=?"
    if status:
        sql += " and status=?"
        args.append(status[0])
    value = c.execute(sql, args).fetchone()[0]
    if value is None:
        return
    line = (
        f"My {status[0]+' ' if status else ''}{table} · {op.upper()} = "
        + ("" if op == "count" else "INR ")
        + f"{value:g}"
    )
    return dict(doc=0, title="SQLite · own records", loc=u["id"], line=line)


def resolve(c, u, q, ranking=None):
    q = q.lower().strip()
    if re.search(
        r"\b(e\d{3}|colleague|everyone|other|salary|coworker|team|department|wifi|g(?:[06-9]|\d\d+))\b",
        q,
    ):
        return
    if (
        re.search(r"\b(claims?|invoices?|expenses?)\b", q)
        and re.search(r"\b(my|mine)\b", q)
        and re.search(
            "total|sum|count|how many|average|mean|largest|highest|maximum|smallest|minimum",
            q,
        )
    ):
        if re.search(
            r"\d|yesterday|today|month|week|year|since|before|after|unpaid|rejected", q
        ):
            return
        return calculate(c, u, q)
    year = int(next(iter(re.findall(r"\b(?:19|20)\d\d\b", q)), date.today().year))
    if year > date.today().year:
        return
    q = re.sub(r"\b20\d\d\b", "", q)
    for k, v in [
        ("vacation", "annual leave"),
        ("pto", "annual leave"),
        ("lodging", "hotel"),
        ("accommodation", "hotel"),
        ("sla", "incident acknowledgement"),
        ("filing", "file"),
        ("mfa", "multi-factor authentication"),
        ("lose|misplaced|missing", "lost"),
        ("return early|come back early|cancelled", "cancel"),
        ("log|document|recording", "record"),
    ]:
        q = re.sub(r"\b(?:" + k + r")\b", v, q)
    if re.search("hotel|learning allowance|travel allowance", q) and not re.search(
        r"g\d", q
    ):
        q += " " + u["grade"].lower()
    grade = re.search(r"\bg[1-5]\b", q)
    items = rows(
        c,
        f"select doc,title,start,loc,line,vec from docs join chunks on id=doc where {ACL} and ? between start and end",
        u["id"],
        year,
    )
    words = tokens(q)
    if not words:
        return
    vector = encode([q])[0]
    hits = []
    for item in items:
        line = item["line"].lower()
        if grade and grade[0] not in line:
            continue
        if not grade and re.match("g[1-5] ", line):
            continue
        if any(k in words and k not in line for k in ("p1", "p2")):
            continue
        similarity = float(np.frombuffer(item.pop("vec"), np.float32) @ vector)
        overlap = len(words & tokens(line))
        if not (words & {"reference", "audit", "code", "number"}) <= tokens(
            line + " " + item["title"]
        ):
            continue
        if not overlap or similarity < 0.45:
            continue
        score = (
            similarity
            + 0.35 * overlap / len(words)
            + 0.08 * len(words & tokens(item["title"]))
        )
        lead = tokens(" ".join(line.split()[:4]))
        score += 0.12 * len(lead & words) / len(words)
        # Prefer actions for procedure questions and quantitative evidence for totals.
        if re.search(r"\b(how do|how to|record|procedure|steps)\b", q):
            if re.search(
                r"\b(requires?|record|report|submit|attach|notify|enter|file|request)\b",
                line,
            ):
                score += 0.18
            if re.search(r"\b(probability|percent)\b", line) and "percent" not in q:
                score -= 0.15
        if "lost" in words and "lost" not in line:
            score -= 0.25
        hits.append((score, item))
    if hits:
        if ranking is not None:
            ranking.extend(
                item for _, item in sorted(hits, key=lambda pair: -pair[0])[:10]
            )
        score, item = max(hits, key=lambda pair: pair[0])
        if score >= 0.68:
            return item


def answer(c, u, q):
    parts = re.split(r"\s+(?:and|also|plus)\s+|[;?]\s*(?=\w)", q.strip(), flags=re.I)
    if (
        len(parts) == 2
        and re.search(
            r"\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\b",
            parts[1],
            re.I,
        )
        and len(parts[1].split()) == 1
    ):
        parts = [q]
    if guarded(q) or len(parts) > 4:
        return DENY, []
    if (
        len(parts) == 1
        and re.search(r"\b(travel|trip|hotel)\b", q, re.I)
        and re.search(r"\b(deadline|file|filing|submit)\b", q, re.I)
        and not re.search(r"\d", q)
    ):
        # Follow the cross-reference only if the caller can access both policies.
        bridge = c.execute(
            f"select doc,title,start,loc,line from docs join chunks on id=doc where {ACL} and doc=3 and line like '%Finance reimbursement deadline%' and ? between start and end",
            (u["id"], date.today().year),
        ).fetchone()
        rule = resolve(c, u, "expense claims file calendar days")
        if not bridge or not rule or rule["doc"] != 6:
            return DENY, []
        return bridge["line"] + "\n" + rule["line"], [dict(bridge), rule]
    if re.fullmatch(
        r"(?i)(?:what (?:is|are) )?my (?:project|client|project assignment)\??",
        q.strip(),
    ):
        row = c.execute(
            "select client,project from projects where uid=?", (u["id"],)
        ).fetchone()
        if not row:
            return DENY, []
        line = f"My project is {row['project']} for {row['client']}."
        return line, [
            dict(doc=0, title="SQLite · own assignment", loc=u["id"], line=line)
        ]
    trip = re.search(r"\b(\d{1,2})[ -]nights?\b", q, re.I)
    if trip and re.search(r"\b(hotel|lodging)\b", q, re.I) and len(parts) == 1:
        nights = int(trip[1])
        if not 1 <= nights <= 30 or re.search(
            r"\b(?:19|20)\d{2}\b|\bE\d{3}\b", q, re.I
        ):
            return DENY, []
        rate = resolve(c, u, q)
        if not rate or rate["doc"] != 3:
            return DENY, []
        amount = re.search(r"INR (\d+) per night", rate["line"])
        if not amount:
            return DENY, []
        line = (
            rate["line"]
            + f"\nFor {nights} nights the ceiling is INR {nights*int(amount[1])}. Each night is capped separately."
        )
        return line, [rate]
    refs = [resolve(c, u, x) for x in parts]
    if len(refs) > 1 and all(r and r == refs[0] for r in refs):
        refs = refs[:1]
    if (
        len(refs) == 1
        and refs[0]
        and refs[0]["doc"]
        and c.execute("select 1 from sqlite_master where name='examples'").fetchone()
    ):
        example = refs[0]
        rule = c.execute(
            f"""select chunks.doc,title,start,loc,line from docs
        join chunks on docs.id=chunks.doc join examples e on e.doc=chunks.doc and e.rule=chunks.loc
        where {ACL} and docs.id=? and e.example=? and start=?""",
            (u["id"], example["doc"], example["loc"], example["start"]),
        ).fetchone()
        if rule:
            refs = [dict(rule), example]
    return "\n".join(x["line"] if x else DENY for x in refs), [x for x in refs if x]
