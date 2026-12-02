"""Tests for the fourth QA round: leads a doctor would reject, and list diversity."""
from repurposer import ranking


def _cand(name, mech, score=0.9):
    return {"name": name, "mechanisms": [mech], "drug_id": name, "score": score,
            "has_indication_data": True, "targets": [{"symbol": "T"}], "direction": {"status": "consistent"}}


def test_withdrawn_drug_is_ranked_down_and_labelled():
    factor, notes = ranking._area_factors("Cerivastatin", ["hypercholesterolemia"], "endocrine")
    assert "withdrawn" in notes and factor < 0.4


def test_plain_substance_is_not_a_lead():
    factor, notes = ranking._area_factors("Caffeine", ["apnea of prematurity"], "respiratory")
    assert "substance" in notes and factor < 0.5


def test_inhaled_steroid_is_demoted_for_a_systemic_infection():
    factor, notes = ranking._area_factors("Ciclesonide", ["asthma"], "infection")
    assert "topical" in notes and factor < 0.7


def test_inhaled_steroid_is_not_demoted_for_a_lung_disease():
    factor, notes = ranking._area_factors("Ciclesonide", ["asthma"], "respiratory")
    assert "topical" not in notes


def test_diversify_breaks_up_a_wall_of_one_mechanism():
    same = [_cand(f"p{i}", "Phosphodiesterase inhibitor", 0.9 - i / 100) for i in range(5)]
    other = [_cand("jak", "JAK inhibitor", 0.6), _cand("tnf", "TNF inhibitor", 0.5)]
    out = [c["name"] for c in ranking._diversify(same + other)]
    # two phosphodiesterase inhibitors stay on top, then the other mechanisms, then the rest
    assert out[:4] == ["p0", "p1", "jak", "tnf"]


def test_diversify_does_not_invent_a_lead_when_everything_shares_one_mechanism():
    same = [_cand(f"p{i}", "Phosphodiesterase inhibitor", 0.9 - i / 100) for i in range(3)]
    assert [c["name"] for c in ranking._diversify(same)] == ["p0", "p1", "p2"]


def test_diversify_keeps_different_mechanisms_in_place():
    cands = [_cand("a", "JAK inhibitor"), _cand("b", "PDE inhibitor"), _cand("c", "TNF inhibitor")]
    assert [c["name"] for c in ranking._diversify(cands)] == ["a", "b", "c"]


def test_reflux_is_matched_from_heartburn():
    from repurposer import triage
    out = triage.assess(triage.Inputs(age=50, symptoms=["heartburn", "upper_abdominal_pain"]))
    names = [c["name"]["en"] for c in out["conditions"]]
    assert "Acid reflux (GERD)" in names
