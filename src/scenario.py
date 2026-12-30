from pathlib import Path
import joblib
import pandas as pd
import sklearn
from src.data_pipeline import ROOT
from src.features import DEMAND_NUM, STOCK_NUM, DELAY_NUM, CATS
from src.optimization import reorder_policy

def load_bundle():
    import json
    version=json.loads((ROOT/"models/versions.json").read_text())["scikit-learn"]
    if sklearn.__version__!=version:
        raise RuntimeError(f"Model uses scikit-learn {version}; this environment has {sklearn.__version__}. Run python -m src.train to rebuild for this environment.")
    return joblib.load(ROOT/"models/model_bundle.joblib")

def scenario(bundle, base, *, stock, transit, lead, promotion, order_qty, price, buffer=1.65):
    row=base.copy()
    row.update(available_units=stock,in_transit_units=transit,planned_lead_days=lead,promotion=int(promotion),unit_price=price,order_qty=order_qty)
    x=pd.DataFrame([row])
    demand=float(max(0,bundle["demand"].predict(x[DEMAND_NUM+CATS])[0]))
    stockout=float(bundle["stockout"].predict_proba(x[STOCK_NUM+CATS])[0,1])
    delay=float(bundle["delay"].predict_proba(x[DELAY_NUM+CATS])[0,1])
    return {"forecast_units":demand,"stockout_probability":stockout,"late_probability":delay,
            **reorder_policy(demand,bundle["residual_sd"],lead,stock,transit,buffer=buffer)}
