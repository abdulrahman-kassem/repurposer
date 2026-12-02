(() => {
const T = {
  en: {
    eyebrow: "Drug repurposing, from public data",
    title: "Find existing drugs that could help a disease",
    sub: "Type a disease or enter symptoms and vitals. Repurposer ranks approved and clinical-stage drugs by how strongly their targets link to the disease, and shows the evidence behind every lead.",
    tabDisease: "Search a disease", tabSymptoms: "Check symptoms", go: "Find drugs",
    ph: "Try: breast cancer, type 2 diabetes, السكري…", inc: "Also show drugs already tested for this disease",
    ageL: "Age", sexL: "Sex", male: "Male", female: "Female", pregL: "Pregnant", tempL: "Temperature", bpL: "Blood pressure (sys / dia)",
    hrL: "Heart rate", spo2L: "Oxygen saturation", rrL: "Breathing rate", gluL: "Blood sugar", wtL: "Weight", htL: "Height", durL: "Symptoms for",
    symL: "Symptoms (tap all that apply)", chronicL: "Chronic conditions", medsL: "Current medications", allergyL: "Allergies",
    tagsHint: "Type and press Enter to add. Use generic drug names (for example warfarin, ibuprofen) so labels can be checked.",
    assess: "Assess and find drugs", reset: "Clear",
    loading: "Reading Open Targets, ChEMBL and PubMed…",
    disclaimer: "Research and education tool, not medical advice and not a diagnosis. Drug leads come from public databases and are not proof that a drug works for a disease. Never start, stop or change a medicine without a doctor. In an emergency call your local emergency number.",
    sources: "Data: Open Targets Platform · ChEMBL · PubMed (NCBI) · openFDA drug labels",
    searchedAs: "Searched as", targets: "targets scanned", leads: "new leads", cands: "candidate drugs",
    score: "Lead score", scoreHint: "heuristic 0 to 1", newFor: "No clinical record for this disease", testedFor: "Already tested for this disease",
    noInd: "No indication data", ownWarn: "Your own medicines and allergies", ownOk: "Your medicines ({m}) and allergies ({a}): no matches in FDA labels and none of our short list of well-known dangerous pairs. This is not a full interaction check, so ask a pharmacist.",
    papers: "papers on PubMed", noPapers: "no PubMed co-mention", otherInd: "Studied for", acts: "Acts on", also: "Also listed as",
    ot: "Open Targets", chembl: "ChEMBL", pubmed: "PubMed", dailymed: "FDA label",
    none: "No candidates found for this disease.", err: "Something went wrong", didYouMean: "Related diseases",
    ev: { strong: "Strong target evidence", moderate: "Moderate target evidence", weak: "Weak target evidence" },
    proof: ["Open Targets", "ChEMBL", "PubMed", "openFDA"],
    mild: "These results are leads to discuss with a doctor or pharmacist.",
    urgencyEmergency: "Seek emergency care now", urgencyUrgent: "See a doctor today", urgencyRoutine: "No urgent warning signs in what you entered",
    emergencyHelp: "Call your local emergency number or go to the nearest emergency department.",
    possible: "Possible conditions", eduNote: "Educational only. This is a rule-based match between your symptoms and typical symptom lists. It is not a diagnosis and many conditions look alike.",
    match: { strong: "Strong overlap", moderate: "Moderate overlap", weak: "Weak overlap" },
    matched: "Matches", noCond: "Nothing in the built-in list matched well. That does not mean nothing is wrong.",
    childNote: "For children under 12 the heart-rate and breathing ranges are child ranges. Blood pressure, sugar and the rest use adult cut-offs.",
    pregNote: "You said you are pregnant. These leads are not checked for pregnancy safety and some drugs are harmful in pregnancy. Ask a doctor or pharmacist before taking anything.",
    noteProc: "Procedure-only drug", noteArea: "Other disease area", noteCancer: "Cancer chemotherapy",
    noteWithdrawn: "Withdrawn from the market", noteTopical: "Inhaled or topical only", noteSubstance: "Not a repurposing candidate",
    noteHint: { procedure: "Used around procedures (numbing, sedation, imaging) rather than as ongoing treatment, so it is ranked much lower.", other_area: "Its approved uses are in a different disease area, so it is ranked lower.", cancer_drug: "A cancer chemotherapy drug, ranked much lower for a disease that is not cancer.", withdrawn: "This medicine was withdrawn from the market after approval, so it is not a usable lead.", topical: "It is an inhaled or topical product, and this disease is elsewhere in the body, so the shared target is a coincidence.", substance: "A simple substance (a stimulant, a sugar, salt water and the like), not a medicine that could be repurposed." },
    lbl: { allergy: "Allergy warning", interaction: "Possible interaction", contraindication: "Label contraindication", duplicate: "Already taking" },
    labelOk: "Checked against the FDA label: no mention of your medications or allergies. This is text matching, not a guarantee.",
    labelNo: "No FDA label found for this name, so medications and allergies were not checked.",
    needInput: "Enter at least one vital sign or symptom.", needQuery: "Type a disease name first, for example asthma.",
    wakeStart: "Waking the server up. The free host sleeps when nobody uses it, so this can take up to a minute…",
    wakeReady: "Ready.", wakeSlow: "Still starting up. Free hosting needs up to a minute after a quiet spell. Your search will run as soon as it is ready.",
    retry: "Try again", offline: "Could not reach the server. Check your connection and try again.",
    slowData: "The public data sources are slow right now. Still working…",
    stale: "Showing a saved copy because the data source is not answering right now.",
    dirOk: "Direction matches", dirMixed: "Direction mixed", dirOpp: "Direction conflict", dirUnk: "Direction unconfirmed",
    dirHint: { consistent: "This drug pushes its target the same way as drugs already used for this disease.", mixed: "Drugs used for this disease push this target both ways, so this lead is ranked lower.", opposite: "This drug pushes its target the opposite way to drugs used for this disease, so it is ranked much lower.", unverified: "No drug used for this disease shows which way helps on this target.", unknown: "The way this drug acts on its target is not clear in the data." },
    flagged: "ranked lower for direction", mech: "How it works", labelEn: "Label text is in English.",
    mt: "Machine translated from English.", srcEn: "Description from the source, in English.",
    privH: "Privacy: nothing you enter is stored", priv: "Repurposer has no accounts and no database. What you type (disease names, vitals, symptoms, medicines, allergies) is used to answer your request and then forgotten. It is not saved, sold or used for ads, and the app keeps no log of it. To answer, the server sends the disease or drug names to public databases: Open Targets, PubMed and openFDA, and in Arabic mode public disease text to a translation service. The hosting provider (Render) may keep standard technical logs. Your language and theme choice stay in your own browser.",
    code: "Source code on GitHub", skip: "Skip to content", loadingAssess: "Checking your inputs and reading public databases…",
    examples: ["Breast cancer", "Type 2 diabetes", "Alzheimer disease", "Asthma", "السكري", "سرطان الرئة"],
  },
  ar: {
    eyebrow: "إعادة توظيف الأدوية من بيانات عامة",
    title: "اعثر على أدوية موجودة قد تفيد مرضاً ما",
    sub: "اكتب اسم مرض أو أدخل الأعراض والعلامات الحيوية. يرتب Repurposer الأدوية المعتمدة وتحت التجارب حسب قوة ارتباط أهدافها بالمرض، ويعرض الدليل وراء كل فكرة.",
    tabDisease: "ابحث عن مرض", tabSymptoms: "افحص الأعراض", go: "ابحث عن أدوية",
    ph: "جرّب: سرطان الثدي، السكري، Asthma…", inc: "اعرض أيضاً الأدوية التي سبق اختبارها لهذا المرض",
    ageL: "العمر", sexL: "النوع", male: "ذكر", female: "أنثى", pregL: "حامل", tempL: "الحرارة", bpL: "ضغط الدم (انقباضي / انبساطي)",
    hrL: "ضربات القلب", spo2L: "تشبع الأكسجين", rrL: "معدل التنفس", gluL: "سكر الدم", wtL: "الوزن", htL: "الطول", durL: "مدة الأعراض",
    symL: "الأعراض (اختر كل ما ينطبق)", chronicL: "أمراض مزمنة", medsL: "الأدوية الحالية", allergyL: "الحساسية",
    tagsHint: "اكتب واضغط Enter للإضافة. استخدم الاسم العلمي للدواء (مثل warfarin أو ibuprofen) ليمكن فحص النشرة.",
    assess: "قيّم وابحث عن أدوية", reset: "مسح",
    loading: "جارٍ القراءة من Open Targets وChEMBL وPubMed…",
    disclaimer: "أداة للبحث والتعليم، وليست نصيحة طبية ولا تشخيصاً. أفكار الأدوية مصدرها قواعد بيانات عامة وليست دليلاً على أن الدواء ينفع المرض. لا تبدأ دواءً ولا توقفه ولا تغيّره دون طبيب. في الطوارئ اتصل برقم الطوارئ المحلي.",
    sources: "المصادر: Open Targets Platform · ChEMBL · PubMed (NCBI) · نشرات أدوية openFDA",
    searchedAs: "تم البحث عن", targets: "هدف تم فحصه", leads: "فكرة جديدة", cands: "دواء مرشح",
    score: "درجة الفكرة", scoreHint: "تقدير من 0 إلى 1", newFor: "لا يوجد سجل سريري لهذا المرض", testedFor: "سبق اختباره لهذا المرض",
    noInd: "لا توجد بيانات دواعٍ", ownWarn: "أدويتك وحساسيتك", ownOk: "أدويتك ({m}) وحساسيتك ({a}): لا تطابق في نشرات FDA ولا في قائمتنا القصيرة للتداخلات الخطيرة المعروفة. هذا ليس فحص تداخلات كامل، اسأل الصيدلي.",
    papers: "بحث في PubMed", noPapers: "لا ذكر مشترك في PubMed", otherInd: "يُدرس لـ", acts: "يعمل على", also: "يظهر أيضاً باسم",
    ot: "Open Targets", chembl: "ChEMBL", pubmed: "PubMed", dailymed: "نشرة FDA",
    none: "لا توجد أدوية مرشحة لهذا المرض.", err: "حدث خطأ", didYouMean: "أمراض مرتبطة",
    ev: { strong: "دليل قوي على الهدف", moderate: "دليل متوسط على الهدف", weak: "دليل ضعيف على الهدف" },
    proof: ["Open Targets", "ChEMBL", "PubMed", "openFDA"],
    mild: "هذه أفكار للنقاش مع طبيب أو صيدلي.",
    urgencyEmergency: "اطلب رعاية طارئة الآن", urgencyUrgent: "قابل طبيباً اليوم", urgencyRoutine: "لا توجد علامات خطر عاجلة فيما أدخلته",
    emergencyHelp: "اتصل برقم الطوارئ أو اذهب لأقرب قسم طوارئ.",
    possible: "حالات محتملة", eduNote: "للتعليم فقط. هذا تطابق بالقواعد بين أعراضك وقوائم الأعراض المعتادة، وليس تشخيصاً، وكثير من الحالات تتشابه.",
    match: { strong: "تطابق قوي", moderate: "تطابق متوسط", weak: "تطابق ضعيف" },
    matched: "المطابق", noCond: "لم يتطابق شيء جيداً في القائمة المدمجة. هذا لا يعني أن كل شيء سليم.",
    childNote: "للأطفال أقل من 12 سنة تُستخدم معدلات ضربات القلب والتنفس الخاصة بالأطفال. الضغط والسكر وباقي القيم بحدود البالغين.",
    pregNote: "ذكرت أنك حامل. هذه الأفكار لم تُفحص من حيث السلامة في الحمل، وبعض الأدوية تضر في الحمل. اسأل طبيباً أو صيدلياً قبل تناول أي شيء.",
    noteProc: "دواء يُستخدم في الإجراءات", noteArea: "مجال مرضى مختلف", noteCancer: "علاج كيميائي للسرطان",
    noteWithdrawn: "مسحوب من السوق", noteTopical: "استنشاق أو موضعي فقط", noteSubstance: "ليس مرشحاً لإعادة التوظيف",
    noteHint: { procedure: "يُستخدم حول الإجراءات الطبية (تخدير أو تصوير) وليس كعلاج مستمر، لذلك رُتّب أقل بكثير.", other_area: "استخداماته المعتمدة في مجال مرضى مختلف، لذلك رُتّب أقل.", cancer_drug: "دواء كيميائي للسرطان، رُتّب أقل بكثير لمرض ليس سرطاناً.", withdrawn: "هذا الدواء سُحب من السوق بعد اعتماده، فهو ليس فرصة قابلة للاستخدام.", topical: "دواء استنشاق أو موضعي، والمرض في مكان آخر من الجسم، فالتقاء الهدف مصادفة.", substance: "مادة بسيطة (منبّه أو سكر أو محلول ملح)، وليست دواءً قابلاً لإعادة التوظيف." },
    lbl: { allergy: "تحذير حساسية", interaction: "تداخل محتمل", contraindication: "مانع استعمال في النشرة", duplicate: "تتناوله بالفعل" },
    labelOk: "تم الفحص مقابل نشرة FDA: لا ذكر لأدويتك أو حساسيتك. هذا مطابقة نصوص وليس ضماناً.",
    labelNo: "لا توجد نشرة FDA لهذا الاسم، لذلك لم تُفحص الأدوية والحساسية.",
    needInput: "أدخل علامة حيوية أو عرضاً واحداً على الأقل.", needQuery: "اكتب اسم مرض أولاً، مثلاً: الربو.",
    wakeStart: "جارٍ تشغيل الخادم. الاستضافة المجانية تنام عند عدم الاستخدام، لذلك قد يستغرق الأمر حتى دقيقة…",
    wakeReady: "جاهز.", wakeSlow: "ما زال الخادم يبدأ. الاستضافة المجانية تحتاج حتى دقيقة بعد فترة هدوء. سينفَّذ بحثك فور الجاهزية.",
    retry: "حاول مرة أخرى", offline: "تعذر الوصول إلى الخادم. تحقق من الاتصال وحاول مرة أخرى.",
    slowData: "مصادر البيانات العامة بطيئة الآن. ما زلنا نعمل…",
    stale: "نعرض نسخة محفوظة لأن مصدر البيانات لا يرد الآن.",
    dirOk: "الاتجاه متوافق", dirMixed: "اتجاه مختلط", dirOpp: "تعارض في الاتجاه", dirUnk: "الاتجاه غير مؤكد",
    dirHint: { consistent: "هذا الدواء يدفع هدفه في نفس اتجاه الأدوية المستخدمة فعلاً لهذا المرض.", mixed: "الأدوية المستخدمة لهذا المرض تدفع هذا الهدف في الاتجاهين، لذلك رُتّبت هذه الفكرة أقل.", opposite: "هذا الدواء يدفع هدفه عكس اتجاه الأدوية المستخدمة لهذا المرض، لذلك رُتّب أقل بكثير.", unverified: "لا يوجد دواء مستخدم لهذا المرض يبيّن أي اتجاه ينفع على هذا الهدف.", unknown: "طريقة تأثير هذا الدواء على هدفه غير واضحة في البيانات." },
    flagged: "رُتّبت أقل بسبب الاتجاه", mech: "طريقة عمله", labelEn: "نص النشرة بالإنجليزية.",
    mt: "ترجمة آلية من الإنجليزية.", srcEn: "الوصف من المصدر بالإنجليزية.",
    privH: "الخصوصية: لا نحفظ أي شيء تدخله", priv: "لا يوجد في Repurposer حسابات ولا قاعدة بيانات. ما تكتبه (أسماء الأمراض، العلامات الحيوية، الأعراض، الأدوية، الحساسية) يُستخدم للرد على طلبك ثم يُنسى. لا يُحفظ ولا يُباع ولا يُستخدم في إعلانات، والتطبيق لا يسجّله. للرد، يرسل الخادم أسماء الأمراض أو الأدوية إلى قواعد بيانات عامة: Open Targets وPubMed وopenFDA، وفي الوضع العربي يرسل نصوصاً عامة عن الأمراض إلى خدمة ترجمة. قد يحتفظ مزود الاستضافة (Render) بسجلات تقنية معتادة. اختيار اللغة والمظهر يبقى في متصفحك فقط.",
    code: "الكود المصدري على GitHub", skip: "تخطَّ إلى المحتوى", loadingAssess: "جارٍ فحص مدخلاتك وقراءة قواعد البيانات العامة…",
    examples: ["سرطان الثدي", "السكري", "الزهايمر", "الربو", "Type 2 diabetes", "Lung cancer"],
  },
};
let lang = localStorage.getItem("lang") || (navigator.language || "").startsWith("ar") ? "ar" : "en";
if (localStorage.getItem("lang")) lang = localStorage.getItem("lang");
let symptoms = [];
const tags = { chronic: [], meds: [], allergy: [] };
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const t = () => T[lang];
const num = (id) => { const v = $(id).value; return v === "" ? null : Number(v); };

let applyLang = function () {
  const L = t();
  document.documentElement.lang = lang; document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  $("#lang").textContent = lang === "ar" ? "English" : "العربية";
  const map = { "t-eyebrow": "eyebrow", "t-title": "title", "t-sub": "sub", "tab-disease": "tabDisease", "tab-symptoms": "tabSymptoms", "t-go": "go", "t-inc": "inc",
    "l-age": "ageL", "l-sex": "sexL", "o-male": "male", "o-female": "female", "l-temp": "tempL", "l-bp": "bpL", "l-hr": "hrL", "l-spo2": "spo2L", "l-rr": "rrL", "l-glu": "gluL",
    "l-wt": "wtL", "l-ht": "htL", "l-dur": "durL", "l-symptoms": "symL", "l-chronic": "chronicL", "l-meds": "medsL", "l-allergy": "allergyL", "t-tags-hint": "tagsHint",
    "t-assess": "assess", "t-reset": "reset", "l-preg": "pregL", "t-disc": "disclaimer", "t-src": "sources", "t-priv-h": "privH", "t-priv": "priv", "t-code": "code" };
  for (const [id, k] of Object.entries(map)) document.getElementById(id).textContent = L[k];
  $("#q").placeholder = L.ph; $("#q").setAttribute("aria-label", L.tabDisease); document.querySelector(".skip").textContent = L.skip;
  if (!$("#q-err").classList.contains("hidden")) $("#q-err").textContent = L.needQuery;
  $("#proof").innerHTML = L.proof.map((x) => `<li>${esc(x)}</li>`).join("");
  $("#examples").innerHTML = L.examples.map((e) => `<button type="button">${esc(e)}</button>`).join("");
  renderChips();
  if (last) render(last);
};

let symList = [];
async function loadSymptoms() { symList = await (await fetch("/api/symptoms")).json(); renderChips(); }
function renderChips() {
  $("#chips").innerHTML = symList.map((s) => `<button type="button" class="chip ${s.red ? "red" : ""} ${symptoms.includes(s.key) ? "on" : ""}" data-k="${s.key}" aria-pressed="${symptoms.includes(s.key)}">${esc(s[lang])}</button>`).join("");
}
$("#chips").addEventListener("click", (e) => {
  const b = e.target.closest(".chip"); if (!b) return; const k = b.dataset.k;
  symptoms = symptoms.includes(k) ? symptoms.filter((x) => x !== k) : [...symptoms, k]; b.classList.toggle("on"); b.setAttribute("aria-pressed", symptoms.includes(k));
});

document.querySelectorAll(".tags").forEach((box) => {
  const name = box.dataset.name, input = box.querySelector("input");
  const draw = () => { box.querySelectorAll(".tag").forEach((n) => n.remove());
    tags[name].forEach((v, i) => { const s = document.createElement("span"); s.className = "tag"; s.textContent = v;
      const x = document.createElement("b"); x.textContent = "×"; x.onclick = () => { tags[name].splice(i, 1); draw(); }; s.append(x); box.insertBefore(s, input); }); };
  const add = () => { const v = input.value.trim().replace(/,$/, ""); if (v && !tags[name].includes(v)) tags[name].push(v); input.value = ""; draw(); };
  input.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === ",") { e.preventDefault(); add(); } else if (e.key === "Backspace" && !input.value) { tags[name].pop(); draw(); } });
  input.addEventListener("blur", add);
  box.addEventListener("reset-tags", () => { tags[name] = []; draw(); });
});

