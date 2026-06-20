"""Seed data for the in-memory lead store.

7 leads with varied industry/headcount. A few leads intentionally leave
jobTitle / industry / headcount blank so the Enrich feature has something
to fill in.
"""

from __future__ import annotations


def seed_leads() -> list[dict]:
    """Return a fresh list of seed lead dicts (one per server start)."""
    return [
        {
            "id": "a1b2c3d4",
            "name": "Sarah Tan",
            "jobTitle": "Head of Sales",
            "phone": "+65 8123 4567",
            "company": "PayLah Fintech",
            "email": "sarah.tan@paylah.example",
            "callStatus": "NOT_CALLED",
            "headcount": 120,
            "industry": "Fintech",
            "enriched": False,
        },
        {
            "id": "b2c3d4e5",
            "name": "Marcus Lim",
            "jobTitle": "Operations Manager",
            "phone": "+65 8234 5678",
            "company": "SwiftCargo Logistics",
            "email": "marcus.lim@swiftcargo.example",
            "callStatus": "NOT_CALLED",
            "headcount": 350,
            "industry": "Logistics",
            "enriched": False,
        },
        {
            "id": "c3d4e5f6",
            "name": "Priya Nair",
            "jobTitle": "VP Marketing",
            "phone": "+65 8345 6789",
            "company": "WellCare Clinics",
            "email": "priya.nair@wellcare.example",
            "callStatus": "NOT_CALLED",
            "headcount": 60,
            "industry": "Healthcare",
            "enriched": False,
        },
        {
            "id": "d4e5f6a7",
            "name": "Daniel Wong",
            "jobTitle": "Founder",
            "phone": "+65 8456 7890",
            "company": "Kopi & Co",
            "email": "daniel.wong@kopico.example",
            "callStatus": "NOT_CALLED",
            "headcount": 15,
            "industry": "F&B",
            "enriched": False,
        },
        {
            "id": "e5f6a7b8",
            "name": "Aishah Rahman",
            "jobTitle": "Director",
            "phone": "+65 8567 8901",
            "company": "Skyline Property Group",
            "email": "aishah.rahman@skyline.example",
            "callStatus": "NOT_CALLED",
            "headcount": 900,
            "industry": "Property",
            "enriched": False,
        },
        # --- Leads with blanks for Enrich to fill ---
        {
            "id": "f6a7b8c9",
            "name": "Kevin Ong",
            "jobTitle": "",  # blank -> enrich fills
            "phone": "+65 8678 9012",
            "company": "NovaPay Solutions",
            "email": "kevin.ong@novapay.example",
            "callStatus": "NOT_CALLED",
            "headcount": None,  # null -> enrich fills
            "industry": None,  # null -> enrich fills
            "enriched": False,
        },
        {
            "id": "a7b8c9d0",
            "name": "Mei Ling",
            "jobTitle": "",  # blank -> enrich fills
            "phone": "+65 8789 0123",
            "company": "GreenLeaf Foods",
            "email": "mei.ling@greenleaf.example",
            "callStatus": "NOT_CALLED",
            "headcount": None,  # null -> enrich fills
            "industry": "F&B",
            "enriched": False,
        },
    ]
