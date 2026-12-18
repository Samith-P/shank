from . import ROOT
from .db import connection, rows, digest
from .answer import answer, ACL, guarded
from .seed import ingest
import time, json, secrets, re, math, bcrypt
from fastapi import FastAPI, Request, Response, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field, ConfigDict

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method != "GET" and (
        request.headers.get("x-shank") != "1"
        or request.headers.get("sec-fetch-site", "same-origin") != "same-origin"
    ):
        return Response(status_code=403)
    if request.method != "GET" and (
        not request.headers.get("content-length", "").isdigit()
        or int(request.headers["content-length"]) > 64000
    ):
        return Response(status_code=413)
    response = await call_next(request)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'",
            "X-Content-Type-Options": "nosniff",
        }
    )
    return response


def check(ok, status=403):
    if not ok:
        raise HTTPException(status, "Unavailable")


def db():
    with connection() as c:
        c.execute("begin immediate")
        yield c


def audit(c, uid, event, detail="", ms=0):
    c.execute(
        "insert into events values(?,?,?,?,?)",
        (time.time(), digest(uid)[:12], event, detail, ms),
    )


def user(request: Request, c=Depends(db)):
    result = rows(
        c,
        "select id,name,dept,role,grade,office from users join sessions on id=uid where token=? and expires>?",
        digest(request.cookies.get("sid", "")),
        time.time(),
    )
    check(result, 401)
    return result[0]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Body):
    id: str = Field(max_length=10)
    password: str = Field(max_length=64)


dummy = bcrypt.hashpw(secrets.token_bytes(20), bcrypt.gensalt(10))


@app.post("/api/login")
def login(data: Login, response: Response, c=Depends(db)):
    uid = data.id.upper()
    check(
        c.execute(
            "select count(*) from events where action='failed' and ts>?",
            (time.time() - 60,),
        ).fetchone()[0]
        < 10,
        429,
    )
    row = c.execute("select password from users where id=?", (uid,)).fetchone()
    if (
        not bcrypt.checkpw(data.password.encode()[:72], row[0] if row else dummy)
        or not row
    ):
        audit(c, uid, "failed")
        return Response(status_code=401)
    sid = secrets.token_urlsafe(32)
    c.execute(
        "insert into sessions values(?,?,?)", (digest(sid), uid, time.time() + 28800)
    )
    response.set_cookie("sid", sid, httponly=True, samesite="strict", max_age=28800)
    audit(c, uid, "login")
    return True


@app.post("/api/logout")
def logout(request: Request, response: Response, u=Depends(user), c=Depends(db)):
    c.execute("delete from sessions where token=?", (digest(request.cookies["sid"]),))
    response.delete_cookie("sid")
    return True


def visible(c, u, doc):
    return c.execute(
        f"select 1 from docs where id=? and {ACL}", (doc, u["id"])
    ).fetchone()


@app.get("/api/home")
def home(u=Depends(user), c=Depends(db)):
    history = []
    for row in rows(
        c,
        "select rowid,q,answer,refs from history where uid=? order by rowid desc limit 40",
        u["id"],
    ):
        refs = json.loads(row.pop("refs"))
        if all(not x["doc"] or visible(c, u, x["doc"]) for x in refs):
            history.append(dict(row, sources=[x["title"] for x in refs]))
    docs = rows(
        c,
        f"select id,title,start,status,dept,label,author from docs where ({ACL}) or (author=? and status='draft') or (status='draft' and dept=? and ? in ('reviewer','head'))",
        u["id"],
        u["id"],
        u["dept"],
        u["role"],
    )
    return dict(user=u, history=history, docs=docs)


class Query(Body):
    q: str = Field(min_length=1, max_length=600)


@app.post("/api/ask")
def ask(data: Query, u=Depends(user), c=Depends(db)):
    t = time.perf_counter()
    result, refs = answer(c, u, data.q)
    check(all(not x["doc"] or visible(c, u, x["doc"]) for x in refs))
    ms = round((time.perf_counter() - t) * 1000)
    audit(
        c,
        u["id"],
        "answer" if refs else "refusal",
        (
            "guard"
            if guarded(data.q)
            else "+".join("docs" if x["doc"] else "sql" for x in refs)
        ),
        ms,
    )
    if guarded(data.q):
        return dict(answer=result, sources=[])
    key = c.execute(
        "insert into history values(?,?,?,?)",
        (u["id"], data.q, result, json.dumps(refs)),
    ).lastrowid
    return dict(rowid=key, answer=result, sources=[x["title"] for x in refs])


