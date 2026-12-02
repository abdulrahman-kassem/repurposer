import difflib
import re
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

from .opentargets import OpenTargetsError
from . import arabic, config, opentargets, pubmed, ranking, translate

_cache: dict[str, tuple[float, dict]] = {}
DISCLAIMER_EN = ("Research tool. Results are leads built from public databases, not medical advice "
                 "and not proof that a drug works for a disease.")
DISCLAIMER_AR = "أداة بحثية. النتائج أفكار مبنية على قواعد بيانات عامة، وليست نصيحة طبية ولا دليلاً على فعالية الدواء."


class NotFound(Exception):
    pass


_INFECTION = ("malaria", "tuberculosis", "covid", "sars", "hiv", "hepatitis", "influenza", "infection", "sepsis", "pneumonia",
              "dengue", "cholera", "typhoid", "bilharzia", "schistosom", "leishmania", "leprosy", "ebola", "measles", "syphilis",
              "gonorrh", "chlamydia", "candidiasis", "toxoplasm", "meningitis", "zika", "rabies", "plague", "anthrax", "mpox", "polio")
CAUTION_INFECTION = {
    "en": "This disease is caused by a germ. The leads below come from the human genes linked to the disease, so they mostly point to ways of calming the body's reaction, not to killing the germ. Do not read them as treatments. Real treatment is an anti-infective chosen by a doctor.",
    "ar": "هذا المرض سببه ميكروب. الأفكار التالية مبنية على جينات الإنسان المرتبطة بالمرض، فهي غالباً تخص تهدئة رد فعل الجسم وليس قتل الميكروب. لا تعتبرها علاجاً. العلاج الحقيقي مضاد للعدوى يحدده الطبيب.",
}


# Open Targets search happily returns measurement and questionnaire entities
# ("multiple sclerosis symptom measurement") or responses ("response to COVID-19
# vaccine") above the disease itself. Those have no useful drug data, so they are
# skipped when the typed name is resolved to a disease.
_NOT_A_DISEASE = re.compile(
    r"\b(measurement|measurements|symptoms?|severity|scores?|levels?|response to|time to|"
    r"age of onset|biomarkers?|susceptibility|status|trait)\b", re.I)
# A qualifier in front of the disease name ("long COVID-19", "COVID-19-associated ...")
# describes a variant or a complication, not the disease someone typed.
_QUALIFIED = re.compile(r"^\s*(long|post|after|history of)\b|\b(related|associated)\b", re.I)


def _skip(name: str) -> bool:
    return bool(_NOT_A_DISEASE.search(name or "") or _QUALIFIED.search(name or ""))


