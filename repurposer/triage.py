"""Rule-based symptom and vitals screening. Educational only, never a diagnosis.

Everything here is transparent: fixed rules, fixed weights, no model, no
learned probabilities. The output is a list of conditions whose typical
symptoms overlap the input, plus urgency warnings for dangerous vitals.
"""
from dataclasses import dataclass, field

SYMPTOMS = {
    "fever": ("Fever or chills", "حمى أو قشعريرة"),
    "cough": ("Cough", "كحة"),
    "sore_throat": ("Sore throat", "التهاب الحلق"),
    "runny_nose": ("Runny or blocked nose", "سيلان أو انسداد الأنف"),
    "sneezing_itchy": ("Sneezing, itchy eyes or nose", "عطس وحكة في العين أو الأنف"),
    "shortness_of_breath": ("Shortness of breath", "ضيق في التنفس"),
    "wheezing": ("Wheezing", "صفير في الصدر"),
    "chest_pain": ("Chest pain or pressure", "ألم أو ضغط في الصدر"),
    "palpitations": ("Racing or irregular heartbeat", "خفقان أو عدم انتظام ضربات القلب"),
    "headache": ("Headache", "صداع"),
    "light_sensitivity": ("Sensitivity to light or sound", "حساسية من الضوء أو الصوت"),
    "dizziness": ("Dizziness", "دوخة"),
    "nausea": ("Nausea", "غثيان"),
    "vomiting": ("Vomiting", "قيء"),
    "diarrhea": ("Diarrhea", "إسهال"),
    "abdominal_pain": ("Abdominal pain", "ألم في البطن"),
    "heartburn": ("Heartburn or sour taste", "حرقان في المعدة أو طعم حامض"),
    "fatigue": ("Unusual tiredness", "إرهاق غير معتاد"),
    "body_aches": ("Body or muscle aches", "آلام في الجسم والعضلات"),
    "loss_smell": ("Loss of smell or taste", "فقدان الشم أو التذوق"),
    "frequent_urination": ("Frequent urination", "تبول متكرر"),
    "painful_urination": ("Burning or pain when urinating", "حرقان أو ألم عند التبول"),
    "excessive_thirst": ("Excessive thirst", "عطش شديد"),
    "blurred_vision": ("Blurred vision", "تشوش الرؤية"),
    "weight_loss": ("Unintended weight loss", "نزول وزن غير مقصود"),
    "weight_gain": ("Unexplained weight gain", "زيادة وزن غير مبررة"),
    "rash": ("Skin rash", "طفح جلدي"),
    "joint_pain": ("Joint pain or swelling", "ألم أو تورم في المفاصل"),
    "leg_swelling": ("Swollen legs or ankles", "تورم في الساقين أو الكاحلين"),
    "low_mood": ("Low mood or loss of interest", "مزاج منخفض أو فقدان الاهتمام"),
    "worry": ("Constant worry or panic", "قلق مستمر أو نوبات هلع"),
    "poor_sleep": ("Trouble sleeping", "صعوبة في النوم"),
    "heat_intolerance": ("Heat intolerance or sweating", "عدم تحمل الحرارة وتعرق"),
    "cold_intolerance": ("Cold intolerance or dry skin", "عدم تحمل البرد وجفاف الجلد"),
    "facial_pressure": ("Facial pain or pressure", "ألم أو ضغط في الوجه"),
    "ear_pain": ("Ear pain", "ألم في الأذن"),
    "confusion": ("Confusion", "ارتباك أو تشوش ذهني"),
    "stroke_signs": ("Face drooping, arm weakness or slurred speech", "ميل في الوجه أو ضعف في الذراع أو ثقل في الكلام"),
    "fainting": ("Fainting or seizure", "إغماء أو تشنجات"),
    "severe_bleeding": ("Heavy bleeding that will not stop", "نزيف شديد لا يتوقف"),
    "self_harm": ("Thoughts of harming yourself", "أفكار بإيذاء النفس"),
    "severe_headache": ("Sudden severe headache", "صداع شديد مفاجئ"),
    "neck_stiffness": ("Stiff neck", "تيبس في الرقبة"),
    "flank_pain": ("Pain in the side or lower back", "ألم في الجانب أو أسفل الظهر"),
    "blood_in_urine": ("Blood in urine", "دم في البول"),
    "one_leg_swelling": ("Swelling or pain in one leg", "تورم أو ألم في ساق واحدة"),
    "back_pain_leg": ("Back pain shooting down a leg", "ألم في الظهر ينزل في الساق"),
    "spinning": ("Spinning sensation (vertigo)", "إحساس بالدوران (دوار)"),
    "red_hot_skin": ("Red, hot, painful skin", "جلد أحمر ساخن ومؤلم"),
    "rash_one_side": ("Painful rash on one side", "طفح مؤلم في جانب واحد"),
    "upper_abdominal_pain": ("Pain in the upper belly", "ألم في أعلى البطن"),
    "ruq_pain": ("Pain in the upper right belly, worse after meals", "ألم في أعلى يمين البطن يزيد بعد الأكل"),
    "big_toe_pain": ("Sudden severe pain in the big toe or a joint", "ألم مفاجئ شديد في إصبع القدم الكبير أو مفصل"),
    "vaginal_bleeding": ("Vaginal bleeding", "نزيف مهبلي"),
    "reduced_fetal_movement": ("Baby moving less than usual", "قلة حركة الجنين"),
    "blood_in_stool": ("Black or bloody stool", "براز أسود أو دموي"),
}
RED_SYMPTOMS = {"stroke_signs", "fainting", "severe_bleeding", "self_harm", "confusion",
                "severe_headache", "neck_stiffness", "reduced_fetal_movement"}

