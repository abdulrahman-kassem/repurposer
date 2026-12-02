"""Medication and allergy checks against real FDA drug labels (openFDA).

This is plain text matching on the official label sections "drug interactions"
and "contraindications". It finds mentions, it does not understand clinical
severity. A missing warning does not mean a combination is safe.
"""
import re

import httpx

from . import config, drugnames

OPENFDA_URL = "https://api.fda.gov/drug/label.json"
_label_cache: dict[str, dict | None] = {}


def fetch_label(drug: str, client: httpx.Client | None = None) -> dict | None:
    key = drugnames.canonical(drug).lower().replace('"', " ").replace("\\", " ").strip()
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
        a_en = drugnames.canonical(a)
        if drugnames.same_drug(a_en, drug) or a_en.lower() in drug.lower():
            out["warnings"].append({"type": "allergy", "term": a, "snippet": f"You listed {a} as an allergy and this is {drug}."})
        elif label:
            sec, snip = _find(label, a_en, ("contraindications", "warnings", "interactions"))
            if sec:
                out["warnings"].append({"type": "allergy", "term": a, "snippet": snip})
    for m in medications:
        m = m.strip()
        if len(m) < 3:
            continue
        m_en = drugnames.canonical(m)
        if drugnames.same_drug(m_en, drug) or m_en.lower() in drug.lower():
            out["warnings"].append({"type": "duplicate", "term": m, "snippet": f"You already take {m}, which is the same medicine."})
        elif label:
            sec, snip = _find(label, m_en, ("interactions", "contraindications", "warnings"))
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
    out: list[dict] = drug_pair_warnings(medications)
    for i in range(len(meds)):
        for j in range(i + 1, len(meds)):
            if drugnames.same_drug(meds[i], meds[j]):
                out.append({"type": "duplicate", "drug": meds[i], "term": meds[j],
                            "snippet": f"{meds[i]} and {meds[j]} are the same medicine. Check you are not taking both.",
                            "snippet_ar": f"{meds[i]} و{meds[j]} نفس الدواء. تأكد أنك لا تتناولهما معاً."})
    if not meds or not alls:
        return out
    for m in meds:
        label = fetch_label(m)
        for a in alls:
            a_en = drugnames.canonical(a)
            if drugnames.same_drug(a_en, m) or a_en.lower() in m.lower():
                out.append({"type": "allergy", "drug": m, "term": a,
                            "snippet": f"You listed {a} as an allergy and also take {m}."})
            elif label:
                sec, snip = _find(label, a_en, ("contraindications", "warnings", "interactions"))
                if sec:
                    kind = "contraindication" if sec == "contraindications" else "allergy" if sec == "warnings" else "interaction"
                    out.append({"type": kind, "drug": m, "term": a, "snippet": snip})
    return out