def _key(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", (text or "").lower())).strip()


def _token_match(a: str, b: str) -> bool:
    if a == b:
        return True
    return len(a) >= 5 and len(b) >= 5 and a[:5] == b[:5]


def _similarity(query: str, name: str) -> float:
    """How close a candidate entity name is to what the person typed."""
    q, n = query.split(), name.split()
    if not q or not n:
        return 0.0
    if q == n:
        return 1.0
    matched = sum(1 for t in q if any(_token_match(t, x) for x in n))
    if not matched:  # typos and abbreviations: fall back to plain string closeness
        return 0.4 * difflib.SequenceMatcher(None, query, name).ratio()
    extra = max(0, len(n) - matched)
    return 0.7 * (matched / len(q)) + 0.3 * (1.0 / (1 + extra))


def _best_hit(hits: list[dict], query: str) -> dict | None:
    """The hit whose name is closest to what was typed, ignoring measurement entities."""
    q, best = _key(query), None
    clean = [h for h in hits if not _skip(h.get("name") or "")]
    if len(q.split()) == 1 and len(q) <= 5 and clean:
        return clean[0]  # short abbreviation ("COPD", "ALS"): the search ranking knows better than name matching
    for h in clean:
        sim = _similarity(q, _key(h["name"]))
        score = h.get("score") or 0
        if best is None or sim > best[0] or (sim == best[0] and score > best[1]):
            best = (sim, score, h)
    if best and best[0] < 0.45:
        return clean[0] if clean else None
    return best[2] if best else None


def _strip_entity(name: str) -> str:
    return re.sub(r"[\s,-]*(symptoms?\s+)?(measurements?|severity|scores?|levels?)\s*$", "", name or "",
                  flags=re.I).strip(" -–,:")


def resolve(query: str, client) -> tuple[dict | None, list[dict]]:
    """Typed disease name -> the Open Targets disease entity that best matches it."""
    hits = opentargets.search_diseases(query, client) or []
    if not hits:
        return None, []
    pick = _best_hit(hits, query)
    if pick is None or _skip(hits[0]["name"]):
        # the search matched a measurement or a response entity: retry on the plain name
        plain = _strip_entity(hits[0]["name"])
        if plain and _key(plain) != _key(query):
            more = opentargets.search_diseases(plain, client) or []
            better = _best_hit(more, plain)
            if better:
                return better, more
    return pick or hits[0], hits


def _closest(term: str) -> str | None:
    """Spelling help: the nearest known disease name, or None."""
    import difflib
    vocab = {v.lower() for v in arabic.DISEASES_AR.values()}
    try:
        from . import triage
        vocab |= {c[2].lower() for c in triage.CONDITIONS.values()}
    except Exception:
        pass
    vocab |= {"diabetes", "asthma", "epilepsy", "migraine", "anemia", "arthritis", "psoriasis", "eczema", "depression", "schizophrenia",
              "obesity", "osteoporosis", "glaucoma", "hepatitis", "tuberculosis", "malaria", "cirrhosis", "leukemia", "lymphoma",
              "stroke", "heart failure", "cystic fibrosis", "multiple sclerosis", "lupus", "gout", "anxiety", "bipolar disorder"}
    m = difflib.get_close_matches(term.lower(), sorted(vocab), n=1, cutoff=0.72)
    return m[0] if m else None


def analyze(query: str, limit: int = 15, include_tested: bool = False, lang: str = "en") -> dict:
    """Disease name -> ranked leads. lang='ar' adds Arabic fields for database text."""
    return translate.localize(_analyze(query, limit, include_tested), lang)


def _analyze(query: str, limit: int = 15, include_tested: bool = False) -> dict:
    query = (query or "").strip()
    if len(query) < 2:
        raise NotFound("Type a disease name.")
    english = arabic.to_english(query)
    if english is None:
        raise NotFound("This Arabic name is not in the built-in list yet. Try the English name.")
    key = f"{english.lower()}|{limit}|{include_tested}"
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < config.CACHE_TTL_SECONDS:
        return hit[1]

    try:
        with httpx.Client(timeout=config.HTTP_TIMEOUT) as client:
            pick, hits = resolve(english, client)
            if pick is None:
                fix = _closest(english)
                if fix and fix.lower() != english.lower():
                    english = fix
                    pick, hits = resolve(english, client)
            if pick is None:
                raise NotFound(f'No disease found for "{english}".')
            bundle, tried = None, {pick["id"]}
            for h in [pick] + [x for x in hits if x["id"] not in tried and not _skip(x["name"])]:
                tried.add(h["id"])
                bundle = opentargets.get_disease_bundle(h["id"], client=client)
                if bundle and bundle["associatedTargets"]["rows"]:
                    break
                if len(tried) >= 3:
                    break
            if not bundle or not bundle["associatedTargets"]["rows"]:
                raise NotFound(f'No data for "{english}".')
    except OpenTargetsError:
        if hit:  # the data source is down: an older copy is better than an error page
            return {**hit[1], "stale": True}
        raise

    cands = ranking.build_candidates(bundle)
    new = [c for c in cands if not c["already_tested"]]
    pool = cands if include_tested else new
    top = pool[:limit]
    with ThreadPoolExecutor(max_workers=3) as ex:
        counts = list(ex.map(lambda c: pubmed.count_papers(c["name"], bundle["name"]), top))
    for c, n in zip(top, counts):
        c["pubmed_count"] = n
        c["pubmed_url"] = pubmed.search_url(c["name"], bundle["name"])

    result = {
        "query": query,
        "searched_as": english,
        "disease": {
            "id": bundle["id"], "name": bundle["name"], "description": bundle.get("description"),
            "url": f"https://platform.opentargets.org/disease/{bundle['id']}",
            "targets_scanned": len(bundle["associatedTargets"]["rows"]),
            "targets_total": bundle["associatedTargets"]["count"],
        },
        "alternatives": [{"id": h["id"], "name": h["name"]} for h in hits if not _skip(h["name"])][:6],
        "counts": {"candidates_total": len(cands), "new_for_disease": len(new),
                   "direction_flagged": sum(1 for c in new if c["direction"]["status"] in ("opposite", "mixed"))},
        "results": top,
        **({"caution": CAUTION_INFECTION} if any(k in bundle["name"].lower() for k in _INFECTION) else {}),
        "sources": ["Open Targets Platform", "ChEMBL (via Open Targets)", "PubMed (NCBI E-utilities)"],
        "disclaimer": {"en": DISCLAIMER_EN, "ar": DISCLAIMER_AR},
    }
    _cache[key] = (time.time(), result)
    return result


def assess(inputs, per_condition: int = 5, max_conditions: int = 3, lang: str = "en") -> dict:
    """Symptoms and vitals -> possible conditions -> repurposing leads with label checks."""
    from concurrent.futures import ThreadPoolExecutor as TPE

    from . import safety, triage

    base = triage.assess(inputs)
    conds = base["conditions"][:max_conditions]

    def run(c):
        if c["infectious"]:
            return {"skipped": True,
                    "note": {"en": "This is usually an infection or a short illness. Treatment depends on the cause and is decided by a doctor, so no repurposing leads are shown.",
                             "ar": "هذه عادة عدوى أو مرض قصير. العلاج يعتمد على السبب ويقرره الطبيب، لذلك لا تُعرض أفكار إعادة توظيف."}}
        try:
            res = analyze(c["search_term"], limit=per_condition, lang=lang)
        except (NotFound, OpenTargetsError) as e:
            return {"error": str(e)}
        res = dict(res)
        res["results"] = [dict(r) for r in res["results"]]
        with TPE(max_workers=6) as pool:
            checks = list(pool.map(
                lambda r: safety.check(r["name"], inputs.medications, inputs.allergies),
                res["results"]))
        for r, chk in zip(res["results"], checks):
            r["safety"] = chk
        return res

    with TPE(max_workers=3) as ex:
        runs = list(ex.map(run, conds))
    for c, r in zip(conds, runs):
        c["repurposing"] = r
    base["conditions"] = conds
    base["medication_checks"] = {
        "medications": list(inputs.medications),
        "allergies": list(inputs.allergies),
        "warnings": safety.check_own(inputs.medications, inputs.allergies),
    }
    base["disclaimer"] = {"en": DISCLAIMER_EN, "ar": DISCLAIMER_AR}
    base["sources"] = ["Open Targets Platform", "ChEMBL (via Open Targets)", "PubMed (NCBI E-utilities)", "openFDA drug labels"]
    return base
