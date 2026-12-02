"""Turn a name people actually type into the generic drug name the databases use.

Two problems this solves. People type brand names ("Coumadin", "Glucophage",
"Augmentin") or Arabic names ("وارفارين"), while openFDA labels and the
interaction rules are keyed on generic English names. Without this, a medicine
list in Arabic gets no checks at all and two names for the same drug are not
recognised as the same drug.
"""
import re

BRANDS = {
    "coumadin": "warfarin", "marevan": "warfarin", "xarelto": "rivaroxaban", "eliquis": "apixaban",
    "pradaxa": "dabigatran", "lixiana": "edoxaban", "clexane": "enoxaparin", "lovenox": "enoxaparin",
    "plavix": "clopidogrel", "brilinta": "ticagrelor", "effient": "prasugrel",
    "aspirin protect": "aspirin", "aspirin cardio": "aspirin", "dispril": "aspirin",
    "brufen": "ibuprofen", "nurofen": "ibuprofen", "advil": "ibuprofen", "motrin": "ibuprofen",
    "voltaren": "diclofenac", "cataflam": "diclofenac", "arcoxia": "etoricoxib", "celebrex": "celecoxib",
    "feldene": "piroxicam", "indocid": "indomethacin", "naprosyn": "naproxen", "aleve": "naproxen",
    "panadol": "acetaminophen", "panadol extra": "acetaminophen", "tylenol": "acetaminophen",
    "adol": "acetaminophen", "paracetamol": "acetaminophen",
    "glucophage": "metformin", "glucovance": "metformin", "januvia": "sitagliptin", "janumet": "sitagliptin",
    "amaryl": "glimepiride", "diamicron": "gliclazide", "daonil": "glibenclamide", "euglucon": "glibenclamide",
    "lantus": "insulin glargine", "novorapid": "insulin aspart", "humalog": "insulin lispro",
    "mixtard": "insulin", "actrapid": "insulin",
    "lipitor": "atorvastatin", "atorva": "atorvastatin", "zocor": "simvastatin", "crestor": "rosuvastatin",
    "lescol": "fluvastatin", "ezetrol": "ezetimibe",
    "norvasc": "amlodipine", "concor": "bisoprolol", "betaloc": "metoprolol", "lopressor": "metoprolol",
    "tenormin": "atenolol", "zestril": "lisinopril", "renitec": "enalapril", "coversyl": "perindopril",
    "tritace": "ramipril", "cozaar": "losartan", "diovan": "valsartan", "atacand": "candesartan",
    "micardis": "telmisartan", "lasix": "furosemide", "aldactone": "spironolactone", "burinex": "bumetanide",
    "capoten": "captopril", "adalat": "nifedipine", "isoptin": "verapamil", "cordarone": "amiodarone",
    "lanoxin": "digoxin", "digoxine": "digoxin", "nitroderm": "nitroglycerin", "sustac": "nitroglycerin",
    "viagra": "sildenafil", "cialis": "tadalafil", "levitra": "vardenafil",
    "ventolin": "salbutamol", "proventil": "salbutamol", "seretide": "fluticasone", "symbicort": "budesonide",
    "pulmicort": "budesonide", "spiriva": "tiotropium", "atrovent": "ipratropium", "flixotide": "fluticasone",
    "singulair": "montelukast",
    "zoloft": "sertraline", "lustral": "sertraline", "prozac": "fluoxetine", "cipralex": "escitalopram",
    "lexapro": "escitalopram", "cipram": "citalopram", "paxil": "paroxetine", "seroxat": "paroxetine",
    "efexor": "venlafaxine", "cymbalta": "duloxetine", "wellbutrin": "bupropion", "mirtazapine": "mirtazapine",
    "xanax": "alprazolam", "valium": "diazepam", "lexotanil": "bromazepam", "ativan": "lorazepam",
    "rivotril": "clonazepam", "stilnox": "zolpidem", "ambien": "zolpidem",
    "tramal": "tramadol", "ultram": "tramadol", "panadol advance": "acetaminophen",
    "flagyl": "metronidazole", "cipro": "ciprofloxacin", "ciprobay": "ciprofloxacin",
    "zithromax": "azithromycin", "klacid": "clarithromycin", "klaricid": "clarithromycin",
    "augmentin": "amoxicillin", "amoxil": "amoxicillin", "zinnat": "cefuroxime", "rocephin": "ceftriaxone",
    "diflucan": "fluconazole", "sporanox": "itraconazole", "nystatin": "nystatin",
    "euthyrox": "levothyroxine", "eltroxin": "levothyroxine", "thyrormone": "levothyroxine",
    "neo-mercazole": "carbimazole", "carbimazole": "carbimazole",
    "losec": "omeprazole", "nexium": "esomeprazole", "controloc": "pantoprazole", "pantoloc": "pantoprazole",
    "zantac": "ranitidine", "motilium": "domperidone", "primperan": "metoclopramide",
    "predsol": "prednisolone", "hostacortin": "prednisolone", "medrol": "methylprednisolone",
    "plaquenil": "hydroxychloroquine", "imuran": "azathioprine", "sandimmun": "cyclosporine",
    "methotrexate": "methotrexate", "methotrexat": "methotrexate", "trexan": "methotrexate",
    "fosamax": "alendronate", "actonel": "risedronate", "caltrate": "calcium carbonate",
    "zyloric": "allopurinol", "allopurinol": "allopurinol", "colchicine": "colchicine",
    "epanutin": "phenytoin", "tegretol": "carbamazepine", "depakine": "valproate", "depakote": "valproate",
    "keppra": "levetiracetam", "lamictal": "lamotrigine", "lyrica": "pregabalin", "neurontin": "gabapentin",
    "imigran": "sumatriptan", "zomig": "zolmitriptan",
    "flomax": "tamsulosin", "proscar": "finasteride", "propecia": "finasteride", "dostinex": "cabergoline",
    "zofran": "ondansetron", "kytril": "granisetron",
}