document.querySelectorAll(".tab").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll(".tab").forEach((x) => { x.classList.toggle("active", x === b); x.setAttribute("aria-selected", x === b); });
  $("#panel-disease").classList.toggle("hidden", b.dataset.tab !== "disease");
  $("#panel-symptoms").classList.toggle("hidden", b.dataset.tab !== "symptoms");
  $("#out").innerHTML = ""; last = null;
}));

const skeleton = (msg) => `<p class="matched" id="load-msg">${esc(msg || t().loading)}</p>` + '<div class="skeleton"></div>'.repeat(3);
const bar = (v) => `<div class="bar"><i style="width:${Math.round(v * 100)}%"></i></div>`;

const TYPES = { "Small molecule": "جزيء صغير", Antibody: "جسم مضاد", Protein: "بروتين", Enzyme: "إنزيم", Oligonucleotide: "قليل النوكليوتيد", "Cell therapy": "علاج خلوي", "Gene therapy": "علاج جيني", Vaccine: "لقاح" };
const drugType = (x) => (lang === "ar" && TYPES[x]) || x || "";
function candidate(c, i) {
  const L = t();
  const stage = c.stage_label[lang];
  const approved = c.max_stage === "APPROVAL" || c.max_stage === "PHASE_4";
  const targets = c.targets.map((x) => `<a class="tbar" href="${esc(x.url)}" target="_blank" rel="noopener" title="${esc(x.name)}"><b>${esc(x.symbol)}</b><span><i style="width:${Math.round(x.association * 100)}%"></i></span><em>${x.association.toFixed(2)}</em></a>`).join("");
  const pct = Math.min(99, Math.floor(c.score * 100)), len = (pct / 100) * 2 * Math.PI * 30;
  const ring = `<div class="ring" role="img" aria-label="${esc(L.score)} ${pct} ${esc(L.scoreHint)}" title="${esc(L.scoreHint)}"><svg width="76" height="76" viewBox="0 0 76 76"><circle class="bgc" cx="38" cy="38" r="30"/><circle class="fg" cx="38" cy="38" r="30" style="--len:${len.toFixed(1)}"/></svg><b>${pct}</b></div>`;
  const papers = c.pubmed_count == null ? "" : `<a href="${esc(c.pubmed_url)}" target="_blank" rel="noopener">${c.pubmed_count > 0 ? c.pubmed_count + " " + esc(c.pubmed_count === 1 && lang === "en" ? "paper on PubMed" : L.papers) : esc(L.noPapers)}</a>`;
  let safety = "";
  if (c.safety) {
    if (!c.safety.label_found) safety = `<div class="okcheck">${esc(L.labelNo)}</div>`;
    else if (!c.safety.warnings.length) safety = `<div class="okcheck">${esc(L.labelOk)}</div>`;
    else safety = c.safety.warnings.map((w) => `<div class="warn"><b>${esc(L.lbl[w.type] || w.type)}: ${esc(w.term)}</b><small dir="ltr">${esc(w.snippet)}</small>${lang === "ar" ? `<small>${esc(L.labelEn)}</small>` : ""}</div>`).join("");
  }
  const dir = c.direction || {};
  const dmap = { consistent: ["ok", L.dirOk], mixed: ["warnb", L.dirMixed], opposite: ["warnb", L.dirOpp], unverified: ["", L.dirUnk], unknown: ["", L.dirUnk] };
  const [dcls, dtxt] = dmap[dir.status] || ["", ""];
  const dbadge = dir.status ? `<span class="badge ${dcls}" title="${esc(L.dirHint[dir.status] || "")}">${esc(dtxt)}</span>` : "";
  const noteNames = { procedure: L.noteProc, other_area: L.noteArea, cancer_drug: L.noteCancer,
    withdrawn: L.noteWithdrawn, topical: L.noteTopical, substance: L.noteSubstance };
  const nbadges = (c.class_notes || []).map((k) => noteNames[k] ? `<span class="badge warnb" title="${esc((L.noteHint || {})[k] || "")}">${esc(noteNames[k])}</span>` : "").join("");
  const mechs = (lang === "ar" && c.mechanisms_ar ? c.mechanisms_ar : c.mechanisms || []).slice(0, 2);
  const inds = (lang === "ar" && c.other_indications_ar) || c.other_indications;
  const warnDir = dir.status === "opposite" || dir.status === "mixed" ? `<div class="warn dirwarn"><b>${esc(dtxt)}</b><small>${esc(L.dirHint[dir.status])}</small></div>` : "";
  return `<article class="card cand" style="animation-delay:${Math.min(i, 8) * 70}ms">
    <div class="cand-top"><div class="title"><div class="rank">${i + 1}</div><div><h3>${esc(c.name)}</h3>
      <div class="meta"><span class="badge ${approved ? "ok" : ""}">${esc(stage)}</span><span class="badge">${esc(drugType(c.drug_type))}</span><span class="badge ${c.evidence === "strong" ? "ok" : ""}">${esc(L.ev[c.evidence])}</span>${dbadge}${nbadges}
      <span class="badge ${c.already_tested ? "tested" : c.has_indication_data === false ? "nodata" : "new"}">${esc(c.already_tested ? L.testedFor : c.has_indication_data === false ? L.noInd : L.newFor)}</span></div></div></div>
      ${ring}</div>
    <p class="reason">${esc(c.reason[lang])}</p>${warnDir}
    ${mechs.length ? `<p class="also"><b>${esc(L.mech)}:</b> <span dir="auto">${esc(mechs.join("; "))}</span></p>` : ""}
    <div class="tlabel">${esc(L.acts)}</div><div class="tbars">${targets}</div>
    ${c.other_indications.length ? `<p class="also">${esc(L.otherInd)}: <span dir="auto">${esc(inds.join(lang === "ar" ? "، " : ", "))}</span></p>` : ""}
    ${c.also_listed_as ? `<p class="also">${esc(L.also)}: ${esc(c.also_listed_as.join(", "))}</p>` : ""}
    ${safety}
    <div class="links"><a href="${esc(c.opentargets_url)}" target="_blank" rel="noopener">${esc(L.ot)}</a><a href="${esc(c.chembl_url)}" target="_blank" rel="noopener">${esc(L.chembl)}</a>${papers}
      ${c.safety && c.safety.label_url ? `<a href="${esc(c.safety.label_url)}" target="_blank" rel="noopener">${esc(L.dailymed)}</a>` : ""}</div>
  </article>`;
}

