"""Hits the real public APIs. Run with: pytest -m live"""
import pytest

from repurposer import service

pytestmark = pytest.mark.live


def test_live_breast_cancer():
    r = service.analyze("breast cancer", limit=5)
    assert r["disease"]["name"] == "breast cancer"
    assert len(r["results"]) >= 3
    assert all(c["targets"] and c["reason"]["en"] for c in r["results"])


def test_live_arabic():
    r = service.analyze("الربو", limit=3)
    assert r["searched_as"] == "asthma"
