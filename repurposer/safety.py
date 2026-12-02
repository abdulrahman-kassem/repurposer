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
    key = drug.lower().replace('"', " ").replace("\\", " ").strip()
    if not key:
        return None
    if key in _label_cache:
        return _label_cache[key]
    own = client is None
    client = client or httpx.Client(timeout=config.HTTP_TIMEOUT)
    label = None
    cacheable = True
    try:
        r = client.get(OPENFDA_URL, params={"search": f'openfda.generic_name:"{key}"', "limit": 1})
        if r.status_code == 200:
            res = r.json()["results"][0]
            label = {
                "interactions": " ".join(res.get("drug_interactions", [])),
                "contraindications": " ".join(res.get("contraindications", [])),
                # OTC labels often leave interactions and contraindications empty and put the
                # allergy and bleeding warnings here instead (e.g. ibuprofen and aspirin).
                "warnings": " ".join(res.get("warnings", []) + res.get("warnings_and_cautions", [])),
                "set_id": res.get("set_id"),
            }
        elif r.status_code != 404:
            cacheable = False  # rate limit or outage: do not remember it as "no label"
    except (httpx.HTTPError, ValueError):
        label, cacheable = None, False
    except (KeyError, IndexError):
        label = None
    finally:
        if own:
            client.close()
    if cacheable:
        _label_cache[key] = label
    return label


def _snippet(text: str, term: str, width: int = 110) -> str:
    m = re.search(re.escape(term), text, re.I)
    if not m:
        return ""
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    return ("..." if a else "") + text[a:b].strip() + ("..." if b < len(text) else "")


def _find(label: dict, term: str, sections: tuple[str, ...]) -> tuple[str | None, str]:
    """First label section that mentions the term, with a snippet around it."""
    for sec in sections:
        text = label.get(sec) or ""
        if text and re.search(r"\b" + re.escape(term) + r"\b", text, re.I):
            return sec, _snippet(text, term)
    return None, ""


def check(drug: str, medications: list[str], allergies: list[str]) -> dict:
    label = fetch_label(drug)
    out = {"label_found": label is not None, "warnings": []}
    if label:
        out["label_url"] = f"https://dailymed.nlm.nih.gov/dailymed/lookup.cfm?setid={label['set_id']}" if label.get("set_id") else None
    for a in allergies:
        a = a.strip()
        if len(a) < 3:
            continue
        if a.lower() in drug.lower():
            out["warnings"].append({"type": "allergy", "term": a, "snippet": f"You listed {a} as an allergy and this is {drug}."})
        elif label:
            sec, snip = _find(label, a, ("contraindications", "warnings", "interactions"))
            if sec:
                out["warnings"].append({"type": "allergy", "term": a, "snippet": snip})
    for m in medications:
        m = m.strip()
        if len(m) < 3:
            continue
        if m.lower() in drug.lower():
            out["warnings"].append({"type": "duplicate", "term": m, "snippet": f"You already take {m}."})
        elif label:
            sec, snip = _find(label, m, ("interactions", "contraindications", "warnings"))
            if sec:
                kind = "interaction" if sec == "interactions" else "contraindication" if sec == "contraindications" else "interaction"
                out["warnings"].append({"type": kind, "term": m, "snippet": snip})
    return out


def check_own(medications: list[str], allergies: list[str], limit: int = 5) -> list[dict]:
    """Check the medicines the user already takes against the allergies they listed.

    The per-candidate check above only covers drugs Repurposer proposes. This one
    covers what the user is already doing, so a listed allergy that conflicts with a
    current medicine is not missed just because no candidate happened to match.
    """
    meds = [m.strip() for m in medications if len(m.strip()) >= 3][:limit]
    alls = [a.strip() for a in allergies if len(a.strip()) >= 3][:limit]
    out: list[dict] = []
    if not meds or not alls:
        return out
    for m in meds:
        label = fetch_label(m)
        for a in alls:
            if a.lower() in m.lower():
                out.append({"type": "allergy", "drug": m, "term": a,
                            "snippet": f"You listed {a} as an allergy and also take {m}."})
            elif label:
                sec, snip = _find(label, a, ("contraindications", "warnings", "interactions"))
                if sec:
                    kind = "contraindication" if sec == "contraindications" else "allergy" if sec == "warnings" else "interaction"
                    out.append({"type": kind, "drug": m, "term": a, "snippet": snip})
    return out