# id: (English name, Arabic name, Open Targets search term, symptom weights, vital boosts)
CONDITIONS = {
    "common_cold": ("Common cold", "نزلة برد", "common cold",
        {"runny_nose": 3, "sore_throat": 2, "cough": 2, "sneezing_itchy": 1, "fever": 1, "fatigue": 1}, {}),
    "influenza": ("Influenza (flu)", "الإنفلونزا", "influenza",
        {"fever": 3, "body_aches": 3, "cough": 2, "fatigue": 2, "headache": 1, "sore_throat": 1}, {"fever": 1}),
    "covid19": ("COVID-19", "كوفيد-19", "COVID-19",
        {"loss_smell": 4, "fever": 2, "cough": 2, "fatigue": 2, "shortness_of_breath": 2, "body_aches": 1}, {"low_spo2": 1}),
    "pneumonia": ("Pneumonia", "التهاب رئوي", "pneumonia",
        {"cough": 2, "fever": 2, "shortness_of_breath": 3, "chest_pain": 2, "fatigue": 1}, {"low_spo2": 2, "fast_rr": 2, "fever": 1}),
    "asthma": ("Asthma", "الربو", "asthma",
        {"wheezing": 4, "shortness_of_breath": 3, "cough": 2, "chest_pain": 1}, {"low_spo2": 1, "fast_rr": 1}),
    "copd": ("COPD", "الانسداد الرئوي المزمن", "chronic obstructive pulmonary disease",
        {"shortness_of_breath": 3, "cough": 3, "wheezing": 2, "fatigue": 1}, {"low_spo2": 1}),
    "allergic_rhinitis": ("Allergic rhinitis (hay fever)", "حساسية الأنف", "allergic rhinitis",
        {"sneezing_itchy": 4, "runny_nose": 3, "cough": 1}, {}),
    "sinusitis": ("Sinusitis", "التهاب الجيوب الأنفية", "sinusitis",
        {"facial_pressure": 4, "runny_nose": 3, "headache": 2, "fever": 1, "cough": 1}, {}),
    "strep_throat": ("Throat infection", "التهاب الحلق", "pharyngitis",
        {"sore_throat": 4, "fever": 2, "headache": 1, "nausea": 1}, {"fever": 1}),
    "gastroenteritis": ("Gastroenteritis (stomach bug)", "التهاب المعدة والأمعاء", "gastroenteritis",
        {"diarrhea": 4, "vomiting": 3, "nausea": 3, "abdominal_pain": 2, "fever": 1}, {}),
    "gerd": ("Acid reflux (GERD)", "ارتجاع المريء", "gastroesophageal reflux disease",
        {"heartburn": 4, "chest_pain": 1, "cough": 1, "nausea": 1}, {}),
    "uti": ("Urinary tract infection", "التهاب المسالك البولية", "urinary tract infection",
        {"painful_urination": 4, "frequent_urination": 3, "abdominal_pain": 1, "fever": 1}, {}),
    "gerd": ("Acid reflux (GERD)", "ارتجاع المريء", "gastroesophageal reflux disease",
        {"heartburn": 4, "upper_abdominal_pain": 2, "cough": 1, "nausea": 1, "facial_pressure": 1}, {}),
    "migraine": ("Migraine", "الصداع النصفي", "migraine disorder",
        {"headache": 3, "light_sensitivity": 3, "nausea": 2, "dizziness": 1, "blurred_vision": 1}, {}),
    "hypertension": ("High blood pressure (hypertension)", "ارتفاع ضغط الدم", "hypertension",
        {"headache": 1, "dizziness": 1, "blurred_vision": 1, "palpitations": 1}, {"high_bp": 4}),
    "type2_diabetes": ("Type 2 diabetes", "السكري من النوع الثاني", "type 2 diabetes mellitus",
        {"excessive_thirst": 3, "frequent_urination": 3, "fatigue": 1, "blurred_vision": 2, "weight_loss": 1}, {"high_glucose": 4, "high_bmi": 1}),
    "hypoglycemia": ("Low blood sugar (hypoglycemia)", "انخفاض السكر", "hypoglycemia",
        {"dizziness": 2, "fatigue": 1, "palpitations": 2, "confusion": 2}, {"low_glucose": 5}),
    "anemia": ("Anemia", "الأنيميا (فقر الدم)", "anemia",
        {"fatigue": 3, "dizziness": 2, "shortness_of_breath": 2, "palpitations": 1, "headache": 1}, {"fast_hr": 1}),
    "hyperthyroidism": ("Overactive thyroid", "فرط نشاط الغدة الدرقية", "hyperthyroidism",
        {"heat_intolerance": 3, "palpitations": 3, "weight_loss": 3, "worry": 1, "poor_sleep": 1}, {"fast_hr": 2}),
    "hypothyroidism": ("Underactive thyroid", "قصور الغدة الدرقية", "hypothyroidism",
        {"cold_intolerance": 3, "fatigue": 3, "weight_gain": 3, "low_mood": 1}, {"slow_hr": 2}),
    "depression": ("Depression", "الاكتئاب", "depressive disorder",
        {"low_mood": 4, "fatigue": 2, "poor_sleep": 2, "weight_loss": 1, "weight_gain": 1}, {}),
    "anxiety": ("Anxiety disorder", "اضطراب القلق", "anxiety disorder",
        {"worry": 4, "palpitations": 2, "poor_sleep": 2, "dizziness": 1, "shortness_of_breath": 1}, {"fast_hr": 1}),
    "heart_failure": ("Heart failure", "فشل القلب", "heart failure",
        {"shortness_of_breath": 3, "leg_swelling": 3, "fatigue": 2, "weight_gain": 1, "cough": 1}, {"low_spo2": 1}),
    "afib": ("Atrial fibrillation", "الرجفان الأذيني", "atrial fibrillation",
        {"palpitations": 4, "dizziness": 2, "shortness_of_breath": 2, "fatigue": 1, "chest_pain": 1}, {"fast_hr": 2}),
    "rheumatoid": ("Rheumatoid arthritis", "الروماتويد", "rheumatoid arthritis",
        {"joint_pain": 4, "fatigue": 2, "fever": 1}, {}),
    "ear_infection": ("Ear infection", "التهاب الأذن", "otitis media",
        {"ear_pain": 4, "fever": 2, "headache": 1, "dizziness": 1}, {}),
    "kidney_stone": ("Kidney stone", "حصوة الكلى", "nephrolithiasis",
        {"flank_pain": 4, "blood_in_urine": 3, "painful_urination": 2, "nausea": 1, "vomiting": 1}, {}),
    "appendicitis": ("Appendicitis", "التهاب الزائدة الدودية", "appendicitis",
        {"abdominal_pain": 3, "nausea": 2, "vomiting": 1, "fever": 1}, {"fever": 1}),
    "dvt": ("Blood clot in a leg (deep vein thrombosis)", "جلطة في الساق", "deep vein thrombosis",
        {"one_leg_swelling": 4, "leg_swelling": 1}, {}),
    "meningitis": ("Meningitis", "التهاب السحايا", "meningitis",
        {"neck_stiffness": 4, "fever": 3, "headache": 2, "light_sensitivity": 2, "confusion": 1}, {"fever": 1}),
    "gout": ("Gout", "النقرس", "gout", {"big_toe_pain": 4, "joint_pain": 2}, {}),
    "vertigo": ("Vertigo (inner-ear balance problem)", "دوار الأذن الداخلية", "vestibular disease",
        {"spinning": 4, "dizziness": 2, "nausea": 1}, {}),
    "shingles": ("Shingles", "الحزام الناري", "herpes zoster",
        {"rash_one_side": 4, "rash": 2, "fatigue": 1}, {}),
    "cellulitis": ("Skin infection (cellulitis)", "التهاب بكتيري في الجلد", "cellulitis",
        {"red_hot_skin": 4, "fever": 1}, {}),
    "sciatica": ("Sciatica", "عرق النسا", "sciatica", {"back_pain_leg": 4, "joint_pain": 1}, {}),
    "gallstones": ("Gallstones", "حصوة المرارة", "cholelithiasis",
        {"ruq_pain": 4, "nausea": 2, "vomiting": 1, "upper_abdominal_pain": 1}, {}),
    "pancreatitis": ("Acute pancreatitis", "التهاب البنكرياس الحاد", "acute pancreatitis",
        {"upper_abdominal_pain": 3, "vomiting": 2, "nausea": 2}, {}),
    "preeclampsia": ("Pre-eclampsia (high blood pressure in pregnancy)", "تسمم الحمل", "pre-eclampsia",
        {"headache": 2, "leg_swelling": 2, "blurred_vision": 1}, {"high_bp": 4}),
}


