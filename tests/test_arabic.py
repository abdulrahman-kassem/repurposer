from repurposer import arabic


def test_known_arabic_names():
    assert arabic.to_english("السكري") == "diabetes mellitus"
    assert arabic.to_english("سرطان الثدي") == "breast cancer"
    assert arabic.to_english("  سَرطان   الرئة ") == "lung cancer"
    assert arabic.to_english("مرض الزهايمر") == "Alzheimer disease"


def test_english_passthrough_and_unknown_arabic():
    assert arabic.to_english("asthma") == "asthma"
    assert arabic.to_english("مرض غير معروف جدا") is None


def test_hamza_and_ta_marbuta_normalised():
    assert arabic.to_english("الأنيميا المنجلية") == "sickle cell disease"