function diseaseBlock(r) {
  const L = t(), d = r.disease;
  const searched = r.searched_as.toLowerCase() !== r.query.toLowerCase() ? `<span class="stat">${esc(L.searchedAs)}: <b>${esc(r.searched_as)}</b></span>` : "";
  const ar = lang === "ar";
  const nm = (ar && d.name_ar) || d.name, raw = (ar && d.description_ar) || d.description || "";
  const note = ar && d.description_ar ? L.mt : ar && d.description ? L.srcEn : "";
  const flagged = r.counts.direction_flagged ? `<span class="stat"><b>${r.counts.direction_flagged}</b> ${esc(L.flagged)}</span>` : "";
  return `<div class="card summary"><h2>${esc(nm)}${ar && d.name_ar && d.name_ar !== d.name ? ` <small class="en" dir="ltr">${esc(d.name)}</small>` : ""}</h2><p dir="auto">${esc(raw.slice(0, 300))}${raw.length > 300 ? "…" : ""}</p>${note ? `<p class="mt">${esc(note)}</p>` : ""}
    <div class="stats">${searched}<span class="stat"><b>${d.targets_scanned}</b> ${esc(L.targets)}</span><span class="stat"><b>${r.counts.candidates_total}</b> ${esc(L.cands)}</span><span class="stat"><b>${r.counts.new_for_disease}</b> ${esc(L.leads)}</span>${flagged}
    <a class="stat" href="${esc(d.url)}" target="_blank" rel="noopener">Open Targets ↗</a></div></div>`;
}