@dataclass
class Inputs:
    age: int | None = None
    sex: str | None = None
    temperature_c: float | None = None
    systolic: int | None = None
    diastolic: int | None = None
    heart_rate: int | None = None
    spo2: float | None = None
    resp_rate: int | None = None
    glucose_mgdl: float | None = None
    weight_kg: float | None = None
    height_cm: float | None = None
    symptoms: list[str] = field(default_factory=list)
    duration_days: int | None = None
    chronic: list[str] = field(default_factory=list)
    medications: list[str] = field(default_factory=list)
    allergies: list[str] = field(default_factory=list)
    pregnant: bool = False


INFECTIOUS = {"common_cold", "influenza", "covid19", "pneumonia", "strep_throat", "gastroenteritis", "uti",
              "ear_infection", "sinusitis", "meningitis", "shingles", "cellulitis"}
# Conditions where a list of existing drugs is the wrong answer: they need urgent hands-on care.
NO_LEADS = {"appendicitis", "gallstones", "pancreatitis", "kidney_stone", "preeclampsia"}


def bmi(i: Inputs):
    if i.weight_kg and i.height_cm and i.height_cm > 0:
        return round(i.weight_kg / (i.height_cm / 100) ** 2, 1)
    return None


def _f(level, code, en, ar, value=None):
    return {"level": level, "code": code, "en": en, "ar": ar, "value": value}


