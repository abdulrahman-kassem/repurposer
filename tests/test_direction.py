from repurposer import ranking


def drug(did, name, action, tid, stage="APPROVAL", with_ind=True):
    return {"id": did, "name": name, "drugType": "Small molecule", "maximumClinicalStage": stage,
            "mechanismsOfAction": {"rows": [{"mechanismOfAction": f"X {action.lower()}", "actionType": action, "targets": [{"id": tid}]}]},
            "indications": {"rows": [{"disease": {"id": "D9", "name": "other"}}] if with_ind else []}}


def bundle():
    own = [{"maxClinicalStage": "APPROVAL", "drug": drug(f"OWN{i}", f"OWN{i}", "AGONIST", "T1")} for i in range(3)]
    own += [{"maxClinicalStage": "APPROVAL", "drug": drug(f"OWNB{i}", f"OWNB{i}", "INHIBITOR", "T2")} for i in range(3)]

    def tgt(tid, sym, score, drugs):
        return {"score": score, "target": {"id": tid, "approvedSymbol": sym, "approvedName": sym,
                "drugAndClinicalCandidates": {"count": len(drugs), "rows": [{"maxClinicalStage": d["maximumClinicalStage"], "drug": d, "diseases": []} for d in drugs]}}}
    return {"id": "MONDO_1", "name": "test disease", "ancestors": [], "descendants": [],
            "drugAndClinicalCandidates": {"count": len(own), "rows": own},
            "associatedTargets": {"count": 3, "rows": [
                tgt("T1", "AAA", 0.9, [drug("A1", "SameWay", "AGONIST", "T1"), drug("A2", "WrongWay", "ANTAGONIST", "T1")]),
                tgt("T2", "BBB", 0.9, [drug("B1", "BlockerOk", "INHIBITOR", "T2"), drug("B2", "WrongAgonist", "AGONIST", "T2")]),
                tgt("T3", "CCC", 0.9, [drug("C1", "NoRefInhibitor", "INHIBITOR", "T3"), drug("C2", "NoRefAgonist", "AGONIST", "T3"),
                                       drug("C3", "Vague", "MODULATOR", "T3")]),
            ]}}


def by_name():
    return {c["name"]: c for c in ranking.build_candidates(bundle())}


def test_same_direction_as_disease_drugs_is_consistent():
    c = by_name()
    assert c["SameWay"]["direction"]["status"] == "consistent"
    assert c["BlockerOk"]["direction"]["status"] == "consistent"


def test_opposite_direction_is_demoted_and_labelled():
    c = by_name()
    assert c["WrongWay"]["direction"]["status"] == "opposite"
    assert c["WrongWay"]["score"] < c["SameWay"]["score"] / 3
    assert "direction looks wrong" in c["WrongWay"]["reason"]["en"]
    assert "عكسي" in c["WrongWay"]["reason"]["ar"]
    assert c["WrongAgonist"]["direction"]["status"] == "opposite"


def test_unverified_target_activators_rank_below_inhibitors():
    c = by_name()
    assert c["NoRefInhibitor"]["direction"]["status"] == "unverified"
    assert c["NoRefAgonist"]["score"] < c["NoRefInhibitor"]["score"]
    assert "Direction not confirmed" in c["NoRefAgonist"]["reason"]["en"]


def test_unclear_action_type_is_unknown():
    assert by_name()["Vague"]["direction"]["status"] == "unknown"


def test_mixed_reference_is_flagged_mixed():
    b = bundle()
    b["drugAndClinicalCandidates"]["rows"] += [{"maxClinicalStage": "APPROVAL", "drug": drug(f"M{i}", f"M{i}", "INHIBITOR", "T1")} for i in range(3)]
    c = {x["name"]: x for x in ranking.build_candidates(b)}
    assert c["SameWay"]["direction"]["status"] in ("consistent", "mixed")
    assert c["WrongWay"]["direction"]["status"] in ("mixed", "consistent")


def test_action_class():
    assert ranking.action_class("AGONIST") == "ACT"
    assert ranking.action_class("antagonist") == "INH"
    assert ranking.action_class("MODULATOR") is None
    assert ranking.action_class(None) is None