function renderDisease(r) {
  const L = t();
  $("#out").innerHTML = (r.stale ? `<div class="edu">${esc(L.stale)}</div>` : "") + (r.caution ? `<div class="warn"><small>${esc(r.caution[lang])}</small></div>` : "") + diseaseBlock(r) + `<div class="edu">${esc(L.mild)}</div>` +
    (r.results.length ? `<div class="list">${r.results.map(candidate).join("")}</div>` : `<div class="card summary">${esc(L.none)}</div>`);
}

function renderAssess(r) {
  const L = t();
  const flags = r.flags.filter((f) => f.level !== "note"), notes = r.flags.filter((f) => f.level === "note");
  const head = { emergency: L.urgencyEmergency, urgent: L.urgencyUrgent, routine: L.urgencyRoutine }[r.urgency];
  let h = `<div class="banner ${r.urgency}" role="alert"><h3>${esc(head)}</h3>${r.urgency === "emergency" ? `<div>${esc(L.emergencyHelp)}</div>` : ""}
    ${flags.length ? `<ul>${flags.map((f) => `<li>${esc(f[lang])}</li>`).join("")}</ul>` : ""}</div>`;
  if (notes.length || r.bmi || r.child_note) h += `<div class="edu">${notes.map((f) => esc(f[lang])).join(" · ")}${r.child_note ? "<br>" + esc(L.childNote) : ""}</div>`;
  if (r.pregnancy_note) h += `<div class="warn"><b>${esc(L.pregL)}</b><small>${esc(L.pregNote)}</small></div>`;
  const mc = r.medication_checks;
  if (mc && (mc.medications.length || mc.allergies.length)) {
    const w = mc.warnings || [];
    h += w.length
      ? `<div class="warn"><b>${esc(L.ownWarn)}</b>${w.map((x) => `<small>${esc(L.lbl[x.type] || x.type)}: ${esc(x.drug)} + ${esc(x.term)}: ${esc(x["snippet_" + lang] || x.snippet)}</small>`).join("")}</div>`
      : `<div class="okcheck">${esc(L.ownOk.replace("{m}", mc.medications.join(", ") || "-").replace("{a}", mc.allergies.join(", ") || "-"))}</div>`;
  }
  h += `<h2 style="margin:22px 0 8px">${esc(L.possible)}</h2><div class="edu">${esc(L.eduNote)}</div>`;
  if (!r.conditions.length) h += `<div class="card summary">${esc(L.noCond)}</div>`;
  r.conditions.forEach((c) => {
    const ms = c.matched_symptoms.map((s) => s[lang]).join(", "), mv = c.matched_vitals.map((v) => v[lang]).join(" ");
    h += `<div class="cond"><div class="cond-h"><h2>${esc(c.name[lang])}</h2><span class="badge ${c.match === "strong" ? "new" : ""}">${esc(L.match[c.match])}</span></div>
      <p class="matched">${esc(L.matched)}: ${esc([ms, mv].filter(Boolean).join(" · "))}</p>`;
    const rp = c.repurposing;
    if (rp && rp.skipped) h += `<div class="edu">${esc(rp.note[lang])}</div>`;
    else if (rp && rp.results) h += `<div class="list">${rp.results.slice(0, 4).map(candidate).join("")}</div>`;
    else h += `<div class="err">${esc((rp && rp.error) || L.err)}</div>`;
    h += "</div>";
  });
  $("#out").innerHTML = h;
}

