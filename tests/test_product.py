import pytest
from fastapi.testclient import TestClient

from repurposer import api, arabic, opentargets, pubmed, safety, translate
from .conftest import make_bundle

client = TestClient(api.app)


@pytest.fixture(autouse=True)
def fake(monkeypatch):
    monkeypatch.setattr(opentargets, "search_diseases", lambda term, c=None: [{"id": "MONDO_1", "name": "test disease"}])
    monkeypatch.setattr(opentargets, "get_disease_bundle", lambda i, n_targets=None, client=None: make_bundle())
    monkeypatch.setattr(pubmed, "count_papers", lambda d, dis, client=None: 1)
    monkeypatch.setattr(safety, "fetch_label", lambda drug, client=None: None)
    monkeypatch.setattr(translate, "to_arabic", lambda text: "ترجمة:" + text if text else None)
    api._hits.clear()


def test_arabic_mode_adds_translated_fields():
    r = client.get("/api/repurpose", params={"q": "test disease", "lang": "ar"}).json()
    assert r["disease"]["description_ar"].startswith("ترجمة:")
    assert r["results"][0]["mechanisms_ar"][0].startswith("مثبّط")
    assert r["translated"] is True


def test_english_mode_has_no_translation_calls():
    r = client.get("/api/repurpose", params={"q": "test disease"}).json()
    assert "description_ar" not in r["disease"]


def test_bad_lang_rejected():
    assert client.get("/api/repurpose", params={"q": "asthma", "lang": "fr"}).status_code == 422


def test_translation_failure_falls_back_to_english(monkeypatch):
    monkeypatch.setattr(translate, "to_arabic", lambda text: None)
    r = client.get("/api/repurpose", params={"q": "test disease", "lang": "ar"}).json()
    assert r["disease"]["description_ar"] is None and r["disease"]["description"]


def test_moa_translation_and_reverse_names():
    assert translate.moa_to_arabic("Beta-2 adrenergic receptor agonist") == "منبّه Beta-2 adrenergic receptor"
    assert translate.moa_to_arabic("something odd") is None
    assert arabic.name_to_arabic("breast cancer") == "سرطان الثدي"


def test_rate_limit(monkeypatch):
    monkeypatch.setattr(api, "RATE_LIMIT", 3)
    codes = [client.get("/api/repurpose", params={"q": "test disease"}).status_code for _ in range(5)]
    assert codes[:3] == [200, 200, 200] and codes[3] == 429
    assert client.get("/api/health").status_code == 200  # health is never limited


def test_stale_copy_served_when_source_down(monkeypatch):
    from repurposer import service
    client.get("/api/repurpose", params={"q": "test disease"})
    service._cache[next(iter(service._cache))] = (0, service._cache[next(iter(service._cache))][1])  # expire it

    def boom(*a, **k):
        raise opentargets.OpenTargetsError("down")
    monkeypatch.setattr(opentargets, "search_diseases", boom)
    r = client.get("/api/repurpose", params={"q": "test disease"})
    assert r.status_code == 200 and r.json()["stale"] is True


def test_source_down_without_cache_is_a_clean_502(monkeypatch):
    def boom(*a, **k):
        raise opentargets.OpenTargetsError("down")
    monkeypatch.setattr(opentargets, "search_diseases", boom)
    r = client.get("/api/repurpose", params={"q": "other disease"})
    assert r.status_code == 502 and "unavailable" in r.json()["detail"]


def test_seo_and_static_assets():
    assert "Disallow: /api/" in client.get("/robots.txt").text
    assert "<loc>" in client.get("/sitemap.xml").text
    html = client.get("/").text
    for needle in ('property="og:image"', 'name="twitter:card"', 'rel="canonical"', 'application/ld+json', 'rel="icon"'):
        assert needle in html
    for f in ("favicon.svg", "og.png", "apple-touch-icon.png"):
        assert client.get(f"/static/{f}").status_code == 200
    assert client.get("/favicon.ico").status_code == 200


def test_security_headers_and_no_store_on_api():
    r = client.get("/api/health")
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["x-content-type-options"] == "nosniff"


def test_privacy_note_is_in_the_page_and_no_third_party_fonts():
    js = client.get("/static/app.js").text
    assert "nothing you enter is stored" in js
    assert "fonts.googleapis" not in client.get("/").text


def test_spelling_help_and_infection_caution():
    from repurposer import service
    assert service._closest("diabetis") == "diabetes"
    assert service._closest("qqqzzzxx") is None
    assert any(k in "malaria" for k in service._INFECTION)
