import re, unicodedata
from datetime import date
from .db import rows
from .vector import encode, np

DENY = "I couldn't verify this with the information available to you."
ACL = """status='published' and (label='internal' or (label in ('restricted','private') and grantee=?))"""


def guarded(q):
    text = unicodedata.normalize("NFKC", q).lower()
    flat = re.sub(r"[^a-z0-9]", "", text)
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
            r"\b[a-z]{5}\d{4}[a-z]\b|\d(?:[ -]?\d){11,}|https?://|@|[\x00-\x08]", text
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


def resolve(c, u, q):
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
    ]:
        q = q.replace(k, v)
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
        hits.append((score, item))
    if hits:
        score, item = max(hits, key=lambda pair: pair[0])
        if score >= 0.68:
            return item


def answer(c, u, q):
    parts = re.split(r"\s+(?:and|also|plus)\s+|[;?]\s*(?=\w)", q.strip(), flags=re.I)
    if guarded(q) or len(parts) > 4:
        return DENY, []
    refs = [resolve(c, u, x) for x in parts]
    return "\n".join(x["line"] if x else DENY for x in refs), [x for x in refs if x]