# Well-known high-risk pairs between medicines the user already takes. Curated and short on
# purpose: it catches the classic dangerous combinations, it is not a full interaction database.
_G = {
    "anticoagulant": {"warfarin", "coumadin", "rivaroxaban", "apixaban", "dabigatran", "edoxaban", "heparin", "enoxaparin", "xarelto", "eliquis"},
    "nsaid": {"ibuprofen", "aspirin", "naproxen", "diclofenac", "ketorolac", "celecoxib", "indomethacin", "meloxicam", "brufen", "voltaren", "cataflam", "ibuprofen"},
    "antiplatelet": {"aspirin", "clopidogrel", "ticagrelor", "prasugrel", "plavix"},
    "macrolide": {"clarithromycin", "erythromycin", "azithromycin"},
    "azole": {"fluconazole", "ketoconazole", "itraconazole", "voriconazole"},
    "statin": {"simvastatin", "atorvastatin", "lovastatin", "rosuvastatin"},
    "nitrate": {"nitroglycerin", "isosorbide", "glyceryl trinitrate"},
    "pde5": {"sildenafil", "tadalafil", "vardenafil", "viagra"},
    "ssri": {"fluoxetine", "sertraline", "paroxetine", "citalopram", "escitalopram", "fluvoxamine"},
    "serotonergic": {"tramadol", "linezolid", "sumatriptan", "tryptophan"},
    "maoi": {"phenelzine", "tranylcypromine", "selegiline", "moclobemide"},
    "acei_arb": {"enalapril", "lisinopril", "ramipril", "captopril", "perindopril", "losartan", "valsartan", "candesartan", "irbesartan"},
    "potassium": {"spironolactone", "eplerenone", "potassium chloride", "amiloride", "triamterene"},
    "opioid": {"morphine", "codeine", "oxycodone", "tramadol", "fentanyl", "methadone"},
    "benzo": {"diazepam", "alprazolam", "lorazepam", "clonazepam", "midazolam", "zolpidem"},
    "metformin": {"metformin", "glucophage"},
    "digoxin": {"digoxin", "lanoxin"},
    "amiodarone": {"amiodarone", "verapamil", "clarithromycin"},
    "methotrexate": {"methotrexate"},
}
_RULES = [
    ("anticoagulant", "nsaid", "Bleeding risk: blood thinners together with NSAIDs or aspirin can cause serious bleeding.", "خطر نزيف: مميعات الدم مع مسكنات NSAID أو الأسبرين قد تسبب نزيفاً خطيراً."),
    ("anticoagulant", "macrolide", "Clarithromycin, erythromycin and similar antibiotics can raise blood thinner levels and bleeding risk.", "بعض المضادات الحيوية (مثل كلاريثروميسين) ترفع مستوى مميعات الدم وخطر النزيف."),
    ("anticoagulant", "azole", "Antifungals such as fluconazole can strongly raise warfarin effect and bleeding risk.", "مضادات الفطريات (مثل فلوكونازول) ترفع تأثير الوارفارين وخطر النزيف بشدة."),
    ("anticoagulant", "ssri", "SSRIs add to bleeding risk when taken with blood thinners.", "مضادات الاكتئاب من نوع SSRI تزيد خطر النزيف مع مميعات الدم."),
    ("antiplatelet", "anticoagulant", "Two blood-thinning drugs together raise bleeding risk. Only take them together if a doctor prescribed it.", "دوائين مميعين معاً يزيدان خطر النزيف. لا تجمعهما إلا بوصفة طبيب."),
    ("nsaid", "nsaid", "Two NSAIDs (for example ibuprofen and aspirin or naproxen) together raise the risk of stomach bleeding and kidney harm without more pain relief.", "مسكنان من نوع NSAID معاً (مثل إيبوبروفين مع أسبرين) يزيدان خطر نزيف المعدة وضرر الكلى."),
    ("nitrate", "pde5", "Nitrates with sildenafil-type drugs can cause a dangerous drop in blood pressure. Do not combine.", "النيترات مع أدوية مثل سيلدينافيل قد تسبب هبوطاً خطيراً في الضغط. لا تجمعهما."),
    ("ssri", "maoi", "SSRI with an MAOI can cause serotonin syndrome, a medical emergency.", "SSRI مع MAOI قد يسبب متلازمة السيروتونين وهي حالة طارئة."),
    ("ssri", "serotonergic", "SSRIs with tramadol, linezolid or triptans can raise the risk of serotonin syndrome.", "SSRI مع ترامادول أو لينزوليد أو التريبتان يرفع خطر متلازمة السيروتونين."),
    ("statin", "macrolide", "Clarithromycin and erythromycin can raise statin levels and the risk of muscle damage.", "كلاريثروميسين وإريثروميسين يرفعان مستوى الستاتين وخطر تلف العضلات."),
    ("statin", "azole", "Azole antifungals can raise statin levels and the risk of muscle damage.", "مضادات الفطريات الأزولية ترفع مستوى الستاتين وخطر تلف العضلات."),
    ("acei_arb", "potassium", "ACE inhibitors or ARBs with potassium-sparing drugs or potassium can cause dangerously high potassium.", "الجمع بين أدوية الضغط ACE/ARB ومدرات أو أملاح البوتاسيوم قد يرفع البوتاسيوم بشكل خطير."),
    ("acei_arb", "nsaid", "NSAIDs can blunt blood pressure medicines and strain the kidneys when combined with them.", "مسكنات NSAID تضعف أدوية الضغط وتجهد الكلى عند الجمع بينهما."),
    ("opioid", "benzo", "Opioids with sedatives (benzodiazepines, zolpidem) can slow breathing dangerously.", "المسكنات الأفيونية مع المهدئات قد تبطئ التنفس بشكل خطير."),
    ("digoxin", "amiodarone", "Amiodarone, verapamil or clarithromycin can raise digoxin to toxic levels.", "أميودارون أو فيراباميل أو كلاريثروميسين قد يرفع الديجوكسين لمستوى سام."),
    ("methotrexate", "nsaid", "NSAIDs can raise methotrexate levels and toxicity.", "مسكنات NSAID قد ترفع مستوى الميثوتركسات وسميته."),
]


def _classes(name: str) -> set[str]:
    n = drugnames.canonical(name).lower()
    return {g for g, members in _G.items() if any(re.search(r"\b" + re.escape(m) + r"\b", n) for m in members)}


def drug_pair_warnings(medications: list[str]) -> list[dict]:
    """Known dangerous combinations among the medicines the user takes."""
    meds = [m.strip() for m in medications if len(m.strip()) >= 3]
    out, seen = [], set()
    for i in range(len(meds)):
        for j in range(i + 1, len(meds)):
            a, b = meds[i], meds[j]
            ca, cb = _classes(a), _classes(b)
            for g1, g2, en, ar in _RULES:
                if (g1 in ca and g2 in cb) or (g2 in ca and g1 in cb):
                    if g1 == g2 and a.lower() == b.lower():
                        continue
                    key = (frozenset((a.lower(), b.lower())), en)
                    if key in seen:
                        continue
                    seen.add(key)
                    out.append({"type": "interaction", "drug": a, "term": b, "snippet": en, "snippet_ar": ar})
    return out
