"""Turn an Open Targets disease bundle into ranked repurposing candidates.

Idea: a drug is a repurposing candidate for a disease when it hits a protein
(target) that Open Targets strongly associates with the disease, and the drug
has not already been tested for that disease. Ranking combines how strong the
target-disease association is with how far the drug got in clinical
development (a drug that is already approved is safer to try than a phase 1
compound).

The score is a transparent heuristic for sorting leads. It is not a prediction
that the drug works.
"""
import re
from collections import Counter

STAGE_WEIGHT = {
    "APPROVAL": 1.0, "PHASE_4": 1.0, "PHASE_3": 0.8, "PHASE_2_3": 0.65,
    "PHASE_2": 0.55, "PHASE_1_2": 0.4, "PHASE_1": 0.3, "EARLY_PHASE_1": 0.2,
    "PRECLINICAL": 0.1, "IND": 0.1, "UNKNOWN": 0.1,
}
STAGE_LABEL = {
    "APPROVAL": ("Approved", "معتمد"), "PHASE_4": ("Approved (phase 4)", "معتمد (مرحلة 4)"),
    "PHASE_3": ("Phase 3", "مرحلة 3"), "PHASE_2_3": ("Phase 2/3", "مرحلة 2/3"),
    "PHASE_2": ("Phase 2", "مرحلة 2"), "PHASE_1_2": ("Phase 1/2", "مرحلة 1/2"),
    "PHASE_1": ("Phase 1", "مرحلة 1"), "EARLY_PHASE_1": ("Early phase 1", "مرحلة 1 مبكرة"),
    "PRECLINICAL": ("Preclinical", "قبل سريري"), "IND": ("IND", "IND"),
    "UNKNOWN": ("Unknown", "غير معروف"),
}


def stage_weight(stage: str | None) -> float:
    return STAGE_WEIGHT.get(stage or "UNKNOWN", 0.1)


def stage_label(stage: str | None, lang: str = "en") -> str:
    en, ar = STAGE_LABEL.get(stage or "UNKNOWN", STAGE_LABEL["UNKNOWN"])
    return ar if lang == "ar" else en


ACTIVATING = {"AGONIST", "PARTIAL AGONIST", "ACTIVATOR", "POSITIVE ALLOSTERIC MODULATOR", "STIMULATOR",
              "OPENER", "INDUCER", "RELEASING AGENT", "POSITIVE MODULATOR", "RNAI ACTIVATOR"}
INHIBITING = {"INHIBITOR", "ANTAGONIST", "BLOCKER", "NEGATIVE ALLOSTERIC MODULATOR", "INVERSE AGONIST",
              "NEGATIVE MODULATOR", "DEGRADER", "DISRUPTING AGENT", "ANTISENSE INHIBITOR", "RNAI INHIBITOR",
              "SEQUESTERING AGENT", "CROSS-LINKING AGENT", "VACCINE ANTIGEN"}
# How a drug that points the wrong way is treated: the score is multiplied by this.
DIRECTION_FACTOR = {"consistent": 1.0, "unverified_inh": 0.85, "unverified_act": 0.55,
                    "unknown": 0.75, "mixed": 0.5, "opposite": 0.2}
VERB = {"ACT": ("activates", "ينشّط"), "INH": ("blocks or inhibits", "يثبّط أو يحجب")}


def action_class(action_type: str | None) -> str | None:
    """'ACT' (turns a target up), 'INH' (turns it down) or None (unclear, e.g. modulator)."""
    a = (action_type or "").upper().strip()
    if a in ACTIVATING:
        return "ACT"
    if a in INHIBITING:
        return "INH"
    return None


def _mech_rows(drug: dict) -> list[dict]:
    return ((drug or {}).get("mechanismsOfAction") or {}).get("rows") or []


def disease_direction_reference(bundle: dict) -> dict[str, dict[str, float]]:
    """For each target, how the disease's own drugs act on it.

    Drugs already approved or in trials for the disease show which way of
    changing a target helps. Example: asthma has many beta-2 agonists, so
    activating ADRB2 is the validated direction there, while for breast cancer
    the estrogen receptor is blocked, not activated.
    """
    ref: dict[str, dict[str, float]] = {}
    for row in (bundle.get("drugAndClinicalCandidates") or {}).get("rows", []):
        w = stage_weight(row.get("maxClinicalStage"))
        if w < 0.3:
            continue
        for m in _mech_rows(row.get("drug")):
            cls = action_class(m.get("actionType"))
            if not cls:
                continue
            for t in m.get("targets") or []:
                d = ref.setdefault(t["id"], {"ACT": 0.0, "INH": 0.0})
                d[cls] += w
    return ref


