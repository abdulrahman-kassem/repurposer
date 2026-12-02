"""Arabic disease names -> English search terms.

Open Targets search is English-only, so common Arabic names are mapped to the
English term first. Unknown Arabic input returns None and the API says so.
"""
import re

_AR_DIACRITICS = re.compile(r"[\u064B-\u065F\u0670\u0640]")

DISEASES_AR = {
    "سرطان الثدي": "breast cancer",
    "سرطان الرئة": "lung cancer",
    "سرطان القولون": "colorectal cancer",
    "سرطان القولون والمستقيم": "colorectal cancer",
    "سرطان البروستاتا": "prostate cancer",
    "سرطان الكبد": "hepatocellular carcinoma",
    "سرطان المعدة": "stomach cancer",
    "سرطان البنكرياس": "pancreatic cancer",
    "سرطان المبيض": "ovarian cancer",
    "سرطان عنق الرحم": "cervical cancer",
    "سرطان الجلد": "skin cancer",
    "سرطان المثانة": "bladder cancer",
    "سرطان الكلى": "kidney cancer",
    "سرطان الدم": "leukemia",
    "ابيضاض الدم": "leukemia",
    "لوكيميا": "leukemia",
    "سرطان الغدد الليمفاوية": "lymphoma",
    "ليمفوما": "lymphoma",
    "سرطان": "cancer",
    "السكري": "diabetes mellitus",
    "السكر": "diabetes mellitus",
    "مرض السكري": "diabetes mellitus",
    "السكري من النوع الثاني": "type 2 diabetes mellitus",
    "السكري من النوع الاول": "type 1 diabetes mellitus",
    "ارتفاع ضغط الدم": "hypertension",
    "ضغط الدم": "hypertension",
    "الضغط": "hypertension",
    "الزهايمر": "Alzheimer disease",
    "مرض الزهايمر": "Alzheimer disease",
    "الباركنسون": "Parkinson disease",
    "مرض باركنسون": "Parkinson disease",
    "الصرع": "epilepsy",
    "الصداع النصفي": "migraine",
    "الاكتئاب": "depressive disorder",
    "القلق": "anxiety disorder",
    "الفصام": "schizophrenia",
    "التوحد": "autism spectrum disorder",
    "الربو": "asthma",
    "الانسداد الرئوي المزمن": "chronic obstructive pulmonary disease",
    "التليف الرئوي": "idiopathic pulmonary fibrosis",
    "التليف الكيسي": "cystic fibrosis",
    "السل": "tuberculosis",
    "الملاريا": "malaria",
    "الايدز": "HIV infection",
    "فيروس الكبد سي": "hepatitis C",
    "التهاب الكبد سي": "hepatitis C",
    "التهاب الكبد بي": "hepatitis B",
    "كورونا": "COVID-19",
    "كوفيد": "COVID-19",
    "الكبد الدهني": "non-alcoholic fatty liver disease",
    "تليف الكبد": "liver cirrhosis",
    "الفشل الكلوي": "chronic kidney disease",
    "امراض الكلى المزمنة": "chronic kidney disease",
    "الروماتويد": "rheumatoid arthritis",
    "التهاب المفاصل الروماتويدي": "rheumatoid arthritis",
    "الذئبة": "systemic lupus erythematosus",
    "الذئبة الحمراء": "systemic lupus erythematosus",
    "التصلب المتعدد": "multiple sclerosis",
    "الصدفية": "psoriasis",
    "الاكزيما": "atopic dermatitis",
    "داء كرون": "Crohn disease",
    "القولون التقرحي": "ulcerative colitis",
    "الامراض المناعية الذاتية": "autoimmune disease",
    "السمنة": "obesity",
    "النقرس": "gout",
    "هشاشة العظام": "osteoporosis",
    "فشل القلب": "heart failure",
    "قصور القلب": "heart failure",
    "الجلطة": "stroke",
    "السكتة الدماغية": "stroke",
    "تصلب الشرايين": "atherosclerosis",
    "الانيميا المنجلية": "sickle cell disease",
    "الثلاسيميا": "thalassemia",
    "الهيموفيليا": "hemophilia",
    "ضمور العضلات": "muscular dystrophy",
    "التهاب الجيوب الانفية": "sinusitis",
    "حب الشباب": "acne",
    "الصلع": "alopecia",
    "التهاب البنكرياس": "pancreatitis",
}


def has_arabic(text: str) -> bool:
    return bool(re.search(r"[\u0600-\u06FF]", text))


def normalize_ar(text: str) -> str:
    t = _AR_DIACRITICS.sub("", text.strip())
    t = re.sub("[إأآ]", "ا", t)
    t = t.replace("ى", "ي").replace("ة", "ه")
    t = re.sub(r"\s+", " ", t)
    return t


_NORMALIZED = {normalize_ar(k): v for k, v in DISEASES_AR.items()}


def to_english(query: str):
    """Return the English term for an Arabic query, the query itself if it is
    not Arabic, or None when the Arabic name is not in the dictionary."""
    if not has_arabic(query):
        return query.strip()
    n = normalize_ar(query)
    if n in _NORMALIZED:
        return _NORMALIZED[n]
    n2 = re.sub(r"^(مرض|داء|ال)\s*", "", n)
    for key, val in _NORMALIZED.items():
        if key == n2 or re.sub(r"^(مرض|داء|ال)\s*", "", key) == n2:
            return val
    return None


_REVERSE: dict[str, str] = {}
for _ar, _en in DISEASES_AR.items():  # first (shortest, most common) Arabic name per English term wins
    _REVERSE.setdefault(_en.lower(), _ar)


def name_to_arabic(english: str):
    """Arabic name for an English disease term from the built-in list, or None."""
    return _REVERSE.get((english or "").strip().lower())
