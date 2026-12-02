"""Tests for the third QA round: name resolution, ranking sanity, triage gaps, drug names."""
import pytest

from repurposer import drugnames, ranking, safety, service, translate, triage


# ---- disease name resolution -------------------------------------------------

def _hits(*pairs):
    return [{"id": i, "name": n, "score": s} for i, n, s in pairs]


def test_resolution_skips_measurement_entities(monkeypatch):
    monkeypatch.setattr(service.opentargets, "search_diseases", lambda term, c=None: _hits(
        ("EFO_1", "multiple sclerosis symptom measurement", 4110),
        ("MONDO_1", "chronic progressive multiple sclerosis", 784)))
    pick, _ = service.resolve("multiple sclerosis", None)
    assert pick["id"] == "MONDO_1"


def test_resolution_prefers_the_disease_over_a_qualified_variant(monkeypatch):
    monkeypatch.setattr(service.opentargets, "search_diseases", lambda term, c=None: _hits(
        ("MONDO_1", "long COVID-19", 505),
        ("EFO_2", "response to COVID-19 vaccine", 474),
        ("MONDO_2", "COVID-19", 398)))
    pick, _ = service.resolve("covid", None)
    assert pick["name"] == "COVID-19"


def test_resolution_trusts_search_ranking_for_abbreviations(monkeypatch):
    monkeypatch.setattr(service.opentargets, "search_diseases", lambda term, c=None: _hits(
        ("MONDO_1", "chronic obstructive pulmonary disease", 3409),
        ("MONDO_2", "COPD, severe early onset", 1020)))
    pick, _ = service.resolve("COPD", None)
    assert pick["name"] == "chronic obstructive pulmonary disease"


def test_resolution_retries_on_the_plain_name_when_only_a_measurement_matches(monkeypatch):
    calls = []

    def fake(term, c=None):
        calls.append(term)
        if term == "MS":
            return _hits(("EFO_1", "multiple sclerosis symptom measurement", 4110),
                         ("MONDO_9", "myeloid sarcoma", 300))
        return _hits(("MONDO_1", "chronic progressive multiple sclerosis", 784),
                     ("MONDO_2", "relapsing-remitting multiple sclerosis", 708))
    monkeypatch.setattr(service.opentargets, "search_diseases", fake)
    pick, _ = service.resolve("MS", None)
    assert pick["name"] == "chronic progressive multiple sclerosis"
    assert calls == ["MS", "multiple sclerosis"]


# ---- ranking sanity ----------------------------------------------------------

def test_cancer_drug_is_ranked_down_for_a_disease_that_is_not_cancer():
    assert ranking.therapeutic_area("amyotrophic lateral sclerosis") == "neuro"
    factor, notes = ranking._area_factors("Docetaxel", ["prostate neoplasm", "breast neoplasm"], "neuro")
    assert "cancer_drug" in notes and factor < 0.4


def test_drug_used_in_the_same_area_gets_a_small_bonus():
    factor, notes = ranking._area_factors("Filgotinib", ["rheumatoid arthritis", "ulcerative colitis"], "immune")
    assert factor > 1.0 and notes == []


def test_procedure_drugs_are_ranked_down_even_as_a_salt():
    assert ranking._area_factors("Articaine Hydrochloride", ["Pain"], "neuro")[1] == ["procedure"]
    assert ranking._area_factors("Propofol", [], "neuro")[1] == ["procedure"]


def test_ketamine_is_not_treated_as_a_procedure_drug():
    assert ranking._area_factors("Ketamine", [], "neuro")[1] == []


def test_score_never_exceeds_one():
    from .conftest import make_bundle
    for c in ranking.build_candidates(make_bundle()):
        assert 0 <= c["score"] <= 1


# ---- triage gaps -------------------------------------------------------------

def _codes(inp):
    return [f["code"] for f in triage.assess(inp)["flags"]]


def test_pregnancy_high_bp_is_urgent_and_names_preeclampsia():
    r = triage.assess(triage.Inputs(age=30, sex="female", pregnant=True, systolic=150, diastolic=95))
    assert r["urgency"] == "urgent" and "bp_pregnancy" in [f["code"] for f in r["flags"]]
    assert r["conditions"][0]["id"] == "preeclampsia"
    assert r["pregnancy_note"] is True