def judge_direction(cand_actions: dict[str, set], ref: dict, targets: list[dict]) -> dict:
    """Compare how a candidate drug acts on each linked target with the disease's own drugs."""
    edges = []
    for t in targets:
        classes = {action_class(a) for a in cand_actions.get(t["id"], set())} - {None}
        r = ref.get(t["id"])
        if not classes:
            edges.append({"symbol": t["symbol"], "status": "unknown", "drug": None, "disease": None})
            continue
        cls = "ACT" if "ACT" in classes and "INH" not in classes else "INH" if "INH" in classes and "ACT" not in classes else sorted(classes)[0]
        if not r or (r["ACT"] + r["INH"]) == 0:
            edges.append({"symbol": t["symbol"], "status": "unverified", "drug": cls, "disease": None})
            continue
        total = r["ACT"] + r["INH"]
        share = r[cls] / total  # how much of the disease's own drug activity on this target points the same way
        dom = "ACT" if r["ACT"] >= r["INH"] else "INH"
        st = "consistent" if share >= 0.6 else "mixed" if share >= 0.2 else "opposite"
        edges.append({"symbol": t["symbol"], "status": st, "drug": cls, "disease": dom})
    statuses = {e["status"] for e in edges}
    if "consistent" in statuses:
        status = "consistent"
    elif "mixed" in statuses:
        status = "mixed"
    elif "opposite" in statuses:
        status = "opposite"
    elif "unverified" in statuses:
        status = "unverified"
    else:
        status = "unknown"
    focus = next((e for e in edges if e["status"] == status and (status != "unknown")), edges[0] if edges else None)
    if status == "unverified":
        factor = DIRECTION_FACTOR["unverified_act" if focus["drug"] == "ACT" else "unverified_inh"]
    else:
        factor = DIRECTION_FACTOR[status]
    return {"status": status, "factor": factor, "edges": edges[:5], "focus": focus}


# Broad disease areas. A drug already used inside the same area as the disease is a more
# believable repurposing lead than one whose only use is somewhere unrelated, and a
# chemotherapy drug is not a sensible "lead" for a disease that is not cancer.
AREA_RULES = [
    ("infection", r"infect|bacterial|viral|hiv|hepatitis [bc]|malaria|tubercul|sepsis|pneumonia|influenza|covid|fungal|parasit|candid|herpes|zoster|meningitis|cellulitis"),
    ("oncology", r"cancer|neoplas|carcinoma|tumou?r|myeloma|leukemia|lymphoma|sarcoma|melanoma|glioblastoma|adenocarcinoma|metasta|myelodysplastic|polycyth"),
    ("immune", r"arthritis|lupus|psorias|crohn|colitis|autoimmun|rheumat|spondyl|scleroderma|myasthenia|vasculitis|sjogren|uveitis|dermatomyositis|transplant|rejection|graft"),
    ("neuro", r"depress|schizo|bipolar|anxiety|epilep|seizure|migraine|parkinson|alzheimer|dementia|sclerosis|neuropath|insomnia|psychosis|autism|adhd|obsessive|huntington|motor neuron|stroke|pain|headache|neuralgia|restless|vertigo|narcolep"),
    ("cardio", r"hypertens|heart|cardiac|angina|arrhythm|atrial|coronary|atheroscler|thrombo|venous|arter|hyperlipid|dyslipid|cholesterol"),
    ("respiratory", r"asthma|copd|pulmonary|respiratory|bronch|emphysema|cystic fibrosis|apnoea|apnea|rhinitis|sinusitis|influenza|\bflu\b|common cold|pharyng|tonsill"),
    ("endocrine", r"diabet|obes|thyroid|adrenal|pituitary|metabolic|osteoporos|gout|hyperuric|menopaus|polycystic|fertility|hypogonad|hypercholesterol"),
    ("gi", r"hepat|liver|cirrhos|pancreat|gastr|reflux|ulcer|bowel|constipation|diarrh|ileus|coeliac|celiac|gallstone|cholelith"),
    ("renal", r"renal|kidney|nephro|bladder|prostat|urinary|incontin|erectile"),
    ("eye", r"retina|glaucoma|macular|conjunctiv|keratitis|ocular|dry eye|uveitis"),
    ("skin", r"skin|acne|alopecia|urticaria|actinic|dermatitis|eczema|vitiligo|prurit|wart"),
    ("heme", r"anemia|anaemia|thalassem|hemophilia|haemophilia|sickle|bleeding|coagul|platelet|neutropen"),
]
_AREA = [(area, re.compile(pat)) for area, pat in AREA_RULES]

