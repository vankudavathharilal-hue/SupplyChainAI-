"""Reproducible synthetic purchase orders and daily operations (not DataCo observations)."""
from pathlib import Path
import argparse
import sqlite3
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
PRODUCTS = [
    ("SKU-101","Wireless Mouse","Electronics",24, "S01","North"),
    ("SKU-102","USB-C Hub","Electronics",17, "S02","North"),
    ("SKU-103","Keyboard","Electronics",20, "S02","South"),
    ("SKU-104","Headphones","Electronics",13, "S03","South"),
    ("SKU-201","Training Bottle","Sports",35, "S01","North"),
    ("SKU-202","Yoga Mat","Sports",22, "S03","South"),
    ("SKU-203","Resistance Band","Sports",29, "S04","North"),
    ("SKU-204","Gym Towel","Sports",18, "S04","South"),
    ("SKU-301","Cotton Tee","Apparel",32, "S02","North"),
    ("SKU-302","Running Socks","Apparel",40, "S01","South"),
    ("SKU-303","Light Jacket","Apparel",10, "S03","North"),
    ("SKU-304","Travel Cap","Apparel",21, "S04","South"),
]
SUPPLIERS = {"S01":(3,.12), "S02":(5,.26), "S03":(7,.38), "S04":(4,.18)}
DAILY_COLUMNS = ['date','sku','product','category','supplier','warehouse','planned_lead_days','promotion','unit_price','opening_stock','receipts','available_units','in_transit_units','ordered_units','demand_units','fulfilled_units','lost_units','closing_stock','stockout','sales_value']
ORDER_COLUMNS = ['order_id','date','sku','category','supplier','warehouse','planned_lead_days','order_qty','arrival_date','actual_lead_days','late_delivery']

def generate(seed=42, days=420):
    rng = np.random.default_rng(seed)
    daily, orders = [], []
    dates = pd.date_range("2025-01-01", periods=days, freq="D")
    for idx,(sku,product,category,base,supplier,warehouse) in enumerate(PRODUCTS):
        nominal,p_late = SUPPLIERS[supplier]
        stock = int(base*(nominal+3)); incoming=[]; history=[base]*14
        price=float(8+idx*2.7)
        for t,d in enumerate(dates):
            prior=stock
            received=sum(q for when,q in incoming if when==t)
            incoming=[(when,q) for when,q in incoming if when>t]
            stock += received
            available=stock; transit=sum(q for _,q in incoming)
            lead=nominal + int(rng.random()<.2)
            mean=float(np.mean(history[-14:]))
            # start-of-day purchase policy: all inputs available before demand
            reorder=mean*(lead+1.5)
            ordered=0
            if available+transit < reorder:
                ordered=int(max(1, np.ceil(mean*(lead+5)-available-transit)))
                risk=p_late + (.13 if d.dayofweek>=4 else 0) + (.08 if ordered>base*6 else 0)
                late=bool(rng.random()<min(risk,.9))
                actual=lead+int(rng.integers(1,5)) if late else max(1,lead-int(rng.random()<.20))
                incoming.append((t+actual,ordered))
                orders.append([f"PO-{len(orders)+1:05d}",d,sku,category,supplier,warehouse,lead,ordered,d+pd.Timedelta(days=actual),actual,int(late)])
            promo=int(rng.random()<.12)
            expected=base*(1 + .17*np.sin(2*np.pi*t/90+idx*.4) + .16*(d.dayofweek>=5) + .30*promo + .0006*t)
            if rng.random()<.025: expected*=rng.uniform(1.6,2.5)
            demand=int(rng.poisson(max(1,expected)))
            filled=min(stock,demand); lost=demand-filled; stock-=filled
            history.append(demand)
            daily.append([d,sku,product,category,supplier,warehouse,lead,promo,round(price*(.9 if promo else 1),2),prior,received,available,transit,ordered,demand,filled,lost,stock,int(lost>0),round(filled*price*(.9 if promo else 1),2)])
    return (pd.DataFrame(daily,columns=DAILY_COLUMNS).sort_values(["date","sku"]).reset_index(drop=True),
            pd.DataFrame(orders,columns=ORDER_COLUMNS).sort_values(["date","sku"]).reset_index(drop=True))

def read_raw():
    daily=pd.read_csv(RAW/"daily_operations.csv",parse_dates=["date"])
    orders=pd.read_csv(RAW/"purchase_orders.csv",parse_dates=["date","arrival_date"])
    return daily,orders

def validate(daily,orders):
    for frame,columns,key in [(daily,DAILY_COLUMNS,["date","sku"]),(orders,ORDER_COLUMNS,["order_id"])]:
        if not set(columns).issubset(frame.columns): raise ValueError("Missing required columns")
        if frame[columns].isna().any().any(): raise ValueError("Missing values in required columns")
        if frame.duplicated(key).any(): raise ValueError("Duplicate keys")
    for col in ["opening_stock","receipts","available_units","in_transit_units","ordered_units","demand_units","fulfilled_units","lost_units","closing_stock"]:
        if (daily[col]<0).any(): raise ValueError(f"Negative {col}")
    if not ((daily.opening_stock+daily.receipts)==daily.available_units).all(): raise ValueError("Receipt reconciliation failed")
    if not ((daily.available_units-daily.fulfilled_units)==daily.closing_stock).all(): raise ValueError("Stock balance failed")
    if not ((daily.fulfilled_units+daily.lost_units)==daily.demand_units).all(): raise ValueError("Demand reconciliation failed")
    if not (daily.stockout==(daily.lost_units>0).astype(int)).all(): raise ValueError("Bad stockout label")
    if not (orders.late_delivery==(orders.actual_lead_days>orders.planned_lead_days).astype(int)).all(): raise ValueError("Bad delay label")
    if not ((orders.arrival_date-orders.date).dt.days==orders.actual_lead_days).all(): raise ValueError("Bad arrival date")
    return True

def prepare(generate_demo=False):
    RAW.mkdir(parents=True,exist_ok=True); PROCESSED.mkdir(parents=True,exist_ok=True)
    if generate_demo or not (RAW/"daily_operations.csv").exists() or not (RAW/"purchase_orders.csv").exists():
        daily,orders=generate()
        daily.to_csv(RAW/"daily_operations.csv",index=False)
        orders.to_csv(RAW/"purchase_orders.csv",index=False)
    daily,orders=read_raw(); validate(daily,orders)
    daily.to_csv(PROCESSED/"daily_operations.csv",index=False)
    orders.to_csv(PROCESSED/"purchase_orders.csv",index=False)
    # Local reproducible warehouse, replaced tables on each run.
    with sqlite3.connect(PROCESSED/"supplychain.db") as db:
        daily.to_sql("daily_operations",db,if_exists="replace",index=False)
        orders.to_sql("purchase_orders",db,if_exists="replace",index=False)
        db.execute("CREATE INDEX IF NOT EXISTS ix_daily_date_sku ON daily_operations(date, sku)")
        db.execute("CREATE INDEX IF NOT EXISTS ix_orders_supplier ON purchase_orders(supplier)")
    print(f"Validated {len(daily):,} SKU-day rows and {len(orders):,} purchase orders; SQLite warehouse refreshed.")
    return daily,orders

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--generate-demo",action="store_true")
    prepare(p.parse_args().generate_demo)
