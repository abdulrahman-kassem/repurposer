from repurposer import safety


def test_interaction_and_allergy_matching(monkeypatch):
    label = {"interactions": "Avoid use with warfarin because bleeding risk rises.",
             "contraindications": "Do not use in patients allergic to penicillin.", "set_id": "abc"}
    monkeypatch.setattr(safety, "fetch_label", lambda drug, client=None: label)
    r = safety.check("Exampledrug", ["Warfarin", "metformin"], ["penicillin"])
    types = {(w["type"], w["term"]) for w in r["warnings"]}
    assert ("interaction", "Warfarin") in types and ("allergy", "penicillin") in types
    assert all(w["term"] != "metformin" for w in r["warnings"])


def test_allergy_to_the_drug_itself_and_duplicates(monkeypatch):
    monkeypatch.setattr(safety, "fetch_label", lambda drug, client=None: None)
    r = safety.check("Ibuprofen", ["ibuprofen"], ["ibuprofen"])
    assert {w["type"] for w in r["warnings"]} == {"allergy", "duplicate"}
    assert r["label_found"] is False


def test_no_label_means_no_claim(monkeypatch):
    monkeypatch.setattr(safety, "fetch_label", lambda drug, client=None: None)
    assert safety.check("Foo", ["warfarin"], [])["warnings"] == []


def test_check_own_flags_listed_allergy_against_a_current_medicine(monkeypatch):
    label = {"interactions": "Avoid combining with other NSAIDs.",
             "contraindications": "Contraindicated in patients with aspirin hypersensitivity.", "set_id": "abc"}
    monkeypatch.setattr(safety, "fetch_label", lambda drug, client=None: label)
    w = safety.check_own(["ibuprofen"], ["aspirin"])
    assert w and w[0]["type"] == "contraindication"
    assert w[0]["drug"] == "ibuprofen" and w[0]["term"] == "aspirin"


def test_check_own_needs_both_sides_and_a_label(monkeypatch):
    monkeypatch.setattr(safety, "fetch_label", lambda drug, client=None: None)
    assert safety.check_own(["ibuprofen"], ["aspirin"]) == []
    assert safety.check_own([], ["aspirin"]) == []
    assert safety.check_own(["ibuprofen"], []) == []


def test_warnings_section_is_checked_when_other_sections_are_empty(monkeypatch):
    label = {"interactions": "", "contraindications": "",
             "warnings": "Allergy alert: may cause a severe reaction in people allergic to aspirin.",
             "set_id": "abc"}
    monkeypatch.setattr(safety, "fetch_label", lambda drug, client=None: label)
    w = safety.check_own(["ibuprofen"], ["aspirin"])
    assert w and w[0]["type"] == "allergy" and w[0]["drug"] == "ibuprofen"
    r = safety.check("Ibuprofen", [], ["aspirin"])
    assert r["warnings"] and r["warnings"][0]["type"] == "allergy"
