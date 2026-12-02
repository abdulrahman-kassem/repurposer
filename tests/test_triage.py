from repurposer import triage
from repurposer.triage import Inputs


def codes(r):
    return {f["code"] for f in r["flags"]}


def test_emergency_for_low_oxygen():
    r = triage.assess(Inputs(age=60, spo2=86))
    assert r["urgency"] == "emergency" and "low_spo2" in codes(r)


def test_chest_pain_with_breathlessness_is_emergency():
    r = triage.assess(Inputs(symptoms=["chest_pain", "shortness_of_breath"]))
    assert r["urgency"] == "emergency"


def test_stroke_signs_emergency():
    assert triage.assess(Inputs(symptoms=["stroke_signs"]))["urgency"] == "emergency"


def test_normal_vitals_are_routine():
    r = triage.assess(Inputs(age=30, temperature_c=36.7, systolic=118, diastolic=76, heart_rate=70, spo2=98, resp_rate=14, glucose_mgdl=90))
    assert r["urgency"] == "routine" and r["flags"] == []


def test_bp_crisis_urgent_and_high_bp_note():
    assert triage.assess(Inputs(systolic=190, diastolic=110))["urgency"] == "urgent"
    r = triage.assess(Inputs(systolic=150, diastolic=95))
    assert r["urgency"] == "routine" and "high_bp" in codes(r)


def test_glucose_rules():
    assert triage.assess(Inputs(glucose_mgdl=45))["urgency"] == "emergency"
    assert triage.assess(Inputs(glucose_mgdl=350))["urgency"] == "urgent"


def test_bmi():
    assert triage.bmi(Inputs(weight_kg=80, height_cm=180)) == 24.7
    assert triage.bmi(Inputs(weight_kg=80)) is None


def test_child_skips_adult_vital_ranges():
    r = triage.assess(Inputs(age=5, heart_rate=130, temperature_c=39.8))
    assert "hr_extreme" not in codes(r) and "high_temp" in codes(r) and r["child_note"]


def test_flu_like_symptoms_match_influenza():
    r = triage.assess(Inputs(temperature_c=38.9, symptoms=["fever", "body_aches", "cough", "fatigue"]))
    assert r["conditions"][0]["id"] == "influenza"
    assert r["conditions"][0]["infectious"]


def test_diabetes_pattern_uses_glucose():
    r = triage.assess(Inputs(glucose_mgdl=240, symptoms=["excessive_thirst", "frequent_urination"]))
    assert r["conditions"][0]["id"] == "type2_diabetes"


def test_single_vague_symptom_matches_nothing():
    assert triage.assess(Inputs(symptoms=["headache"]))["conditions"] == []


def test_infant_and_toddler_fever_are_escalated():
    from repurposer import triage
    i = triage.Inputs(age=0, temperature_c=38.6, symptoms=["fever"])
    assert triage.assess(i)["urgency"] == "emergency"
    i = triage.Inputs(age=2, temperature_c=39.2, symptoms=["fever"])
    assert triage.assess(i)["urgency"] == "urgent"
    i = triage.Inputs(age=30, temperature_c=38.6, symptoms=["fever"])
    assert triage.assess(i)["urgency"] == "routine"