# Drugs used around a procedure (numbing, sedation, imaging, bowel prep) rather than as
# ongoing treatment. They match on mechanism but are not sensible long-term leads.
PROCEDURE_ONLY = {
    "articaine", "benoxinate", "bupivacaine", "chloroprocaine", "cinchocaine", "dyclonine", "lidocaine",
    "mepivacaine", "oxybuprocaine", "prilocaine", "procaine", "proparacaine", "pramoxine", "ropivacaine",
    "tetracaine", "benzocaine", "levobupivacaine", "butamben", "cocaine",
    "desflurane", "enflurane", "halothane", "isoflurane", "sevoflurane", "nitrous oxide", "xenon",
    "propofol", "etomidate", "thiopental", "thiopentone", "methohexital", "fospropofol", "alfaxalone",
    "atracurium", "cisatracurium", "doxacurium", "mivacurium", "pancuronium", "pipecuronium",
    "rocuronium", "vecuronium", "succinylcholine", "suxamethonium", "gantacurium",
    "iohexol", "iopamidol", "iopromide", "ioversol", "iodixanol", "iotrolan", "iothalamate", "ioxaglate",
    "gadobutrol", "gadoterate", "gadopentetate", "gadoteridol", "gadoxetate", "barium sulfate",
    "polyethylene glycol", "sodium picosulfate", "sodium phosphate", "bisacodyl",
    "technetium tc-99m", "fludeoxyglucose f-18", "iodine i-131", "lutetium lu-177",
}


# Approved once, then pulled from the market. The databases still carry them at APPROVAL
# stage, so they surface as leads; no doctor would accept a withdrawn drug as a lead.
WITHDRAWN = {
    "cerivastatin", "rofecoxib", "valdecoxib", "troglitazone", "sibutramine", "fenfluramine",
    "dexfenfluramine", "phenylpropanolamine", "cisapride", "terfenadine", "astemizole",
    "propoxyphene", "trovafloxacin", "grepafloxacin", "benoxaprofen", "zomepirac", "practolol",
    "pemoline", "nefazodone",
}

# Inhaled and topical products. They are real medicines, but for a disease in another area
# they are only a shared-target coincidence (inhaled steroids for tuberculosis).
TOPICAL_ONLY = {
    "beclomethasone", "ciclesonide", "fluticasone", "flunisolide", "mometasone",
    "triamcinolone acetonide", "fluocinolone acetonide", "amcinonide", "betamethasone benzoate",
    "betamethasone dipropionate", "betamethasone valerate", "clobetasol", "halobetasol",
    "desonide", "desoximetasone", "diflorasone", "halcinonide", "prednicarbate",
    "naphazoline", "oxymetazoline", "xylometazoline", "tetrahydrozoline", "pemirolast",
    "ketotifen", "cromolyn", "nedocromil",
}
TOPICAL_AREAS = {"skin", "respiratory", "eye"}

# Nose and eye decongestants. They sit in the respiratory area, so the area rule above does
# not catch them for asthma; they are still not a treatment for a lung disease.
NASAL_TOPICAL = {"naphazoline", "oxymetazoline", "xylometazoline", "tetrahydrozoline"}
NASAL_DISEASE = re.compile(r"rhinitis|sinus|nasal|congestion|common cold|allerg|conjunctiv", re.I)

# Things that are not repurposing candidates in any useful sense.
SUBSTANCE_ONLY = {
    "caffeine", "ethanol", "alcohol", "oxygen", "sodium chloride", "dextrose", "glucose",
    "water", "purified water", "glycerin", "glycerol", "menthol", "camphor", "talc",
    "hydrogen peroxide", "povidone-iodine", "iodine", "coal tar",
}


def therapeutic_area(name: str | None) -> str | None:
    low = (name or "").lower()
    for area, rx in _AREA:
        if rx.search(low):
            return area
    return None


