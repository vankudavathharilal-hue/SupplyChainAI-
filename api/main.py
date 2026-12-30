"""Optional local API; run python -m uvicorn api.main:app --port 8004."""
from functools import lru_cache
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from src.data_pipeline import ROOT
from src.scenario import load_bundle, scenario

app=FastAPI(title="SupplyChainAI demo API",description="Synthetic operations only; not production validated.")
@lru_cache
def plan(): return pd.read_csv(ROOT/"powerbi/replenishment_plan.csv")
@lru_cache
def bundle(): return load_bundle()

class Input(BaseModel):
    sku: str
    stock: int=Field(ge=0,le=100000)
    transit: int=Field(ge=0,le=100000)
    lead: int=Field(ge=1,le=30)
    promotion: bool=False
    order_qty: int=Field(ge=1,le=100000)
    price: float=Field(gt=0,le=10000)
    buffer: float=Field(default=1.65,ge=0,le=3)

@app.get("/health")
def health(): return {"status":"ok","data_origin":"synthetic"}
@app.get("/plan")
def get_plan(): return plan().to_dict("records")
@app.post("/scenario")
def post_scenario(values:Input):
    match=plan()[plan().sku==values.sku]
    if match.empty: raise HTTPException(404,"Unknown SKU")
    try: return {"data_origin":"synthetic",**scenario(bundle(),match.iloc[0].to_dict(),**values.model_dump(exclude={"sku"}))}
    except RuntimeError as e: raise HTTPException(503,str(e))
