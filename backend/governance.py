"""Approval registry, shared by fresh and existing installations."""

import re, unicodedata
from .db import rows

CATEGORIES = {
    "HR": "leave|benefit|personnel|onboarding|entitlement|holiday",
    "Finance": "invoice|expense|procurement|reimbursement|budget|payment|supplier|purchase order",
    "IT": "vpn|incident|security|credential|password|phishing|firewall",
    "Operations": "handover|dispatch|office|delivery|facilities|reception",
    "Sales": "discount|deal|forecast|opportunity|contract|pricing",
}


def categories(text):
    text = unicodedata.normalize("NFKC", text).casefold().replace("_", " ")
    return {k for k, v in CATEGORIES.items() if re.search(r"\b(" + v + r")s?\b", text)}


def migrate(c):
    c.execute(
        "create table if not exists reviews(doc integer,dept text,approved_by text,primary key(doc,dept))"
    )
    c.execute("create table if not exists disabled(uid text primary key)")
    c.execute(
        "insert or ignore into reviews(doc,dept) select id,dept from docs where status='draft'"
    )


def reviewers(c, key):
    return {
        r["dept"]: r["approved_by"]
        for r in rows(
            c, "select dept,approved_by from reviews where doc=? order by dept", key
        )
    }


def eligible(c, key, u):
    return u["role"] in ("reviewer", "head") and u["dept"] in reviewers(c, key)


def sensitive(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return bool(
        re.search(
            r"[<>]|restricted|confidential|salary|payroll|bank\s*account|(?:password|secret|token|pin|api[_ -]?key)\s*[:=]|-----begin|(?:\d[\s.-]?){10,}|\be\d{3}\b|sk-[a-z0-9_-]{12,}|bearer\s+\S+",
            text,
        )
    )
