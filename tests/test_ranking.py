from repurposer import ranking
from .conftest import make_bundle


def test_ranked_by_score_and_salts_merged():
    out = ranking.build_candidates(make_bundle())
    names = [c["name"] for c in out]
    assert names[0] == "Alphadrug"
    assert names.count("Alphadrug") == 1  # salt form and base form merged
    scores = [c["score"] for c in out]
    assert scores == sorted(scores, reverse=True)


def test_already_tested_flags():
    out = {c["name"]: c for c in ranking.build_candidates(make_bundle())}
    assert out["Tested"]["already_tested"]          # listed on the disease itself
    assert out["Subtype Drug"]["already_tested"]    # tested for a descendant disease
    assert not out["Alphadrug"]["already_tested"]
    assert not out["Early"]["already_tested"]


def test_approved_outranks_early_stage_with_same_target_strength():
    out = {c["name"]: c for c in ranking.build_candidates(make_bundle())}
    assert out["Alphadrug"]["score"] > out["Early"]["score"]


def test_extra_targets_add_bonus_but_stay_at_most_one():
    c = {c["name"]: c for c in ranking.build_candidates(make_bundle())}["Alphadrug"]
    assert len(c["targets"]) == 2
    assert 0.9 < c["association"] <= 1.0
    assert c["evidence"] == "strong"


def test_reason_is_bilingual_and_factual():
    c = ranking.build_candidates(make_bundle())[0]
    assert "AAA" in c["reason"]["en"] and "AAA" in c["reason"]["ar"]
    assert "0.90" in c["reason"]["en"]


def test_stage_weight_unknown_defaults_low():
    assert ranking.stage_weight("SOMETHING") == 0.1
    assert ranking.stage_weight("APPROVAL") == 1.0
