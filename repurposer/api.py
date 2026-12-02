import os
import re
import time
from urllib.parse import quote
from collections import defaultdict, deque
from pathlib import Path

from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, service, triage
from .opentargets import OpenTargetsError

STATIC = Path(__file__).parent / "static"
SITE_URL = os.getenv("SITE_URL", "https://repurposer-5906.onrender.com")
app = FastAPI(title="Repurposer", version=__version__,
              description="Ranked drug repurposing leads for a disease, from public data.")


# Simple per-visitor rate limit on the endpoints that call public databases. In memory only:
# nothing about a visitor is written anywhere, and the counters reset when the app restarts.
RATE_LIMIT = int(os.getenv("RATE_LIMIT_PER_MINUTE", "30"))
_hits: dict[str, deque] = defaultdict(deque)
LIMITED = ("/api/repurpose", "/api/assess")


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() or (request.client.host if request.client else "?")


@app.middleware("http")
async def guard(request: Request, call_next):
    path = request.url.path
    if path.startswith(LIMITED) and RATE_LIMIT > 0:
        now, ip = time.time(), _client_ip(request)
        q = _hits[ip]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= RATE_LIMIT:
            retry = max(1, int(60 - (now - q[0])))
            return JSONResponse({"detail": f"Too many requests. Please wait {retry} seconds and try again."},
                                status_code=429, headers={"Retry-After": str(retry)})
        q.append(now)
        if len(_hits) > 5000:
            for k in [k for k, v in _hits.items() if not v or now - v[-1] > 60]:
                _hits.pop(k, None)
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    if path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    elif path.startswith("/static/"):
        response.headers.setdefault("Cache-Control", "public, max-age=3600")
    return response


@app.get("/api/health")
def health():
    return {"status": "ok", "version": __version__}


@app.get("/api/repurpose")
def repurpose(q: str = Query(..., min_length=2, max_length=120),
              limit: int = Query(15, ge=1, le=40),
              include_tested: bool = False,
              lang: str = Query("en", pattern="^(en|ar)$")):
    try:
        return service.analyze(q, limit=limit, include_tested=include_tested, lang=lang)
    except service.NotFound as e:
        raise HTTPException(404, str(e))
    except OpenTargetsError as e:
        raise HTTPException(502, f"Data source unavailable: {e}")


class AssessIn(BaseModel):
    age: int | None = Field(None, ge=0, le=120)
    sex: str | None = Field(None, pattern="^(male|female)$")
    temperature_c: float | None = Field(None, ge=30, le=45)
    systolic: int | None = Field(None, ge=50, le=300)
    diastolic: int | None = Field(None, ge=30, le=200)
    heart_rate: int | None = Field(None, ge=20, le=300)
    spo2: float | None = Field(None, ge=50, le=100)
    resp_rate: int | None = Field(None, ge=4, le=80)
    glucose_mgdl: float | None = Field(None, ge=10, le=1000)
    weight_kg: float | None = Field(None, ge=2, le=400)
    height_cm: float | None = Field(None, ge=40, le=250)
    symptoms: list[str] = Field(default_factory=list, max_length=40)
    duration_days: int | None = Field(None, ge=0, le=3650)
    chronic: list[str] = Field(default_factory=list, max_length=20)
    medications: list[str] = Field(default_factory=list, max_length=30)
    allergies: list[str] = Field(default_factory=list, max_length=20)
    pregnant: bool = False


@app.get("/api/symptoms")
def symptom_list():
    return [{"key": k, "en": v[0], "ar": v[1], "red": k in triage.RED_SYMPTOMS}
            for k, v in triage.SYMPTOMS.items()]


@app.post("/api/assess")
def assess(body: AssessIn, lang: str = Query("en", pattern="^(en|ar)$")):
    unknown = [s for s in body.symptoms if s not in triage.SYMPTOMS]
    if unknown:
        raise HTTPException(422, f"Unknown symptoms: {unknown}")
    data = body.model_dump()
    if not any(v for v in data.values() if v not in (None, [], "")):
        raise HTTPException(422, "Enter at least one vital sign or symptom.")
    try:
        return service.assess(triage.Inputs(**data), lang=lang)
    except OpenTargetsError as e:
        raise HTTPException(502, f"Data source unavailable: {e}")


_INDEX_HTML = (STATIC / "index.html").read_text(encoding="utf-8")


def _esc(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def _share_html(q: str, lang: str) -> str:
    """The page, with the link-preview tags rewritten for the disease in the URL.

    Sharing copies /?q=<disease>; without this the preview is the same generic card for
    every shared link. Crawlers read these tags without running JavaScript, so the
    disease name has to be in the HTML the server sends.
    """
    name = " ".join((q or "").split())[:80]
    if not name:
        return _INDEX_HTML
    ar = (lang or "en").lower().startswith("ar")
    url = f"{SITE_URL}/?q={quote(name)}" + ("&lang=ar" if ar else "")
    if ar:
        title = f"Repurposer: أدوية موجودة قد تفيد في {name}"
        desc = (f"قائمة مرتبة بأدوية معتمدة أو في التجارب قد تُعاد توظيفها لـ {name}، "
                "مع الدليل وراء كل نتيجة. أداة بحثية وليست نصيحة طبية.")
    else:
        title = f"Repurposer: existing drugs that could help {name}"
        desc = (f"Ranked approved and clinical-stage drugs that could be repurposed for {name}, "
                "with the evidence behind each lead. Research tool, not medical advice.")
    html = _INDEX_HTML
    for prop, value in (("og:title", title), ("twitter:title", title),
                        ("og:description", desc), ("twitter:description", desc),
                        ("og:url", url)):
        html = re.sub(rf'(<meta (?:property|name)="{prop}" content=")[^"]*(")',
                      lambda m: m.group(1) + _esc(value) + m.group(2), html)
    html = re.sub(r"<title>[^<]*</title>", lambda m: f"<title>{_esc(title)}</title>", html)
    html = re.sub(r'(<meta name="description" content=")[^"]*(")',
                  lambda m: m.group(1) + _esc(desc) + m.group(2), html)
    return html


@app.get("/")
def index(q: str = "", lang: str = "en"):
    return HTMLResponse(_share_html(q, lang), headers={"Cache-Control": "no-cache"})


@app.get("/robots.txt", include_in_schema=False)
def robots():
    return PlainTextResponse(f"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: {SITE_URL}/sitemap.xml\n")


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap():
    xml = ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
           f"<url><loc>{SITE_URL}/</loc></url></urlset>")
    return PlainTextResponse(xml, media_type="application/xml")


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return FileResponse(STATIC / "favicon.svg", media_type="image/svg+xml")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