# Resting ranges for children: (age below, too fast, too slow). Adults use the fixed rules below.
PAED_HR = ((1, 180, 90), (3, 160, 80), (6, 140, 75), (12, 130, 70))
PAED_RR = ((1, 60, 25), (3, 45, 20), (6, 35, 18), (12, 30, 16))


def _paed_limits(table, age: int) -> tuple[int, int]:
    for limit, high, low in table:
        if age < limit:
            return high, low
    return table[-1][1], table[-1][2]


def vitals_flags(i: Inputs) -> list[dict]:
    """level: emergency | urgent | note. Adults use adult ranges, children under 12 use child ranges."""
    fl = []
    adult = i.age is None or i.age >= 12
    pregnant = bool(i.pregnant)
    old = i.age is not None and i.age >= 65
    t = i.temperature_c
    if t is not None:
        if t >= 40:
            fl.append(_f("emergency", "high_temp", "Temperature of 40 C or more is dangerously high.", "حرارة 40 أو أكثر مرتفعة بشكل خطير.", t))
        elif t >= 39.5:
            fl.append(_f("urgent", "high_temp", "Very high fever (39.5 C or more).", "حمى مرتفعة جداً (39.5 أو أكثر).", t))
        elif t >= 38 and i.age is not None and i.age < 1:
            fl.append(_f("emergency", "infant_fever", "Fever of 38 C or more in a baby needs a doctor right away, especially under 3 months old.", "حمى 38 أو أكثر عند رضيع تحتاج طبيباً فوراً، خاصة تحت 3 شهور.", t))
        elif t >= 39 and i.age is not None and i.age < 3:
            fl.append(_f("urgent", "young_child_fever", "A fever of 39 C or more in a child under 3 needs a doctor today.", "حمى 39 أو أكثر عند طفل أقل من 3 سنوات تحتاج طبيباً اليوم.", t))
        elif t >= 38 and pregnant:
            fl.append(_f("urgent", "pregnancy_fever", "A fever of 38 C or more in pregnancy should be checked by a doctor today.", "حمى 38 أو أكثر أثناء الحمل يجب أن يفحصها طبيب اليوم.", t))
        elif t >= 38 and old:
            fl.append(_f("urgent", "elderly_fever", "A fever of 38 C or more at this age needs a doctor today. Older adults can become seriously ill quickly.", "حمى 38 أو أكثر في هذا العمر تحتاج طبيباً اليوم. كبار السن قد يتعبون بسرعة.", t))
        elif t >= 38:
            fl.append(_f("note", "fever", "Fever (38 C or more).", "حمى (38 أو أكثر).", t))
        elif t < 35:
            fl.append(_f("emergency", "low_temp", "Temperature under 35 C can mean hypothermia.", "حرارة أقل من 35 قد تعني انخفاضاً خطيراً في حرارة الجسم.", t))
    s = i.spo2
    if s is not None:
        if s < 90:
            fl.append(_f("emergency", "low_spo2", "Oxygen saturation under 90% is an emergency.", "تشبع الأكسجين أقل من 90% حالة طوارئ.", s))
        elif s < 94:
            fl.append(_f("urgent", "low_spo2", "Oxygen saturation of 90-93% is low and needs same-day care.", "تشبع الأكسجين بين 90 و93% منخفض ويحتاج رعاية في نفس اليوم.", s))
    h, r = i.heart_rate, i.resp_rate
    if adult:
        if h is not None:
            if h > 130 or h < 40:
                fl.append(_f("emergency", "hr_extreme", "Heart rate is at a dangerous level.", "معدل ضربات القلب عند مستوى خطير.", h))
            elif h > 100:
                fl.append(_f("note", "fast_hr", "Resting heart rate above 100.", "معدل ضربات القلب أعلى من 100 أثناء الراحة.", h))
            elif h < 50:
                fl.append(_f("note", "slow_hr", "Resting heart rate below 50.", "معدل ضربات القلب أقل من 50.", h))
        if r is not None:
            if r > 30 or r < 8:
                fl.append(_f("emergency", "rr_extreme", "Breathing rate is at a dangerous level.", "معدل التنفس عند مستوى خطير.", r))
            elif r > 20:
                fl.append(_f("note", "fast_rr", "Breathing faster than normal (over 20 per minute).", "التنفس أسرع من الطبيعي (أكثر من 20 في الدقيقة).", r))
    else:  # child under 12: ranges depend on age
        age = int(i.age or 0)
        hi_h, lo_h = _paed_limits(PAED_HR, age)
        hi_r, lo_r = _paed_limits(PAED_RR, age)
        if h is not None:
            if h > hi_h + 20 or h < lo_h - 15:
                fl.append(_f("emergency", "hr_extreme", f"A heart rate of {h} is far outside the normal range for a child this age.", f"معدل ضربات القلب {h} بعيد جداً عن الطبيعي لطفل في هذا العمر.", h))
            elif h > hi_h:
                fl.append(_f("urgent", "fast_hr_child", f"A resting heart rate of {h} is high for a child this age (over {hi_h}).", f"معدل ضربات القلب {h} مرتفع لطفل في هذا العمر (أكثر من {hi_h}).", h))
            elif h < lo_h:
                fl.append(_f("urgent", "slow_hr_child", f"A resting heart rate of {h} is low for a child this age (under {lo_h}).", f"معدل ضربات القلب {h} منخفض لطفل في هذا العمر (أقل من {lo_h}).", h))
        if r is not None:
            if r > hi_r + 10:
                fl.append(_f("emergency", "rr_extreme", f"A breathing rate of {r} is far outside the normal range for a child this age.", f"معدل التنفس {r} بعيد جداً عن الطبيعي لطفل في هذا العمر.", r))
            elif r > hi_r:
                fl.append(_f("urgent", "fast_rr_child", f"Breathing at {r} per minute is fast for a child this age (over {hi_r}).", f"التنفس {r} في الدقيقة سريع لطفل في هذا العمر (أكثر من {hi_r}).", r))
    sb, db = i.systolic, i.diastolic
    if sb is not None or db is not None:
        sb, db = sb or 0, db or 0
        value = f"{sb}/{db}" if (i.systolic and i.diastolic) else str(i.systolic or i.diastolic)
        if pregnant:
            if sb >= 160 or db >= 110:
                fl.append(_f("emergency", "bp_pregnancy", "Blood pressure this high in pregnancy can be pre-eclampsia, which is an emergency. Get medical care now.", "ضغط الدم بهذا الارتفاع أثناء الحمل قد يكون تسمم حمل، وهي حالة طارئة. اطلب رعاية طبية الآن.", value))
            elif sb >= 140 or db >= 90:
                fl.append(_f("urgent", "bp_pregnancy", "Blood pressure of 140/90 or more in pregnancy can be pre-eclampsia. See a doctor today.", "ضغط 140/90 أو أكثر أثناء الحمل قد يكون تسمم حمل. قابل طبيباً اليوم.", value))
        if sb >= 200 or db >= 120:
            fl.append(_f("emergency", "bp_crisis", "Blood pressure this high is a hypertensive emergency. Get medical care now.", "ضغط الدم بهذا الارتفاع حالة طوارئ. اطلب رعاية طبية الآن.", value))
        elif sb >= 180 or db >= 110:
            fl.append(_f("urgent", "bp_crisis", "Blood pressure of 180/120 or more needs urgent medical care.", "ضغط 180/120 أو أكثر يحتاج رعاية طبية عاجلة.", value))
        elif sb >= 140 or db >= 90:
            fl.append(_f("note", "high_bp", "Blood pressure is above 140/90.", "الضغط أعلى من 140/90.", value))
        elif (sb and sb < 90) or (db and db < 60):
            fl.append(_f("urgent" if sb and sb < 90 else "note", "low_bp", "Blood pressure is low.", "الضغط منخفض.", value))
    g = i.glucose_mgdl
    if g is not None:
        if g < 54:
            fl.append(_f("emergency", "low_glucose", "Blood sugar under 54 mg/dL is severe hypoglycemia.", "السكر أقل من 54 مجم/دل هبوط شديد.", g))
        elif g < 70:
            fl.append(_f("urgent", "low_glucose", "Blood sugar under 70 mg/dL is low.", "السكر أقل من 70 مجم/دل منخفض.", g))
        elif g > 300:
            fl.append(_f("urgent", "high_glucose", "Blood sugar over 300 mg/dL needs urgent care.", "السكر أعلى من 300 مجم/دل يحتاج رعاية عاجلة.", g))
        elif g >= 126:
            fl.append(_f("note", "high_glucose", "Blood sugar is 126 mg/dL or higher. If this was a fasting reading, ask a doctor about testing for diabetes.", "السكر 126 مجم/دل أو أعلى. لو القياس صائم، اسأل الطبيب عن فحص السكري.", g))
    b = bmi(i)
    if b is not None and adult and b >= 30:
        fl.append(_f("note", "high_bmi", f"BMI {b} is in the obesity range.", f"مؤشر كتلة الجسم {b} في نطاق السمنة.", b))
    return fl


