"""As-of-day-start features; no outcomes are used as current-day model inputs."""
import pandas as pd
import numpy as np
CALENDAR=["weekday","month_sin","month_cos"]
DEMAND_NUM=CALENDAR+["promotion","unit_price","lag_1","lag_7","mean_7","mean_28"]
STOCK_NUM=DEMAND_NUM+["available_units","in_transit_units","planned_lead_days"]
DELAY_NUM=CALENDAR+["planned_lead_days","order_qty"]
CATS=["sku","category","supplier","warehouse"]

def calendar(d):
    d=d.copy()
    d["weekday"]=d.date.dt.dayofweek
    d["month_sin"]=np.sin(2*np.pi*d.date.dt.month/12)
    d["month_cos"]=np.cos(2*np.pi*d.date.dt.month/12)
    return d

def daily_features(daily):
    d=calendar(daily.sort_values(["sku","date"]))
    g=d.groupby("sku").demand_units
    d["lag_1"]=g.shift(1)
    d["lag_7"]=g.shift(7)
    d["mean_7"]=g.transform(lambda s:s.shift(1).rolling(7).mean())
    d["mean_28"]=g.transform(lambda s:s.shift(1).rolling(28).mean())
    return d.dropna(subset=["mean_28","lag_7"]).sort_values(["date","sku"]).reset_index(drop=True)

def order_features(orders):
    return calendar(orders.sort_values("date")).reset_index(drop=True)

def temporal_cutoffs(daily):
    dates=sorted(pd.to_datetime(daily.date.unique()))
    return pd.Timestamp(dates[int(len(dates)*.70)]),pd.Timestamp(dates[int(len(dates)*.85)])

def split(d,val_start,test_start, outcome_date=None):
    train=d.date<val_start
    val=(d.date>=val_start)&(d.date<test_start)
    if outcome_date:
        train &= d[outcome_date]<val_start
        val &= d[outcome_date]<test_start
    return d.loc[train],d.loc[val],d.loc[d.date>=test_start]