ARABIC = {
    "وارفارين": "warfarin", "كومادين": "warfarin", "ريفاروكسابان": "rivaroxaban", "ابيكسابان": "apixaban",
    "دابيغاتران": "dabigatran", "هيبارين": "heparin", "اينوكسابارين": "enoxaparin", "كليكسان": "enoxaparin",
    "اسبرين": "aspirin", "كلوبيدوجريل": "clopidogrel", "بلافيكس": "clopidogrel",
    "ايبوبروفين": "ibuprofen", "بروفين": "ibuprofen", "ديكلوفيناك": "diclofenac", "فولتارين": "diclofenac",
    "نابروكسين": "naproxen", "سيليكوكسيب": "celecoxib", "اتوريكوكسيب": "etoricoxib",
    "باراسيتامول": "acetaminophen", "بانادول": "acetaminophen", "اسيتامينوفين": "acetaminophen",
    "ادول": "acetaminophen", "تايلينول": "acetaminophen",
    "ميتفورمين": "metformin", "جلوكوفاج": "metformin", "سيتاجليبتين": "sitagliptin", "جانوفيا": "sitagliptin",
    "جليمبريد": "glimepiride", "اماريل": "glimepiride", "جليكلازيد": "gliclazide", "دياميكرون": "gliclazide",
    "انسولين": "insulin", "لانتوس": "insulin glargine", "نوفورابيد": "insulin aspart",
    "اتورفاستاتين": "atorvastatin", "ليبيتور": "atorvastatin", "سيمفاستاتين": "simvastatin",
    "زوكور": "simvastatin", "روزوفاستاتين": "rosuvastatin", "كريستور": "rosuvastatin",
    "املوديبين": "amlodipine", "نورفاسك": "amlodipine", "بيسوبرولول": "bisoprolol", "كونكور": "bisoprolol",
    "ميتوبرولول": "metoprolol", "اتينولول": "atenolol", "ليزينوبريل": "lisinopril", "زستريل": "lisinopril",
    "اينالابريل": "enalapril", "راميبريل": "ramipril", "بيريندوبريل": "perindopril",
    "لوسارتان": "losartan", "كوزار": "losartan", "فالسارتان": "valsartan", "ديوفان": "valsartan",
    "كانديسارتان": "candesartan", "تلميسارتان": "telmisartan",
    "فوروسيميد": "furosemide", "لازيكس": "furosemide", "سبيرونولاكتون": "spironolactone", "الدكتون": "spironolactone",
    "نيتروغليسرين": "nitroglycerin", "ايزوسوربيد": "isosorbide", "اميودارون": "amiodarone",
    "فيراباميل": "verapamil", "ايزوبتين": "verapamil", "ديجوكسين": "digoxin", "ديجوكسين": "digoxin",
    "سيلدينافيل": "sildenafil", "فياجرا": "sildenafil", "تادالافيل": "tadalafil", "سياليس": "tadalafil",
    "سالبيوتامول": "salbutamol", "فنتولين": "salbutamol", "بوديسونيد": "budesonide", "فلوتيكازون": "fluticasone",
    "مونتيلوكاست": "montelukast", "سينجولير": "montelukast",
    "سيرترالين": "sertraline", "زولوفت": "sertraline", "فلوكسيتين": "fluoxetine", "بروزاك": "fluoxetine",
    "اسيتالوبرام": "escitalopram", "سيبralex": "escitalopram", "سيتالوبرام": "citalopram",
    "باروكسيتين": "paroxetine", "فينلافاكسين": "venlafaxine", "دولوكسيتين": "duloxetine",
    "البرازولام": "alprazolam", "زاناكس": "alprazolam", "ديازيبام": "diazepam", "فاليوم": "diazepam",
    "لورازيبام": "lorazepam", "كلونازيبام": "clonazepam", "زولبيديم": "zolpidem",
    "ترامادول": "tramadol", "ترامال": "tramadol", "مورفين": "morphine", "كودايين": "codeine",
    "فينتانيل": "fentanyl", "ميثادون": "methadone",
    "ميترونيدازول": "metronidazole", "فلاجيل": "metronidazole", "سيبروفلوكساسين": "ciprofloxacin",
    "سيبرو": "ciprofloxacin", "ازيثرومايسين": "azithromycin", "زيثروماكس": "azithromycin",
    "كلاريثروميسين": "clarithromycin", "كلاسيد": "clarithromycin", "اموكسيسيلين": "amoxicillin",
    "اوجمنتين": "amoxicillin", "سيفوروكسيم": "cefuroxime", "زينات": "cefuroxime",
    "فلوكونازول": "fluconazole", "ديفلوكان": "fluconazole", "ايتراكونازول": "itraconazole",
    "ليفوثيروكسين": "levothyroxine", "ايوثيروكس": "levothyroxine", "التروكسين": "levothyroxine",
    "كاربيمازول": "carbimazole", "اوميبرازول": "omeprazole", "لوزيك": "omeprazole", "ايزوميبرازول": "esomeprazole",
    "بانتوبرازول": "pantoprazole", "رانيبيدين": "ranitidine", "دومبيريدون": "domperidone",
    "ميتوكلوبراميد": "metoclopramide", "بريدنيزولون": "prednisolone", "بريدنيزون": "prednisone",
    "ميثيل بريدنيزولون": "methylprednisolone", "هيدروكسي كلوروكين": "hydroxychloroquine",
    "بلاجينيل": "hydroxychloroquine", "ازاثيوبرين": "azathioprine", "سيكلوسبورين": "cyclosporine",
    "ميثوتركسات": "methotrexate", "الندرونات": "alendronate", "فوساماكس": "alendronate",
    "الوبيورينول": "allopurinol", "كولشيسين": "colchicine", "كولشيسين": "colchicine",
    "فينيتوين": "phenytoin", "كاربامازيبين": "carbamazepine", "تيجريتول": "carbamazepine",
    "فالبروات": "valproate", "ديباكين": "valproate", "ليفيتيراسيتام": "levetiracetam", "كيبرا": "levetiracetam",
    "لاموتريجين": "lamotrigine", "بريجابالين": "pregabalin", "جابابنتين": "gabapentin",
    "سوماتريبتان": "sumatriptan", "ايميجران": "sumatriptan", "تامسولوسين": "tamsulosin",
    "فيناستيريد": "finasteride", "اوندانسيترون": "ondansetron", "زوفران": "ondansetron",
    "كابرجولين": "cabergoline", "دوستينكس": "cabergoline", "ايزوتريتينوين": "isotretinoin", "روأكيوتان": "isotretinoin",
    "بريدنيزولون": "prednisolone", "مضاد حيوي": "", "بنادول": "acetaminophen",
}