def symptom_flags(i: Inputs) -> list[dict]:
    fl = []
    s = set(i.symptoms)
    if "stroke_signs" in s: fl.append(_f("emergency", "stroke", "Face drooping, arm weakness or slurred speech can be a stroke. Call emergency services now.", "ميل الوجه أو ضعف الذراع أو ثقل الكلام قد يكون جلطة. اتصل بالإسعاف فوراً."))
    if "chest_pain" in s and ({"shortness_of_breath", "palpitations", "dizziness", "fainting"} & s):
        fl.append(_f("emergency", "cardiac", "Chest pain together with breathlessness, dizziness or palpitations can be a heart emergency.", "ألم الصدر مع ضيق نفس أو دوخة أو خفقان قد يكون طارئاً قلبياً."))
    elif "chest_pain" in s:
        fl.append(_f("urgent", "chest", "Chest pain should be checked by a doctor the same day.", "ألم الصدر يجب أن يفحصه طبيب في نفس اليوم."))
    if "severe_bleeding" in s: fl.append(_f("emergency", "bleeding", "Bleeding that will not stop is an emergency.", "النزيف الذي لا يتوقف حالة طوارئ."))
    if "fainting" in s: fl.append(_f("emergency", "faint", "Fainting or a seizure needs urgent evaluation.", "الإغماء أو التشنجات تحتاج تقييماً عاجلاً."))
    if "confusion" in s: fl.append(_f("emergency", "confusion", "Sudden confusion needs urgent evaluation.", "الارتباك المفاجئ يحتاج تقييماً عاجلاً."))
    if "self_harm" in s: fl.append(_f("emergency", "self_harm", "If you are thinking about harming yourself, contact emergency services or a crisis line now and tell someone near you.", "لو بتفكر في إيذاء نفسك، اتصل بالإسعاف أو بخط أزمات الآن وكلّم شخصاً قريباً منك."))
    if "severe_headache" in s:
        fl.append(_f("emergency", "thunderclap", "A sudden, very severe headache can be bleeding around the brain. Seek emergency care now.", "صداع شديد ومفاجئ قد يكون نزيفاً حول المخ. اطلب رعاية طارئة الآن."))
    if "neck_stiffness" in s and ("fever" in s or i.temperature_c and i.temperature_c >= 38):
        fl.append(_f("emergency", "meningitis", "Stiff neck with fever can be meningitis. Seek emergency care now.", "تيبس الرقبة مع حمى قد يكون التهاب سحايا. اطلب رعاية طارئة الآن."))
    if "one_leg_swelling" in s:
        fl.append(_f("urgent", "leg_clot", "Swelling or pain in one leg can be a blood clot. See a doctor today.", "تورم أو ألم في ساق واحدة قد يكون جلطة. قابل طبيباً اليوم."))
    if "reduced_fetal_movement" in s:
        fl.append(_f("emergency", "fetal_movement", "A baby moving less than usual in late pregnancy needs to be checked straight away.", "قلة حركة الجنين في آخر الحمل تحتاج فحصاً فورياً."))
    if "vaginal_bleeding" in s:
        fl.append(_f("emergency" if i.pregnant else "urgent", "vaginal_bleeding",
                     "Vaginal bleeding in pregnancy needs urgent medical care." if i.pregnant else "Vaginal bleeding should be checked by a doctor today.",
                     "نزيف مهبلي أثناء الحمل يحتاج رعاية عاجلة." if i.pregnant else "النزيف المهبلي يجب أن يفحصه طبيب اليوم."))
    if "blood_in_stool" in s:
        fl.append(_f("urgent", "gi_bleed", "Black or bloody stool can mean bleeding in the gut. See a doctor today.", "البراز الأسود أو الدموي قد يعني نزيفاً في الأمعاء. قابل طبيباً اليوم."))
    if "abdominal_pain" in s and (("fever" in s) or (i.temperature_c and i.temperature_c >= 38)):
        fl.append(_f("urgent", "abdo_fever", "Belly pain with fever needs to be seen today; appendicitis and other infections can start this way.", "ألم البطن مع حمى يحتاج فحصاً اليوم؛ التهاب الزائدة وغيره قد يبدأ هكذا."))
    if "red_hot_skin" in s and (("fever" in s) or (i.temperature_c and i.temperature_c >= 38)):
        fl.append(_f("urgent", "cellulitis", "Red, hot, painful skin with fever needs a doctor today.", "جلد أحمر ساخن مؤلم مع حمى يحتاج طبيباً اليوم."))
    if "shortness_of_breath" in s and i.spo2 is None:
        fl.append(_f("urgent", "sob", "Shortness of breath needs medical attention. Measure oxygen saturation if you can.", "ضيق التنفس يحتاج اهتماماً طبياً. قس الأكسجين لو تقدر.")) 
    if i.duration_days is not None and i.duration_days >= 14 and s:
        fl.append(_f("note", "long_duration", "Symptoms lasting two weeks or more should be reviewed by a doctor.", "الأعراض التي تستمر أسبوعين أو أكثر يجب أن يراجعها طبيب."))
    return fl


