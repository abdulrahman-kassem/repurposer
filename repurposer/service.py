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
            hits = opentargets.search_diseases(english, client)
            if not hits:
                fix = _closest(english)
                if fix and fix.lower() != english.lower():
                    english = fix
                    hits = opentargets.search_diseases(english, client)
            if not hits:
                raise NotFound(f'No disease found for "{english}".')
            bundle = None
            for h in hits[:3]:
                bundle = opentargets.get_disease_bundle(h["id"], client=client)
                if bundle and bundle["associatedTargets"]["rows"]:
                    break
            if not bundle:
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
        "alternatives": [{"id": h["id"], "name": h["name"]} for h in hits[:6]],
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
