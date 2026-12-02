import pytest
from fastapi.testclient import TestClient

from repurposer import opentargets, pubmed, safety, service
from repurposer.api import app
from .conftest import make_bundle

client = TestClient(app)


@pytest.fixture(autouse=True)
def fake_sources(monkeypatch):
    monkeypatch.setattr(opentargets, "search_diseases", lambda term, c=None: [{"id": "MONDO_1", "name": "test disease"}] if "none" not in term else [])
    monkeypatch.setattr(opentargets, "get_disease_bundle", lambda i, n_targets=None, client=None: make_bundle())
    monkeypatch.setattr(pubmed, "count_papers", lambda d, dis, client=None: 7)
    monkeypatch.setattr(safety, "fetch_label", lambda drug, client=None: None)


def test_health():
    assert client.get("/api/health").json()["status"] == "ok"


def test_index_served():
    r = client.get("/")
    assert r.status_code == 200 and "Repurposer" in r.text


def test_repurpose_returns_ranked_new_leads():
    r = client.get("/api/repurpose", params={"q": "test disease"}).json()
    assert r["disease"]["name"] == "test disease"
    assert r["results"][0]["name"] == "Alphadrug"
    assert all(not x["already_tested"] for x in r["results"])
    assert r["results"][0]["pubmed_count"] == 7
    assert r["results"][0]["chembl_url"].startswith("https://www.ebi.ac.uk/chembl/")


def test_include_tested():
    r = client.get("/api/repurpose", params={"q": "test disease", "include_tested": True}).json()
    assert any(x["already_tested"] for x in r["results"])


def test_arabic_query_is_translated(monkeypatch):
    seen = {}
    monkeypatch.setattr(opentargets, "search_diseases", lambda term, c=None: seen.setdefault("t", term) and [{"id": "MONDO_1", "name": "x"}])
    r = client.get("/api/repurpose", params={"q": "السكري"}).json()
    assert seen["t"] == "diabetes mellitus" and r["searched_as"] == "diabetes mellitus"


def test_unknown_arabic_and_unknown_disease_404():
    assert client.get("/api/repurpose", params={"q": "مرض غير معروف جدا"}).status_code == 404
    assert client.get("/api/repurpose", params={"q": "none"}).status_code == 404


def test_validation():
    assert client.get("/api/repurpose", params={"q": "a"}).status_code == 422


def test_upstream_failure_is_502(monkeypatch):
    def boom(*a, **k):
        raise opentargets.OpenTargetsError("down")
    monkeypatch.setattr(opentargets, "search_diseases", boom)
    assert client.get("/api/repurpose", params={"q": "asthma"}).status_code == 502


def test_assess_end_to_end():
    body = {"age": 50, "glucose_mgdl": 240, "symptoms": ["excessive_thirst", "frequent_urination"],
            "medications": ["warfarin"], "allergies": ["penicillin"]}
    r = client.post("/api/assess", json=body).json()
    top = r["conditions"][0]
    assert top["id"] == "type2_diabetes" and r["urgency"] == "routine"
    assert top["repurposing"]["results"][0]["safety"]["label_found"] is False


def test_assess_infection_has_no_leads():
    r = client.post("/api/assess", json={"temperature_c": 38.9, "symptoms": ["fever", "body_aches", "cough"]}).json()
    assert r["conditions"][0]["repurposing"]["skipped"] is True


def test_assess_rejects_empty_and_unknown():
    assert client.post("/api/assess", json={}).status_code == 422
    assert client.post("/api/assess", json={"symptoms": ["not_a_symptom"]}).status_code == 422
    assert client.post("/api/assess", json={"spo2": 150}).status_code == 422


def test_symptom_list():
    data = client.get("/api/symptoms").json()
    assert any(s["key"] == "fever" and s["ar"] for s in data)


def test_assess_reports_the_own_medication_check():
    body = {"age": 40, "symptoms": ["fatigue"], "medications": ["ibuprofen"], "allergies": ["aspirin"]}
    r = client.post("/api/assess", json=body).json()
    mc = r["medication_checks"]
    assert mc["medications"] == ["ibuprofen"] and mc["allergies"] == ["aspirin"]
    assert mc["warnings"] == []
