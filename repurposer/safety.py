"""Medication and allergy checks against real FDA drug labels (openFDA).

This is plain text matching on the official label sections "drug interactions"
and "contraindications". It finds mentions, it does not understand clinical
severity. A missing warning does not mean a combination is safe.
"""
import re

import httpx

from . import config

OPENFDA_URL = "https://api.fda.gov/drug/label.json"
_label_cache: dict[str, dict | None] = {}


def fetch_label(drug: str, client: httpx.Client | None = None) -> dict | None:
    key = drug.lower()
    if key in _label_cache:
        return _label_cache[key]
    own = client is None
    client = client or httpx.Client(timeout=config.HTTP_TIMEOUT)
    label = None
    try:
        r = client.get(OPENFDA_URL, params={"search": f'openfda.generic_name:"{key}"', "limit": 1})
        if r.status_code == 200:
            res = r.json()["results"][0]
            label = {
                "interactions": " ".join(res.get("drug_interactions", [])),
                "contraindications": " ".join(res.get("contraindications", [])),
                "set_id": res.get("set_id"),
            }
    except (httpx.HTTPError, KeyError, IndexError, ValueError):
        label = None
    finally:
        if own:
            client.close()
    _label_cache[key] = label
    return label


def _snippet(text: str, term: str, width: int = 110) -> str:
    m = re.search(re.escape(term), text, re.I)
    if not m:
        return ""
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    return ("..." if a else "") + text[a:b].strip() + ("..." if b < len(text) else "")


def check(drug: str, medications: list[str], allergies: list[str]) -> dict:
    label = fetch_label(drug)
    out = {"label_found": label is not None, "warnings": []}
    if label:
        out["label_url"] = f"https://dailymed.nlm.nih.gov/dailymed/lookup.cfm?setid={label['set_id']}" if label.get("set_id") else None
    for a in allergies:
        a = a.strip()
        if len(a) >= 3 and a.lower() in drug.lower():
            out["warnings"].append({"type": "allergy", "term": a, "snippet": f"You listed {a} as an allergy and this is {drug}."})
        elif label and len(a) >= 3 and re.search(r"\b" + re.escape(a) + r"\b", label["contraindications"], re.I):
            out["warnings"].append({"type": "allergy", "term": a, "snippet": _snippet(label["contraindications"], a)})
    for m in medications:
        m = m.strip()
        if len(m) < 3:
            continue
        if m.lower() in drug.lower():
            out["warnings"].append({"type": "duplicate", "term": m, "snippet": f"You already take {m}."})
        elif label and re.search(r"\b" + re.escape(m) + r"\b", label["interactions"], re.I):
            out["warnings"].append({"type": "interaction", "term": m, "snippet": _snippet(label["interactions"], m)})
        elif label and re.search(r"\b" + re.escape(m) + r"\b", label["contraindications"], re.I):
            out["warnings"].append({"type": "contraindication", "term": m, "snippet": _snippet(label["contraindications"], m)})
    return out