def test_preeclampsia_is_never_suggested_outside_pregnancy():
    r = triage.assess(triage.Inputs(age=30, systolic=150, diastolic=95))
    assert all(c["id"] != "preeclampsia" for c in r["conditions"])


def test_child_heart_rate_and_breathing_use_child_ranges():
    r = triage.assess(triage.Inputs(age=3, heart_rate=150, resp_rate=40))
    assert r["urgency"] == "urgent"
    assert {"fast_hr_child", "fast_rr_child"} <= set(_codes(triage.Inputs(age=3, heart_rate=150, resp_rate=40)))


def test_same_reading_is_fine_for_an_adult():
    assert triage.assess(triage.Inputs(age=30, heart_rate=95, resp_rate=18))["urgency"] == "routine"


def test_fever_in_an_older_adult_is_same_day():
    assert "elderly_fever" in _codes(triage.Inputs(age=82, temperature_c=38.2))


def test_very_high_blood_pressure_is_an_emergency():
    assert triage.assess(triage.Inputs(age=45, systolic=250, diastolic=150))["urgency"] == "emergency"


def test_stiff_neck_with_fever_is_an_emergency():
    r = triage.assess(triage.Inputs(age=30, symptoms=["neck_stiffness", "fever", "headache"]))
    assert r["urgency"] == "emergency"


def test_new_conditions_are_reachable():
    r = triage.assess(triage.Inputs(age=40, symptoms=["flank_pain", "blood_in_urine", "painful_urination"]))
    assert r["conditions"][0]["id"] == "kidney_stone"


# ---- drug names --------------------------------------------------------------

def test_brand_and_arabic_names_map_to_generics():
    assert drugnames.canonical("Coumadin") == "warfarin"
    assert drugnames.canonical("Glucophage 500mg") == "metformin"
    assert drugnames.canonical("وارفارين") == "warfarin"
    assert drugnames.canonical("أسبرين") == "aspirin"
    assert drugnames.same_drug("Coumadin", "warfarin")


def test_two_names_for_the_same_drug_are_flagged(monkeypatch):
    monkeypatch.setattr(safety, "fetch_label", lambda d, client=None: None)
    warnings = safety.check_own(["warfarin", "Coumadin"], [])
    assert any(w["type"] == "duplicate" for w in warnings)


def test_arabic_medicines_get_pair_warnings(monkeypatch):
    monkeypatch.setattr(safety, "fetch_label", lambda d, client=None: None)
    warnings = safety.check_own(["وارفارين", "إيبوبروفين"], [])
    assert warnings and all(w["type"] == "interaction" for w in warnings)


# ---- Arabic mechanism text ---------------------------------------------------

def test_antagonist_is_not_translated_as_agonist():
    assert translate.moa_to_arabic("Glutamate [NMDA] receptor antagonist") == "مضاد Glutamate [NMDA] receptor"
    assert translate.moa_to_arabic("D2-like dopamine receptor agonist") == "منبّه D2-like dopamine receptor"


# ---- pregnancy input through the API -----------------------------------------

def test_api_accepts_pregnancy(monkeypatch):
    from fastapi.testclient import TestClient
    from repurposer import api
    monkeypatch.setattr(service, "analyze", lambda *a, **k: {"results": []})
    c = TestClient(api.app)
    r = c.post("/api/assess", json={"age": 30, "sex": "female", "pregnant": True, "systolic": 150, "diastolic": 95})
    assert r.status_code == 200 and r.json()["pregnancy_note"] is True


# ---- share links carry the disease into the preview tags --------------------

def _share_client():
    from fastapi.testclient import TestClient
    from repurposer import api
    return TestClient(api.app)


def test_share_link_preview_names_the_disease():
    html = _share_client().get("/", params={"q": "asthma"}).text
    assert 'og:title" content="Repurposer: existing drugs that could help asthma"' in html
    assert "?q=asthma" in html


def test_share_link_preview_in_arabic():
    html = _share_client().get("/", params={"q": "الربو", "lang": "ar"}).text
    assert "الربو" in html and "lang=ar" in html


def test_share_link_preview_escapes_the_query():
    html = _share_client().get("/", params={"q": '"><script>alert(1)</script>'}).text
    assert "<script>alert(1)</script>" not in html


def test_plain_home_page_keeps_the_generic_preview():
    html = _share_client().get("/").text
    assert 'og:title" content="Repurposer: find existing drugs for new diseases"' in html
