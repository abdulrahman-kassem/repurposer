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