let last = null, lastKind = null;
function render(r) { r.__kind === "assess" ? renderAssess(r) : renderDisease(r); }
async function call(url, opts) {
  const ctl = new AbortController(); const timer = setTimeout(() => ctl.abort(), 120000);
  let res;
  try { res = await fetch(url, { ...opts, signal: ctl.signal }); }
  catch (e) { throw new Error(t().offline); }
  finally { clearTimeout(timer); }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : t().err);
  return data;
}
let lastFn = null, lastBtn = null, runId = 0;
async function run(fn, btn, opts = {}) {
  const my = ++runId; lastFn = fn; lastBtn = btn;
  $("#out").innerHTML = skeleton(opts.msg); btn.disabled = true;
  const t1 = setTimeout(() => { const m = $("#load-msg"); if (my === runId && m) m.textContent = t().slowData; }, 7000);
  const t2 = setTimeout(() => { const m = $("#load-msg"); if (my === runId && m) m.textContent = t().wakeSlow; }, 25000);
  try { const r = await fn(); if (my !== runId) return; last = r; render(last); if (!opts.quiet) { $("#out").scrollIntoView({ behavior: "smooth", block: "start" }); $("#out").focus({ preventScroll: true }); } }
  catch (e) {
    if (my !== runId) return;
    last = null;
    $("#out").innerHTML = `<div class="err" role="alert"><p>${esc(e.message)}</p><button type="button" class="btn ghost" id="retry">${esc(t().retry)}</button></div>`;
    $("#retry").addEventListener("click", () => run(fn, btn));
  }
  finally { clearTimeout(t1); clearTimeout(t2); if (my === runId) btn.disabled = false; }
}
const diseaseFn = (q) => async () => { const r = await call(`/api/repurpose?q=${encodeURIComponent(q)}&limit=15&include_tested=${$("#inc-tested").checked}&lang=${lang}`); r.__kind = "disease"; return r; };
function showQErr(on) { const el = $("#q-err"); el.classList.toggle("hidden", !on); el.textContent = on ? t().needQuery : ""; $("#q").setAttribute("aria-invalid", on ? "true" : "false"); }
$("#search-form").addEventListener("submit", (e) => { e.preventDefault();
  const q = $("#q").value.trim();
  if (q.length < 2) { showQErr(true); $("#q").focus(); return; }
  showQErr(false);
  history.replaceState(null, "", "?q=" + encodeURIComponent(q) + (lang === "ar" ? "&lang=ar" : ""));
  run(diseaseFn(q), e.submitter || $("#t-go")); });
