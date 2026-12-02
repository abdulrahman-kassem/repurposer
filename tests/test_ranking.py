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


def test_drug_level_indications_mark_already_tested():
    out = {c["name"]: c for c in ranking.build_candidates(make_bundle())}
    # only the drug's own indication list says so, not the per-target candidate rows
    assert out["Indicated"]["already_tested"]
    assert out["Indicated"]["tested_stage"] is None
    assert "already approved or in trials" in out["Indicated"]["reason"]["en"]


def test_no_indication_data_is_flagged_and_sorted_last_at_equal_score():
    out = ranking.build_candidates(make_bundle())
    by_name = {c["name"]: c for c in out}
    assert by_name["Noind"]["has_indication_data"] is False
    assert by_name["Alphadrug"]["has_indication_data"] is True
    assert "for other conditions" not in by_name["Noind"]["reason"]["en"]
    assert "target-level signal" in by_name["Noind"]["reason"]["en"]
    names = [c["name"] for c in out]
    assert names.index("Indicated") < names.index("Noind")


def test_salt_endings_merge_into_the_base_drug():
    assert ranking.base_name("Lapatinib Ditosylate") == "Lapatinib"
    assert ranking.base_name("Nintedanib Esylate") == "Nintedanib"
    assert ranking.base_name("Mitiglinide Calcium Dihydrate") == "Mitiglinide"
    assert ranking.base_name("Insulin Zinc Susp Recombinant Human") == "Insulin Zinc Susp Recombinant Human"