def _area_factors(name: str, indications: list[str], disease_area: str | None,
                  disease_name: str | None = None) -> tuple[float, list[str]]:
    """Small, explainable adjustment for where the drug is already used."""
    factor, notes = 1.0, []
    counts = Counter(a for a in (therapeutic_area(x) for x in indications) if a)
    base = base_name(name or "").strip().lower()
    if base in PROCEDURE_ONLY:
        factor *= 0.3
        notes.append("procedure")
    if base in WITHDRAWN:
        factor *= 0.25
        notes.append("withdrawn")
    if base in SUBSTANCE_ONLY:
        factor *= 0.35
        notes.append("substance")
    if base in TOPICAL_ONLY and disease_area not in TOPICAL_AREAS:
        factor *= 0.5
        notes.append("topical")
    if base in NASAL_TOPICAL and not NASAL_DISEASE.search(disease_name or ""):
        factor *= 0.5
        notes.append("topical")
    if disease_area and counts:
        top_area = counts.most_common(1)[0][0]
        if top_area == disease_area:
            factor *= 1.12
        elif disease_area in counts:
            pass  # used in this area too, but mostly somewhere else: leave the score alone
        else:
            factor *= 0.82
            notes.append("other_area")
        if disease_area != "oncology" and top_area == "oncology":
            factor *= 0.45
            notes.append("cancer_drug")
    return factor, notes


def _clean_name(name: str) -> str:
    return name.title() if name.isupper() else name


def build_candidates(bundle: dict) -> list[dict]:
    disease_name = bundle["name"]
    tested = {}
    for row in (bundle.get("drugAndClinicalCandidates") or {}).get("rows", []):
        tested[row["drug"]["id"]] = row["maxClinicalStage"]

    own_ids = set(bundle.get("descendants") or []) | {bundle["id"]}
    ancestor_ids = set(bundle.get("ancestors") or [])
    name_l = disease_name.lower()
    drugs: dict[str, dict] = {}
    for trow in bundle["associatedTargets"]["rows"]:
        t = trow["target"]
        for c in (t.get("drugAndClinicalCandidates") or {}).get("rows", []):
            d = c["drug"]
            entry = drugs.setdefault(d["id"], {
                "drug_id": d["id"],
                "name": _clean_name(d["name"]),
                "drug_type": d.get("drugType"),
                "max_stage": d.get("maximumClinicalStage") or c.get("maxClinicalStage"),
                "mechanisms": [m["mechanismOfAction"] for m in d["mechanismsOfAction"]["rows"]],
                "targets": {},
                "other_indications": [],
                "indication_names": [],
                "tested_here": False,
                "tested_broader": None,
                "indication_here": False,
                "actions": {},
            })
            rows_m = _mech_rows(d)
            for m in rows_m:
                tids = [x["id"] for x in (m.get("targets") or [])] or [t["id"]]
                if t["id"] in tids:
                    entry["actions"].setdefault(t["id"], set()).add(m.get("actionType"))
            entry["targets"][t["id"]] = {
                "id": t["id"], "symbol": t["approvedSymbol"], "name": t["approvedName"],
                "association": round(trow["score"], 3),
                "url": f"https://platform.opentargets.org/evidence/{t['id']}/{bundle['id']}",
            }
            for dis in c.get("diseases") or []:
                dd = dis.get("disease")
                if not dd:
                    continue
                if dd["id"] in own_ids:
                    entry["tested_here"] = True
                elif dd["id"] in ancestor_ids and dd["name"].lower() in name_l:
                    entry["tested_broader"] = dd["name"]  # e.g. "diabetes mellitus" for "type 2 diabetes mellitus"
                if dd["name"] not in entry["other_indications"]:
                    entry["other_indications"].append(dd["name"])
            # The drug's own indication list (ChEMBL indications via Open Targets) is the
            # reliable record of what it is actually approved or trialled for. The per-target
            # clinical-candidate rows above are often empty for approved drugs.
            for irow in (d.get("indications") or {}).get("rows", []):
                dd = irow.get("disease") or {}
                if not dd:
                    continue
                if dd["id"] in own_ids:
                    entry["indication_here"] = True
                elif dd["id"] in ancestor_ids and dd["name"].lower() in name_l:
                    entry["tested_broader"] = dd["name"]
                if dd["name"] not in entry["indication_names"]:
                    entry["indication_names"].append(dd["name"])

    ref = disease_direction_reference(bundle)
    disease_area = therapeutic_area(disease_name)
    out = []
    for e in drugs.values():
        targets = sorted(e["targets"].values(), key=lambda x: -x["association"])
        best = targets[0]["association"]
        # strongest linked target, with a small bonus (max +20%) for each extra independent target
        assoc = best if len(targets) == 1 else min(1.0, best * (1 + 0.1 * min(len(targets) - 1, 2)))
        w = stage_weight(e["max_stage"])
        direction = judge_direction(e["actions"], ref, targets)
        already = (e["drug_id"] in tested or e["tested_here"] or e["indication_here"]
                   or bool(e["tested_broader"]))
        indications = list(e["other_indications"])
        for n in e["indication_names"]:
            if n not in indications:
                indications.append(n)
        area_factor, class_notes = _area_factors(e["name"], indications, disease_area, disease_name)
        out.append({
            "drug_id": e["drug_id"],
            "name": e["name"],
            "drug_type": e["drug_type"],
            "max_stage": e["max_stage"],
            "stage_label": {"en": stage_label(e["max_stage"]), "ar": stage_label(e["max_stage"], "ar")},
            "mechanisms": e["mechanisms"][:3],
            "targets": targets[:5],
            "other_indications": indications[:6],
            "has_indication_data": bool(indications),
            "already_tested": already,
            "tested_stage": tested.get(e["drug_id"]),
            "tested_broader": e["tested_broader"],
            "direction": direction,
            "class_notes": class_notes,
            "score": round(min(1.0, assoc * w * direction["factor"] * area_factor), 3),
            "association": round(assoc, 3),
            "evidence": "strong" if best >= 0.75 else "moderate" if best >= 0.5 else "weak",
            "chembl_url": f"https://www.ebi.ac.uk/chembl/compound_report_card/{e['drug_id']}/",
            "opentargets_url": f"https://platform.opentargets.org/drug/{e['drug_id']}",
            "disease_name": disease_name,
        })
    # Drugs with no recorded indication at all are only a target-level signal, so they sort
    # below equally scored drugs that we know something about.
    out = _merge_salts(out)
    out.sort(key=lambda x: (-x["score"], not x["has_indication_data"], x["name"]))
    out = _diversify(out)
    for c in out:
        c["reason"] = explain(c)
    return out