$("#q").addEventListener("input", () => showQErr(false));
$("#examples").addEventListener("click", (e) => { const b = e.target.closest("button"); if (!b) return; $("#q").value = b.textContent; $("#search-form").requestSubmit(); });
$("#sx-form").addEventListener("submit", (e) => { e.preventDefault();
  let temp = num("#temp"); if (temp != null && $("#temp-u").value === "°F") temp = Math.round(((temp - 32) * 5 / 9) * 10) / 10;
  let glu = num("#glu"); if (glu != null && $("#glu-u").value === "mmol/L") glu = Math.round(glu * 18.016);
  const body = { age: num("#age"), sex: $("#sex").value || null, pregnant: $("#preg").checked, temperature_c: temp, systolic: num("#sys"), diastolic: num("#dia"), heart_rate: num("#hr"), spo2: num("#spo2"),
    resp_rate: num("#rr"), glucose_mgdl: glu, weight_kg: num("#wt"), height_cm: num("#ht"), duration_days: Number($("#dur").value) || null, symptoms, chronic: tags.chronic, medications: tags.meds, allergies: tags.allergy };
  if ((body.systolic == null) !== (body.diastolic == null)) { body.systolic = body.diastolic = null; }
  const hasAny = Object.entries(body).some(([k, v]) => (Array.isArray(v) ? v.length : v != null && v !== ""));
  if (!hasAny) { $("#out").innerHTML = `<div class="err" role="alert">${esc(t().needInput)}</div>`; return; }
  run(async () => { const r = await call("/api/assess?lang=" + lang, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }); r.__kind = "assess"; return r; }, $("#t-assess"), { msg: t().loadingAssess }); });
