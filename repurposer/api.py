from pathlib import Path

from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, service, triage
from .opentargets import OpenTargetsError

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="Repurposer", version=__version__,
              description="Ranked drug repurposing leads for a disease, from public data.")


@app.get("/api/health")
def health():
    return {"status": "ok", "version": __version__}


@app.get("/api/repurpose")
def repurpose(q: str = Query(..., min_length=2, max_length=120),
              limit: int = Query(15, ge=1, le=40),
              include_tested: bool = False):
    try:
        return service.analyze(q, limit=limit, include_tested=include_tested)
    except service.NotFound as e:
        raise HTTPException(404, str(e))
    except OpenTargetsError as e:
        raise HTTPException(502, f"Data source unavailable: {e}")


class AssessIn(BaseModel):
    age: int | None = Field(None, ge=0, le=120)
    sex: str | None = Field(None, pattern="^(male|female)$")
    temperature_c: float | None = Field(None, ge=30, le=45)
    systolic: int | None = Field(None, ge=50, le=300)
    diastolic: int | None = Field(None, ge=30, le=200)
    heart_rate: int | None = Field(None, ge=20, le=300)
    spo2: float | None = Field(None, ge=50, le=100)
    resp_rate: int | None = Field(None, ge=4, le=80)
    glucose_mgdl: float | None = Field(None, ge=10, le=1000)
    weight_kg: float | None = Field(None, ge=2, le=400)
    height_cm: float | None = Field(None, ge=40, le=250)
    symptoms: list[str] = Field(default_factory=list, max_length=40)
    duration_days: int | None = Field(None, ge=0, le=3650)
    chronic: list[str] = Field(default_factory=list, max_length=20)
    medications: list[str] = Field(default_factory=list, max_length=30)
    allergies: list[str] = Field(default_factory=list, max_length=20)


@app.get("/api/symptoms")
def symptom_list():
    return [{"key": k, "en": v[0], "ar": v[1], "red": k in triage.RED_SYMPTOMS}
            for k, v in triage.SYMPTOMS.items()]


@app.post("/api/assess")
def assess(body: AssessIn):
    unknown = [s for s in body.symptoms if s not in triage.SYMPTOMS]
    if unknown:
        raise HTTPException(422, f"Unknown symptoms: {unknown}")
    data = body.model_dump()
    if not any(v for v in data.values() if v not in (None, [], "")):
        raise HTTPException(422, "Enter at least one vital sign or symptom.")
    return service.assess(triage.Inputs(**data))


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