SALT_WORDS = {
    "anhydrous", "hydrochloride", "dihydrochloride", "sodium", "calcium", "acetate", "maleate",
    "mesylate", "sulfate", "sulphate", "tartrate", "citrate", "phosphate", "besylate", "tosylate",
    "fumarate", "succinate", "potassium", "hydrate", "monohydrate", "dihydrate", "bromide",
    "disodium", "hyclate", "dipropionate", "valerate", "succinate", "lactate", "nitrate", "tromethamine", "hydrobromide", "magnesium", "mesilate", "trihydrate", "hemihydrate",
}


SALT_ENDINGS = ("ylate", "phosphate", "hydrate", "hydrochloride", "hydrobromide", "sulfate",
                "sulphate", "citrate", "tartrate", "fumarate", "succinate", "maleate", "acetate",
                "nitrate", "bromide", "chloride", "sodium", "potassium", "calcium", "magnesium")


def _is_salt(word: str) -> bool:
    w = word.lower()
    return w in SALT_WORDS or (len(w) > 5 and w.endswith(SALT_ENDINGS))


def base_name(name: str) -> str:
    words = name.split()
    while len(words) > 1 and _is_salt(words[-1]):
        words.pop()
    return " ".join(words)


def _merge_salts(sorted_cands: list[dict]) -> list[dict]:
    """Salt forms of one drug (e.g. 'X Anhydrous') collapse into the best-scoring entry."""
    seen: dict[str, dict] = {}
    for c in sorted_cands:
        key = base_name(c["name"]).lower()
        if key in seen:
            kept = seen[key]
            kept.setdefault("also_listed_as", []).append(c["name"])
            kept["already_tested"] = kept["already_tested"] or c["already_tested"]
            # salt forms share the same caution, and the group is only as good as its worst form
            kept["class_notes"] = sorted(set(kept.get("class_notes") or []) | set(c.get("class_notes") or []))
            kept["score"] = max(kept["score"], c["score"])
            continue
        c["name"] = base_name(c["name"])
        seen[key] = c
    return list(seen.values())


def _diversify(cands: list[dict], max_per_mech: int = 2) -> list[dict]:
    """Keep the top of the list from filling up with one mechanism.

    Without this, five inhaled steroids or four phosphodiesterase inhibitors can take the
    first five places, which reads as one lead repeated rather than five options.
    """
    seen: Counter = Counter()
    kept, pushed = [], []
    for c in cands:
        key = ((c["mechanisms"][0] if c["mechanisms"] else "") or c["drug_id"]).lower()
        if seen[key] >= max_per_mech:
            pushed.append(c)
            continue
        seen[key] += 1
        kept.append(c)
    return kept + pushed


