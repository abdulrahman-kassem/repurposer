# Repurposer

Find existing drugs that could help a disease. Type a disease in English or Arabic, or enter symptoms and vitals, and Repurposer returns ranked drug leads with a plain-language reason, the evidence, and links to the sources.

Built on public data: [Open Targets Platform](https://platform.opentargets.org) (which integrates ChEMBL), [PubMed](https://pubmed.ncbi.nlm.nih.gov) and [openFDA drug labels](https://open.fda.gov/apis/drug/label/). No API keys needed.

![Repurposer home, dark](docs/home-dark-en.png)

![Results](docs/results-dark-en.png)

> Research and education tool. Not medical advice, not a diagnosis, and a lead is not proof that a drug works.

## What it does

**Search a disease** (English or Arabic)
1. Resolves the name to a disease in Open Targets (Arabic names are mapped through a built-in list of about 80 common diseases).
2. Pulls the top disease-associated targets (proteins) and every drug in clinical development against them.
3. Removes drugs already tested for the disease or its subtypes, so what is left are repurposing leads.
4. Ranks them, explains each one in English and Arabic, and adds a PubMed paper count for the drug and disease pair.

**Check symptoms**
Enter age, sex, temperature, blood pressure, heart rate, oxygen saturation, breathing rate, blood sugar, weight and height, symptoms, how long they have lasted, chronic conditions, medications and allergies.
- Red-flag rules show an emergency or same-day warning for dangerous vitals and symptoms (for example oxygen under 90%, chest pain with breathlessness, stroke signs).
- A rule-based matcher lists conditions whose typical symptoms overlap yours (about 25 common conditions). It never gives a probability or a diagnosis.
- For non-infectious matches it runs the same repurposing search, then checks each drug's FDA label for your medications and allergies.

| Symptom form | Result |
|---|---|
| ![form](docs/symptoms-form-dark.png) | ![result](docs/symptoms-result-dark.png) |

Arabic (right to left) and light/dark themes:

![Arabic, light](docs/results-light-ar.png)

Mobile, light and dark:

<img src="docs/mobile-results-dark-en.png" width="260"> <img src="docs/mobile-light-ar.png" width="260">

## How the ranking works

```
score = strongest target-disease association (0 to 1, from Open Targets)
        x small bonus for extra linked targets (up to +20%)
        x clinical stage weight (approved 1.0, phase 3 0.8, phase 2 0.55, phase 1 0.3 ...)
```

The score sorts leads. It is a transparent heuristic, not a probability of success. Each card also shows an evidence tier (strong at 0.75 and above, moderate at 0.5 and above, otherwise weak) based on the target association.

## Run it

```bash
git clone https://github.com/abdulrahman-kassem/repurposer
cd repurposer
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
uvicorn repurposer.api:app --reload
# open http://localhost:8000
```

Docker:

```bash
cp .env.example .env
docker compose up --build
```

API docs are served at `/docs`. Examples:

```bash
curl 'http://localhost:8000/api/repurpose?q=type%202%20diabetes&limit=5'
curl -X POST http://localhost:8000/api/assess -H 'content-type: application/json' \
  -d '{"age":50,"glucose_mgdl":240,"symptoms":["excessive_thirst","frequent_urination"],"medications":["warfarin"]}'
```

## Tests

```bash
pip install pytest
python -m pytest -q          # 35 offline tests, external APIs mocked
python -m pytest -m live     # also hits the real public APIs
```

CI runs the tests on Python 3.10 and 3.12 and builds the Docker image.

## Layout

```
repurposer/
  opentargets.py   GraphQL client
  ranking.py       candidates, scoring, explanations
  pubmed.py        paper counts (rate limited)
  safety.py        openFDA label checks
  triage.py        vitals rules, symptom matcher
  arabic.py        Arabic disease names
  service.py       orchestration and cache
  api.py           FastAPI app
  static/          frontend (no build step)
tests/
```

## Limits

- A lead means "no clinical record for this disease in Open Targets". The drug may still be used off label or studied elsewhere. Check the sources.
- Target-disease associations come from many evidence types. For some diseases, especially infections, the associations are weak, so those are not shown as leads in the symptom flow.
- The symptom matcher is a small fixed rule set. It misses many conditions and cannot tell similar illnesses apart.
- Vital sign thresholds are for adults. For children under 12 only temperature and oxygen are checked.
- The label check is plain text matching on FDA label sections. It finds mentions, not clinical severity. No warning does not mean a drug is safe. US labels only.
- Arabic input works for the built-in disease list. Unknown Arabic names ask for the English name. Drug mechanisms stay in English.
- Open Targets, NCBI and openFDA are free public services with rate limits and may be slow or unavailable.

## License

MIT


## v2 notes

- **Direction of effect.** Each lead is compared with the drugs already used for the disease (Open Targets mechanisms of action). A drug that pushes a target the opposite way (for example an estrogen receptor agonist for breast cancer) is ranked lower and labelled. When the data cannot say, it is labelled "direction unconfirmed".
- **Arabic.** Disease names use a built-in list. Descriptions and indication lists are machine translated (free public endpoint, best effort, falls back to English). FDA label text stays English.
- **Cold start.** The free host sleeps when idle. The page shows a waking-up message, and `.github/workflows/keep-warm.yml` pings `/api/health` every 10 minutes.
- **Privacy.** No accounts, no database, no logging of what you type (`--no-access-log`). Disease and drug names go to Open Targets, PubMed and openFDA; the Arabic view sends public disease text to a translation service.
- **Limits.** 30 requests per minute per visitor on the data endpoints. An older cached copy is served if Open Targets is down.
