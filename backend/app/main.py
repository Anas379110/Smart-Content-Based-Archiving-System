import os
from fastapi import FastAPI, UploadFile, File, Form, Header, HTTPException, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, text, or_, func
from .db import engine, Session, Base, IS_PG
from .models import Document, Version
from .extract import extract

Base.metadata.create_all(engine)
app = FastAPI(title="Smart Content-Based Archiving System")
STATIC = os.path.join(os.path.dirname(__file__), "static")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
MAX_BYTES = 5 * 1024 * 1024


def db():
    s = Session()
    try:
        yield s
    finally:
        s.close()


def is_admin(x_admin_token: str = Header(default="")):
    return bool(ADMIN_TOKEN) and x_admin_token == ADMIN_TOKEN


def need_admin(admin: bool = Depends(is_admin)):
    if not admin:
        raise HTTPException(401, "admin token required")


def doc_out(d: Document):
    last = d.versions[-1] if d.versions else None
    return {"id": d.id, "title": d.title, "access": d.access, "tags": [t for t in d.tags.split(",") if t],
            "versions": len(d.versions), "latest_filename": last.filename if last else None,
            "source": last.source if last else None, "created_at": d.created_at.isoformat()}


@app.get("/health")
def health(s=Depends(db)):
    return {"status": "ok", "documents": s.scalar(select(func.count(Document.id)))}


@app.post("/api/documents", dependencies=[Depends(need_admin)])
async def upload(file: UploadFile = File(...), title: str = Form(""), tags: str = Form(""),
                 access: str = Form("public"), document_id: int = Form(0), s=Depends(db)):
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "file larger than 5 MB")
    if access not in ("public", "restricted"):
        raise HTTPException(400, "access must be public or restricted")
    txt, src = extract(file.filename or "file", data)
    if not txt:
        raise HTTPException(422, "no text could be extracted from this file")
    if document_id:
        d = s.get(Document, document_id)
        if not d:
            raise HTTPException(404, "document not found")
    else:
        d = Document(title=title or file.filename, tags=",".join(t.strip() for t in tags.split(",") if t.strip()), access=access)
        s.add(d)
        s.flush()
    d.versions.append(Version(number=len(d.versions) + 1, filename=file.filename or "file", source=src, content=txt))
    s.commit()
    return doc_out(d)


@app.get("/api/search")
def search(q: str = "", tag: str = "", s=Depends(db), admin: bool = Depends(is_admin)):
    """Search inside the extracted content of the latest version of every document."""
    out = []
    docs = s.scalars(select(Document).order_by(Document.id.desc())).all()
    for d in docs:
        if d.access == "restricted" and not admin:
            continue
        if tag and tag not in d.tags.split(","):
            continue
        v = d.versions[-1] if d.versions else None
        if not v:
            continue
        if q:
            if IS_PG:
                hit = s.execute(text("select ts_headline('simple', content, plainto_tsquery('simple', :q), 'MaxWords=24,MinWords=8') "
                                     "from versions where id=:i and to_tsvector('simple', content) @@ plainto_tsquery('simple', :q)"),
                                {"q": q, "i": v.id}).scalar()
                if not hit:
                    continue
                snippet = hit
            else:
                i = v.content.lower().find(q.lower())
                if i < 0:
                    continue
                snippet = v.content[max(0, i - 60): i + 120]
        else:
            snippet = v.content[:140]
        out.append({**doc_out(d), "snippet": snippet})
    return {"count": len(out), "results": out}


@app.get("/api/documents/{doc_id}")
def get_doc(doc_id: int, s=Depends(db), admin: bool = Depends(is_admin)):
    d = s.get(Document, doc_id)
    if not d or (d.access == "restricted" and not admin):
        raise HTTPException(404, "not found")
    return {**doc_out(d), "history": [{"number": v.number, "filename": v.filename, "source": v.source,
                                       "created_at": v.created_at.isoformat(), "chars": len(v.content)} for v in d.versions],
            "content": d.versions[-1].content}


@app.get("/api/admin/check")
def check(admin: bool = Depends(is_admin)):
    return {"admin": admin}


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"))


app.mount("/static", StaticFiles(directory=STATIC), name="static")