_AR = re.compile(r"[\u0600-\u06FF]")
_DIACRITICS = re.compile(r"[\u064B-\u065F\u0670\u0640]")
_PARENS = re.compile(r"\([^)]*\)")


def normalize_arabic(text: str) -> str:
    t = _DIACRITICS.sub("", text)
    t = re.sub("[إأآ]", "ا", t).replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"\s+", "", t)


_ARABIC_NORM = {normalize_arabic(k): v for k, v in ARABIC.items() if v}
_ENGLISH = {re.sub(r"[^a-z0-9 ]", "", k): v for k, v in BRANDS.items()}


def canonical(name: str) -> str:
    """Generic English name when we know it, otherwise the name as typed (cleaned)."""
    if not name:
        return ""
    text = str(name).strip()
    if _AR.search(text):
        hit = _ARABIC_NORM.get(normalize_arabic(text))
        if hit:
            return hit
        # an Arabic name we do not know: keep it, but drop the article and diacritics
        return _DIACRITICS.sub("", text)
    low = re.sub(r"[^a-z0-9 ]", " ", text.lower())
    low = re.sub(r"\s+", " ", low).strip()
    if low in _ENGLISH:
        return _ENGLISH[low]
    # "Brufen 600mg" / "Panadol Extra tablets": try the first two words, then the first
    words = low.split()
    for n in (2, 1):
        head = " ".join(words[:n])
        if head in _ENGLISH:
            return _ENGLISH[head]
    return text


def same_drug(a: str, b: str) -> bool:
    ca, cb = canonical(a).lower(), canonical(b).lower()
    if not ca or not cb:
        return False
    if ca == cb:
        return True
    # "insulin glargine" vs "insulin": treat the shared first word as the same family only for insulin
    return ca.split()[0] == cb.split()[0] == "insulin"