$("#sx-form").addEventListener("reset", () => { symptoms = []; setTimeout(renderChips); document.querySelectorAll(".tags").forEach((b) => b.dispatchEvent(new Event("reset-tags"))); $("#out").innerHTML = ""; last = null; });
$("#lang").addEventListener("click", () => {
  lang = lang === "ar" ? "en" : "ar"; localStorage.setItem("lang", lang); applyLang();
  // Arabic results carry translated database text, so fetch them again in the new language (served fast from cache).
  if (last && lastFn && lastBtn) { const q = $("#q").value.trim(); const fn = last.__kind === "disease" && q ? diseaseFn(last.query || q) : lastFn; run(fn, lastBtn, { quiet: true }); }
});
const ICONS = { "l-age": "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0", "l-temp": "M14 14.8V5a2 2 0 1 0-4 0v9.8a4 4 0 1 0 4 0z", "l-bp": "M3 12h4l2-6 4 12 2-6h6", "l-hr": "M20.8 5.6a5.5 5.5 0 0 0-7.8 0L12 6.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 22l8.8-8.6a5.5 5.5 0 0 0 0-7.8z", "l-spo2": "M12 2.7s6 6.3 6 11a6 6 0 0 1-12 0c0-4.7 6-11 6-11z", "l-rr": "M17.7 7.7A2.5 2.5 0 1 1 19 12H2M9.6 4.6A2 2 0 1 1 11 8H2M12.6 19.4A2 2 0 1 0 14 16H2", "l-glu": "M7 3h10l-1 6a4 4 0 0 1-8 0zM12 13v8M8 21h8", "l-wt": "M6 3h12l3 18H3zM12 8v4", "l-ht": "M12 3v18M8 7l4-4 4 4M8 17l4 4 4-4", "l-dur": "M12 6v6l4 2M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z", "l-sex": "M12 14a5 5 0 1 0 0-10 5 5 0 0 0 0 10zM12 14v7M9 18h6", "l-rr2": "" };
for (const [id, d] of Object.entries(ICONS)) { if (!d) continue; const el = document.getElementById(id); el.insertAdjacentHTML("beforebegin", ""); el.dataset.icon = d; }
function decorate() { for (const [id, d] of Object.entries(ICONS)) { const el = document.getElementById(id); if (el && d && !el.querySelector("svg")) el.insertAdjacentHTML("afterbegin", `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="${d}"/></svg>`); } }
const _apply = applyLang;
applyLang = function () { _apply(); decorate(); $("#dur-v").textContent = $("#dur").value === "0" ? "-" : $("#dur").value + (lang === "ar" ? " يوم" : " d"); };
$("#dur").addEventListener("input", () => { $("#dur-v").textContent = $("#dur").value === "0" ? "-" : $("#dur").value + (lang === "ar" ? " يوم" : " d"); });
function setTheme(th) { document.documentElement.dataset.theme = th; localStorage.setItem("theme", th); $("#ic-moon").classList.toggle("hidden", th === "dark"); $("#ic-sun").classList.toggle("hidden", th !== "dark"); }
$("#theme").addEventListener("click", () => setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));
setTheme(document.documentElement.dataset.theme);
applyLang(); loadSymptoms();

// Cold start: the free host sleeps when idle. Ping the app and say so if it is slow to answer.
(function warm() {
  const el = $("#wake"); const t0 = Date.now(); let shown = false;
  const timer = setTimeout(() => { shown = true; el.textContent = t().wakeStart; el.classList.remove("hidden"); }, 2500);
  const done = () => { clearTimeout(timer); if (shown) { el.textContent = t().wakeReady; setTimeout(() => el.classList.add("hidden"), 1800); } };
  const ping = (n) => fetch("/api/health", { cache: "no-store" }).then((r) => { if (!r.ok) throw 0; done(); })
    .catch(() => { if (n < 20) setTimeout(() => ping(n + 1), 3000); else done(); });
  ping(0);
})();
// Shareable link: /?q=asthma runs the search on load.
const qpLang = new URLSearchParams(location.search).get("lang");
if (qpLang === "ar" || qpLang === "en") { lang = qpLang; localStorage.setItem("lang", lang); applyLang(); }
const qp = new URLSearchParams(location.search).get("q");
if (qp && qp.trim().length >= 2) { $("#q").value = qp.trim(); run(diseaseFn(qp.trim()), $("#t-go"), { quiet: true }); }
})();
