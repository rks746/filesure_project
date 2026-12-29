import os
from contextlib import asynccontextmanager
from enum import Enum
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .search_engine import CompanySearch

from fastapi import APIRouter, FastAPI, HTTPException, Query

class IndianState(str, Enum):
    ANDHRA_PRADESH = "Andhra Pradesh"
    ARUNACHAL_PRADESH = "Arunachal Pradesh"
    ASSAM = "Assam"
    BIHAR = "Bihar"
    CHHATTISGARH = "Chhattisgarh"
    GOA = "Goa"
    GUJARAT = "Gujarat"
    HARYANA = "Haryana"
    HIMACHAL_PRADESH = "Himachal Pradesh"
    JHARKHAND = "Jharkhand"
    KARNATAKA = "Karnataka"
    KERALA = "Kerala"
    MADHYA_PRADESH = "Madhya Pradesh"
    MAHARASHTRA = "Maharashtra"
    MANIPUR = "Manipur"
    MEGHALAYA = "Meghalaya"
    MIZORAM = "Mizoram"
    NAGALAND = "Nagaland"
    ODISHA = "Odisha"
    PUNJAB = "Punjab"
    RAJASTHAN = "Rajasthan"
    SIKKIM = "Sikkim"
    TAMIL_NADU = "Tamil Nadu"
    TELANGANA = "Telangana"
    TRIPURA = "Tripura"
    UTTAR_PRADESH = "Uttar Pradesh"
    UTTARAKHAND = "Uttarakhand"
    WEST_BENGAL = "West Bengal"
    # Union Territories
    ANDAMAN_NICOBAR = "Andaman and Nicobar Islands"
    CHANDIGARH = "Chandigarh"
    DADRA_NAGAR_HAVELI_DAMAN_DIU = "Dadra and Nagar Haveli and Daman and Diu"
    DELHI = "Delhi"
    JAMMU_KASHMIR = "Jammu and Kashmir"
    LADAKH = "Ladakh"
    LAKSHADWEEP = "Lakshadweep"
    PUDUCHERRY = "Puducherry"


class CompanyStatus(str, Enum):
    ACTIVE = "Active"
    STRIKE_OFF = "Strike Off"
    AMALGAMATED = "Amalgamated"
    UNDER_LIQUIDATION = "Under Liquidation"


class CompanyResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    number: str = Field(alias="Number")
    name: str = Field(alias="Name")
    old_name: str = Field(alias="Old name")
    state: str = Field(alias="State")
    incorporated: str = Field(alias="Incorporated")
    status: str = Field(alias="Status")
    paid_up_capital_inr: str = Field(alias="Paid-up capital (INR)")


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CSV_PATH = PROJECT_ROOT / "data" / "companies_normalized.csv"
FRONTEND_DIR = PROJECT_ROOT / "frontend"

engine: Optional[CompanySearch] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global engine
    csv_path = os.getenv("COMPANIES_CSV", str(DEFAULT_CSV_PATH))
    engine = CompanySearch(csv_path)
    yield
    engine = None


app = FastAPI(
    title="Company Search API",
    description="Fuzzy and exact search over Indian company records.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


api_router = APIRouter()


@api_router.get("/health")
def health():
    return {
        "status": "ok",
        "records_loaded": len(engine.df) if engine else 0,
    }


@api_router.get(
    "/search",
    response_model=list[CompanyResponse],
    response_model_by_alias=True,
)
def search_companies(
    q: str = Query(..., min_length=1, description="Company name, old name, or company number"),
    state: Optional[IndianState] = Query(None, description="Filter by Indian state or union territory"),
    status: Optional[CompanyStatus] = Query(None, description="Filter by company status"),
):
    if engine is None:
        raise HTTPException(status_code=503, detail="Search engine not initialized.")

    results = engine.search(
        query=q,
        state=state.value if state else None,
        status=status.value if status else None,
        limit=3,
    )

    return [
        {
            "Number": r["company_number"],
            "Name": r["name"],
            "Old name": r["old_name"],
            "State": r["state"],
            "Incorporated": r["incorporated"],
            "Status": r["status"],
            "Paid-up capital (INR)": r["paid_up_capital_inr"],
        }
        for r in results
    ]


app.include_router(api_router)
app.include_router(api_router, prefix="/api")

if FRONTEND_DIR.is_dir():
    app.mount(
        "/",
        StaticFiles(directory=FRONTEND_DIR, html=True),
        name="frontend",
    )