def explain(c: dict) -> dict:
    t = c["targets"][0]
    mech = c["mechanisms"][0] if c["mechanisms"] else None
    extra = len(c["targets"]) - 1
    stage_en, stage_ar = c["stage_label"]["en"], c["stage_label"]["ar"]
    known = bool(c.get("other_indications"))
    en = f"{c['name']} is {stage_en.lower()}" + (" for other conditions" if known else "")
    en += f" ({mech[0].lower() + mech[1:]})" if mech else ""
    en += (f". It acts on {t['symbol']}, which Open Targets links to {c['disease_name']} "
           f"with an association score of {t['association']:.2f} out of 1")
    en += f", plus {extra} other linked target{'s' if extra > 1 else ''}." if extra > 0 else "."
    if c["already_tested"]:
        en += (f" It has already been studied for {c['tested_broader']}, a broader form of this disease."
               if c.get("tested_broader") and not c["tested_stage"]
               else " It is already approved or in trials for this disease.")
    elif known:
        en += " Open Targets has no clinical record of it for this disease, so it is a repurposing lead."
    else:
        en += (" Open Targets records no indication for it at all, so this is only a target-level "
               "signal, not a repurposing lead.")
    ar = f"{c['name']} في مرحلة ({stage_ar})" + (" لأمراض أخرى" if known else "")
    ar += f" ({mech})" if mech else ""
    ar += (f". يعمل على البروتين {t['symbol']} الذي ترتبط به الحالة ({c['disease_name']}) "
           f"في Open Targets بدرجة {t['association']:.2f} من 1")
    ar += f"، إضافة إلى {extra} بروتين آخر مرتبط." if extra > 0 else "."
    if c["already_tested"]:
        ar += (f" سبق دراسته لـ {c['tested_broader']}، وهو شكل أعم من هذا المرض."
               if c.get("tested_broader") and not c["tested_stage"]
               else " له سجل اعتماد أو تجربة سريرية لهذا المرض.")
    elif known:
        ar += " لا يوجد له سجل سريري لهذا المرض في Open Targets، فهو فرصة لإعادة التوظيف."
    else:
        ar += (" لا تُسجّل Open Targets أي دواعٍ استعمال له، لذلك هذه إشارة على مستوى الهدف فقط، "
               "وليست فرصة إعادة توظيف.")
    dn = c.get("direction") or {}
    f = dn.get("focus")
    if f and dn.get("status") == "opposite":
        en += (f" Caution: it {VERB[f['drug']][0]} {f['symbol']}, but the drugs already used for this disease "
               f"{VERB[f['disease']][0]} it. The direction looks wrong, so it is ranked lower.")
        ar += (f" تنبيه: هو {VERB[f['drug']][1]} {f['symbol']}، بينما الأدوية المستخدمة فعلاً لهذا المرض "
               f"{VERB[f['disease']][1]} نفس الهدف. الاتجاه يبدو عكسياً، لذلك رُتّب أقل.")
    elif f and dn.get("status") == "consistent":
        en += f" Its direction matches: it {VERB[f['drug']][0]} {f['symbol']}, as drugs already used for this disease do."
        ar += f" اتجاه تأثيره متوافق: هو {VERB[f['drug']][1]} {f['symbol']} مثل الأدوية المستخدمة فعلاً لهذا المرض."
    elif f and dn.get("status") == "mixed":
        en += (f" Direction is mixed: it {VERB[f['drug']][0]} {f['symbol']}, and drugs used for this disease "
               "act on that target both ways, so it is ranked lower.")
        ar += (f" الاتجاه مختلط: هو {VERB[f['drug']][1]} {f['symbol']}، والأدوية المستخدمة لهذا المرض "
               "تؤثر على هذا الهدف في الاتجاهين، لذلك رُتّب أقل.")
    elif f and dn.get("status") == "unverified":
        en += (f" Direction not confirmed: it {VERB[f['drug']][0]} {f['symbol']}, and no drug used for this disease "
               "shows which way helps.")
        ar += (f" الاتجاه غير مؤكد: هو {VERB[f['drug']][1]} {f['symbol']}، ولا يوجد دواء مستخدم لهذا المرض "
               "يبيّن أي اتجاه ينفع.")
    return {"en": en, "ar": ar}