def urgency(flags: list[dict]) -> str:
    levels = {f["level"] for f in flags}
    return "emergency" if "emergency" in levels else "urgent" if "urgent" in levels else "routine"


def score_conditions(i: Inputs, flags: list[dict], max_results: int = 5) -> list[dict]:
    codes = {f["code"] for f in flags}
    if (bmi(i) or 0) >= 30:
        codes.add("high_bmi")
    chronic = " ".join(i.chronic).lower()
    user = set(i.symptoms)
    out = []
    for cid, (en, ar, term, weights, boosts) in CONDITIONS.items():
        if cid == "preeclampsia" and not i.pregnant:
            continue  # only meaningful in pregnancy
        matched = [k for k in weights if k in user]
        got = sum(weights[k] for k in matched)
        vit = [k for k in boosts if k in codes]
        got += sum(boosts[k] for k in vit)
        if len(matched) + len(vit) < 2 and not (vit and boosts[vit[0]] >= 4):
            continue
        top = sorted(weights.values(), reverse=True)[:4] + sorted(boosts.values(), reverse=True)[:1]
        ratio = got / max(sum(top), 1)
        if cid == "hypertension" and "hypertension" in chronic:  # already known: keep as context
            ratio *= 0.8
        if cid == "preeclampsia" and "high_bp" in codes:
            ratio = min(1.0, ratio * 1.35)  # high blood pressure in pregnancy is pre-eclampsia until proven otherwise
        if ratio < 0.3:
            continue
        level = "strong" if ratio >= 0.65 else "moderate" if ratio >= 0.45 else "weak"
        out.append({
            "id": cid, "infectious": cid in INFECTIOUS, "name": {"en": en, "ar": ar}, "search_term": term, "match": level,
            "ratio": round(min(ratio, 1), 2),
            "matched_symptoms": [{"key": k, "en": SYMPTOMS[k][0], "ar": SYMPTOMS[k][1]} for k in matched],
            "matched_vitals": [next(f for f in flags if f["code"] == v) if any(f["code"] == v for f in flags)
                               else _f("note", v, "BMI in the obesity range.", "مؤشر كتلة الجسم في نطاق السمنة.") for v in vit],
        })
    out.sort(key=lambda x: -x["ratio"])
    return out[:max_results]


def assess(i: Inputs) -> dict:
    flags = vitals_flags(i) + symptom_flags(i)
    return {
        "bmi": bmi(i),
        "flags": flags,
        "urgency": urgency(flags),
        "conditions": score_conditions(i, flags),
        "child_note": bool(i.age is not None and i.age < 12),
        "pregnancy_note": bool(i.pregnant),
    }
