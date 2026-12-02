"""Best-effort English -> Arabic translation for text that comes from public databases.

Disease descriptions, disease names and indication lists are written in English by
Open Targets. For the Arabic view they are machine translated through a free public
translation endpoint. Only public database text is sent, never anything the user typed.
If the service is slow or down the English original is shown instead, so this can
never break a result. Translations are cached in memory.
"""
import json
import re
import threading
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import httpx

from . import arabic

_cache: dict[str, str] = {}
_lock = threading.Lock()
_MAX_CACHE = 4000
ENDPOINT = "https://translate.googleapis.com/translate_a/single"
TIMEOUT = 6.0

MOA_WORDS = [
    ("positive allosteric modulator", "منشّط ألوستيري"),
    ("negative allosteric modulator", "مثبّط ألوستيري"),
    ("partial agonist", "منبّه جزئي"),
    ("inverse agonist", "منبّه عكسي"),
    ("agonist", "منبّه"), ("antagonist", "مضاد"), ("inhibitor", "مثبّط"), ("blocker", "حاصر"),
    ("activator", "منشّط"), ("modulator", "معدّل"), ("stimulator", "محفّز"), ("opener", "فاتح"),
    ("degrader", "محلّل"), ("inducer", "مُحفِّز"), ("antibody", "جسم مضاد"),
]


def _ok(text) -> bool:
    return isinstance(text, str) and bool(text.strip())


def _google(text: str) -> str | None:
    url = ENDPOINT + "?" + urllib.parse.urlencode({"client": "gtx", "sl": "en", "tl": "ar", "dt": "t", "q": text[:1500]})
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as r:
            data = json.loads(r.read().decode("utf-8"))
        return "".join(part[0] for part in data[0] if part and part[0]).strip() or None
    except Exception:  # network, rate limit, bad payload: fall back, never raise
        return None


def _mymemory(text: str) -> str | None:
    """Fallback. The free tier takes about 500 characters per request, so long text is cut by sentence."""
    chunks, cur = [], ""
    for sent in re.split(r"(?<=[.!?])\s+", text):
        if len(cur) + len(sent) + 1 > 450 and cur:
            chunks.append(cur)
            cur = ""
        cur = f"{cur} {sent}".strip()
    if cur:
        chunks.append(cur)
    out = []
    try:
        for ch in chunks[:3]:
            r = httpx.get("https://api.mymemory.translated.net/get", params={"q": ch[:480], "langpair": "en|ar"}, timeout=TIMEOUT)
            r.raise_for_status()
            body = r.json()
            t = (body.get("responseData") or {}).get("translatedText")
            if body.get("responseStatus") != 200 or not _ok(t) or "MYMEMORY WARNING" in t:
                return None
            out.append(t)
    except Exception:
        return None
    return " ".join(out) or None


def to_arabic(text: str | None) -> str | None:
    """Translate one string. Returns None when it cannot be translated."""
    if not _ok(text):
        return None
    text = text.strip()
    if arabic.has_arabic(text):
        return text
    with _lock:
        if text in _cache:
            return _cache[text] or None
    out = _google(text) or _mymemory(text)
    if out:  # only cache successes, so a temporary outage heals itself
        with _lock:
            if len(_cache) > _MAX_CACHE:
                _cache.clear()
            _cache[text] = out
    return out


def moa_to_arabic(text: str | None) -> str | None:
    """'Beta-2 adrenergic receptor agonist' -> 'منبّه Beta-2 adrenergic receptor'. Target names stay in English."""
    if not _ok(text):
        return None
    low = text.lower().strip()
    for en, ar in sorted(MOA_WORDS, key=lambda pair: -len(pair[0])):
        if low.endswith(en):
            target = text.strip()[: len(text.strip()) - len(en)].strip()
            return f"{ar} {target}".strip()
    return None


def disease_name_ar(name: str) -> str | None:
    hit = arabic.name_to_arabic(name)
    return hit or to_arabic(name)


def localize(result: dict, lang: str) -> dict:
    """Return a copy of an analyze() result with Arabic fields added when lang == 'ar'."""
    if lang != "ar":
        return result
    res = dict(result)
    d = dict(res["disease"])
    cands = [dict(c) for c in res["results"]]
    jobs = {"name": lambda: disease_name_ar(d["name"]),
            "desc": lambda: to_arabic((d.get("description") or "")[:700])}
    for i, c in enumerate(cands):
        inds = [x for x in c.get("other_indications") or [] if x]
        jobs[f"ind{i}"] = (lambda inds=inds: _translate_list(inds))
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {k: ex.submit(f) for k, f in jobs.items()}
        vals = {k: f.result() for k, f in futs.items()}
    d["name_ar"] = vals["name"]
    d["description_ar"] = vals["desc"]
    for i, c in enumerate(cands):
        c["other_indications_ar"] = vals.get(f"ind{i}")
        c["mechanisms_ar"] = [moa_to_arabic(m) or m for m in c.get("mechanisms") or []]
    res["disease"], res["results"] = d, cands
    res["translated"] = bool(vals["desc"] or vals["name"])
    return res


def _translate_list(items: list[str]) -> list[str] | None:
    if not items:
        return None
    joined = to_arabic(" | ".join(items))
    if not joined:
        return None
    parts = [p.strip() for p in re.split(r"\s*\|\s*", joined)]
    return parts if len(parts) == len(items) else None
