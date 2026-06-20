"""Lead Management API (FastAPI).

In-memory lead store + a deterministic mock enrichment function.
No database, no auth — MVP for the AI Sales Doctor take-home.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import random
from typing import Union

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from models import BulkEnrichRequest, Lead, LeadCreate
from seed import seed_leads

# --- In-memory store -------------------------------------------------------
# A module-level list of dicts. Reset every server start from seed.py.
LEADS: list[dict] = seed_leads()

# --- Enrichment pools ------------------------------------------------------
JOB_TITLE_POOL = ["Head of Sales", "Operations Manager", "VP Marketing", "Director", "Growth Lead"]
INDUSTRY_POOL = ["Fintech", "Logistics", "Healthcare", "F&B", "Property"]
HEADCOUNT_POOL = [15, 60, 120, 350, 900, 2500]

# --- App / CORS ------------------------------------------------------------
# Read allowed origins from env (comma-separated). Default "*" for dev.
# In production set ALLOWED_ORIGINS=https://basic.<DOMAIN>.
_origins_env = os.getenv("ALLOWED_ORIGINS", "*")
ALLOWED_ORIGINS = [o.strip() for o in _origins_env.split(",") if o.strip()] or ["*"]

app = FastAPI(title="Lead Management API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Helpers ---------------------------------------------------------------
def _find_lead(lead_id: str) -> dict | None:
    return next((l for l in LEADS if l["id"] == lead_id), None)


def _is_blank(value) -> bool:
    """A field counts as blank/missing if it's None or an empty/whitespace string."""
    return value is None or (isinstance(value, str) and value.strip() == "")


async def enrich_lead(lead: dict) -> dict:
    """Deterministic mock enrichment — actually runs, no stub.

    Fills only blank/missing fields. Seeded with a hash of the lead id so the
    same lead always enriches the same way (easier to test). Mutates and
    returns the same dict.
    """
    # Deterministic per-lead RNG: hash the id into a stable integer seed.
    seed_int = int(hashlib.sha256(lead["id"].encode()).hexdigest(), 16)
    rng = random.Random(seed_int)

    if _is_blank(lead.get("jobTitle")):
        lead["jobTitle"] = rng.choice(JOB_TITLE_POOL)
    if _is_blank(lead.get("industry")):
        lead["industry"] = rng.choice(INDUSTRY_POOL)
    if lead.get("headcount") is None:
        lead["headcount"] = rng.choice(HEADCOUNT_POOL)

    lead["enriched"] = True

    # Simulate enrichment-source latency (real async).
    await asyncio.sleep(0.5)
    return lead


# --- Endpoints -------------------------------------------------------------
@app.get("/health")
async def health() -> dict:
    return {"ok": True}


@app.get("/leads", response_model=list[Lead])
async def list_leads(
    industry: str | None = Query(default=None),
    headcount: int | None = Query(default=None),
) -> list[dict]:
    """List leads, with optional AND-combined filters.

    - industry: case-insensitive exact match.
    - headcount: keep leads with headcount >= value. Leads with a null
      headcount are EXCLUDED when this filter is present.
    """
    results = LEADS

    if industry is not None:
        needle = industry.strip().lower()
        results = [l for l in results if (l.get("industry") or "").lower() == needle]

    if headcount is not None:
        # Rule: headcount filter is a minimum (>=). Null headcount is excluded.
        results = [l for l in results if l.get("headcount") is not None and l["headcount"] >= headcount]

    return results


@app.post("/leads", response_model=Union[Lead, list[Lead]], status_code=201)
async def create_leads(payload: Union[LeadCreate, list[LeadCreate]]):
    """Add one lead or a list of leads. Pydantic validates -> 422 on bad input.

    Returns the created lead (single) or list of created leads (batch).
    """
    items = payload if isinstance(payload, list) else [payload]
    created: list[dict] = []

    for item in items:
        lead = {
            "id": uuid_hex8(),
            "name": item.name,
            "jobTitle": item.jobTitle,
            "phone": item.phone,
            "company": item.company,
            "email": item.email,
            "callStatus": "NOT_CALLED",
            "headcount": item.headcount,
            "industry": item.industry,
            "enriched": False,
        }
        LEADS.append(lead)
        created.append(lead)

    return created if isinstance(payload, list) else created[0]


@app.post("/leads/{lead_id}/enrich", response_model=Lead)
async def enrich_one(lead_id: str) -> dict:
    """Enrich a single lead. 404 if the id is unknown."""
    lead = _find_lead(lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail=f"Lead '{lead_id}' not found")
    return await enrich_lead(lead)


@app.post("/leads/enrich", response_model=list[Lead])
async def enrich_bulk(body: BulkEnrichRequest) -> list[dict]:
    """Bulk enrich. Enrich each known lead; unknown ids are skipped.

    Returns the updated leads. 404 only if NONE of the ids matched.
    """
    updated: list[dict] = []
    for lead_id in body.leadIds:
        lead = _find_lead(lead_id)
        if lead is not None:
            updated.append(await enrich_lead(lead))

    if not updated:
        raise HTTPException(status_code=404, detail="No matching leads found")
    return updated


# --- id generator ----------------------------------------------------------
def uuid_hex8() -> str:
    import uuid

    return uuid.uuid4().hex[:8]


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)