@app.get("/api/source/{key}/{index}")
def source(key: int, index: int, u=Depends(user), c=Depends(db)):
    row = c.execute(
        "select refs from history where rowid=? and uid=?", (key, u["id"])
    ).fetchone()
    check(row, 404)
    refs = json.loads(row[0])
    check(0 <= index < len(refs), 404)
    ref = refs[index]
    check(not ref["doc"] or visible(c, u, ref["doc"]), 404)
    return ref


@app.get("/api/document/{key}")
def read(key: int, u=Depends(user), c=Depends(db)):
    check(
        visible(c, u, key)
        or c.execute(
            "select 1 from docs where id=? and status='draft' and dept=? and ? in ('head','reviewer')",
            (key, u["dept"], u["role"]),
        ).fetchone(),
        404,
    )
    return rows(c, "select loc,line from chunks where doc=?", key)


class Upload(Body):
    title: str = Field(pattern=r"^[\w -]{1,60}\.txt$")
    content: str = Field(min_length=12, max_length=12000)
    private: bool


@app.post("/api/upload")
def upload(data: Upload, u=Depends(user), c=Depends(db)):
    lines = [x.strip() for x in data.content.splitlines() if x.strip()]
    check(
        lines
        and len(lines) <= 30
        and all(len(x) <= 400 and x.isprintable() for x in lines)
        and not guarded(data.title + " " + data.content)
        and not re.search(
            r"[<>]|restricted|confidential|salary|payroll|bank account|password\s*[:=]",
            data.content,
            re.I,
        ),
        422,
    )
    if not data.private:
        categories = {
            "HR": "leave|benefit|personnel",
            "Finance": "invoice|expense|procurement",
            "IT": "vpn|incident|security",
            "Operations": "handover|dispatch|office",
            "Sales": "discount|deal|forecast",
        }
        check(
            {
                k
                for k, v in categories.items()
                if re.search(r"\b(" + v + r")s?\b", data.content, re.I)
            }
            == {u["dept"]},
            422,
        )
    key = c.execute(
        "insert into docs(title,dept,label,grantee,start,end,status,author,kind) values(?,?,?,?,2026,9999,?,?,?)",
        (
            data.title,
            u["dept"],
            "private" if data.private else "internal",
            u["id"] if data.private else None,
            "published" if data.private else "draft",
            u["id"],
            "note",
        ),
    ).lastrowid
    ingest(c, key, data.title, [(f"Line {i}", x) for i, x in enumerate(lines, 1)])
    audit(c, u["id"], "upload", str(key))
    return key


@app.post("/api/document/{key}/{action}")
def change(key: int, action: str, u=Depends(user), c=Depends(db)):
    row = c.execute("select * from docs where id=?", (key,)).fetchone()
    check(row and row["dept"] == u["dept"])
    review = u["role"] in ("head", "reviewer")
    if action == "retire":
        check(
            row["status"] == "published"
            and ((review and row["label"] == "internal") or row["grantee"] == u["id"])
        )
        status = "retired"
    else:
        check(
            review
            and row["status"] == "draft"
            and row["author"] != u["id"]
            and action in ("approve", "reject")
        )
        status = "published" if action == "approve" else "rejected"
    c.execute("update docs set status=? where id=?", (status, key))
    audit(c, u["id"], action, str(key))
    return True


@app.post("/api/revoke/{uid}")
def revoke(uid: str, u=Depends(user), c=Depends(db)):
    check(u["role"] == "admin")
    c.execute("delete from sessions where uid=?", (uid,))
    audit(c, u["id"], "revoke")
    return True


@app.get("/api/stats")
def stats(u=Depends(user), c=Depends(db)):
    check(u["role"] == "auditor")
    times = [
        x[0]
        for x in c.execute(
            "select ms from events where action in ('answer','refusal') order by ms"
        )
    ]
    return dict(
        requests=len(times),
        timings=(
            [times[math.ceil(len(times) * p) - 1] for p in (0.5, 0.95, 1)]
            if times
            else []
        ),
        events=rows(
            c, "select action,detail,ms from events order by rowid desc limit 30"
        ),
    )


app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True))
