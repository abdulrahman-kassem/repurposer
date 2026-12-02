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
            })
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

    out = []
    for e in drugs.values():
        targets = sorted(e["targets"].values(), key=lambda x: -x["association"])
        best = targets[0]["association"]
        # strongest linked target, with a small bonus (max +20%) for each extra independent target
        assoc = best if len(targets) == 1 else min(1.0, best * (1 + 0.1 * min(len(targets) - 1, 2)))
        w = stage_weight(e["max_stage"])
        already = (e["drug_id"] in tested or e["tested_here"] or e["indication_here"]
                   or bool(e["tested_broader"]))
        indications = list(e["other_indications"])
        for n in e["indication_names"]:
            if n not in indications:
                indications.append(n)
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
            "score": round(assoc * w, 3),
            "association": round(assoc, 3),
            "evidence": "strong" if best >= 0.75 else "moderate" if best >= 0.5 else "weak",
            "chembl_url": f"https://www.ebi.ac.uk/chembl/compound_report_card/{e['drug_id']}/",
            "opentargets_url": f"https://platform.opentargets.org/drug/{e['drug_id']}",
            "disease_name": disease_name,
        })
    # Drugs with no recorded indication at all are only a target-level signal, so they sort
    # below equally scored drugs that we know something about.
    out.sort(key=lambda x: (-x["score"], not x["has_indication_data"], x["name"]))
    out = _merge_salts(out)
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
            seen[key].setdefault("also_listed_as", []).append(c["name"])
            seen[key]["already_tested"] = seen[key]["already_tested"] or c["already_tested"]
            continue
        c["name"] = base_name(c["name"])
        seen[key] = c
    return list(seen.values())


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
    return {"en": en, "ar": ar}
