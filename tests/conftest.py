import pytest

from repurposer import service


@pytest.fixture(autouse=True)
def clear_cache():
    service._cache.clear()
    yield


def make_bundle():
    def target(tid, sym, score, drugs):
        return {"score": score, "target": {"id": tid, "approvedSymbol": sym, "approvedName": sym + " protein",
                "drugAndClinicalCandidates": {"count": len(drugs), "rows": drugs}}}

    def cand(did, name, stage, diseases, moa="X inhibitor", indications=()):
        return {"maxClinicalStage": stage, "drug": {"id": did, "name": name, "drugType": "Small molecule",
                "maximumClinicalStage": stage, "mechanismsOfAction": {"rows": [{"mechanismOfAction": moa, "actionType": "INHIBITOR"}]},
                "indications": {"rows": [{"disease": {"id": i, "name": n}} for i, n in indications]}},
                "diseases": [{"disease": {"id": i, "name": n}} for i, n in diseases]}

    return {
        "id": "MONDO_1", "name": "test disease", "description": "A test disease.",
        "ancestors": ["MONDO_0"], "descendants": ["MONDO_2"],
        "drugAndClinicalCandidates": {"count": 1, "rows": [{"maxClinicalStage": "PHASE_2", "drug": {"id": "CHEMBL3", "name": "TESTED"}}]},
        "associatedTargets": {"count": 3, "rows": [
            target("ENSG1", "AAA", 0.9, [cand("CHEMBL1", "ALPHADRUG HYDROCHLORIDE", "APPROVAL", [("D1", "asthma")]),
                                         cand("CHEMBL2", "ALPHADRUG", "PHASE_1", [("D1", "asthma")]),
                                         cand("CHEMBL3", "TESTED", "PHASE_2", [("MONDO_1", "test disease")]),
                                         cand("CHEMBL6", "INDICATED", "APPROVAL", [], indications=[("MONDO_1", "test disease")]),
                                         cand("CHEMBL7", "NOIND", "APPROVAL", [])]),
            target("ENSG2", "BBB", 0.6, [cand("CHEMBL1", "ALPHADRUG HYDROCHLORIDE", "APPROVAL", [("D1", "asthma")]),
                                         cand("CHEMBL4", "SUBTYPE DRUG", "PHASE_3", [("MONDO_2", "test subtype")]),
                                         cand("CHEMBL5", "EARLY", "PHASE_1", [("D9", "gout")])]),
            target("ENSG3", "CCC", 0.2, []),
        ]},
    }
