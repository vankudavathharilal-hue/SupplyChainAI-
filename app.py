"""SupplyChainAI — a self-contained simulated-operations portfolio demo."""
import json
import pandas as pd
import streamlit as st
from src.data_pipeline import ROOT
from src.scenario import load_bundle,scenario
from src.insights import summarize

st.set_page_config(page_title="SupplyChainAI | Operations intelligence",page_icon="📦",layout="wide")
st.title("SupplyChainAI")
st.caption("Operations intelligence · Demand forecasting · Replenishment planning")
st.info("Simulation workspace — all bundled data and evaluated outcomes are generated, not real company records. Forecasts and risk scores are illustrative, not production-validated.")
@st.cache_data
def read(name):
    return pd.read_csv(ROOT/"powerbi"/f"{name}.csv")
@st.cache_resource
def model():
    return load_bundle()
try:
    daily=read("daily_operations"); orders=read("purchase_orders"); plan=read("replenishment_plan")
    metrics=json.loads((ROOT/"reports/metrics.json").read_text())
    bundle=model()
except (FileNotFoundError, RuntimeError) as exc:
    st.error(f"Could not load the bundled files: {exc}. Install requirements.txt or use start.ps1.")
    st.stop()
st.sidebar.header("Operations filters")
warehouses=st.sidebar.multiselect("Warehouse",sorted(daily.warehouse.unique()),default=sorted(daily.warehouse.unique()))
categories=st.sidebar.multiselect("Category",sorted(daily.category.unique()),default=sorted(daily.category.unique()))
subset=daily[daily.warehouse.isin(warehouses)&daily.category.isin(categories)]
order_subset=orders[orders.warehouse.isin(warehouses)&orders.category.isin(categories)]
p=plan[plan.warehouse.isin(warehouses)&plan.category.isin(categories)]
if subset.empty:
    st.warning("Select at least one warehouse and product category.")
    st.stop()
overview,forecast,risk,inventory,evaluation=st.tabs(["Operations","Demand forecast","Delivery & stockout risk","Inventory planner","Model lab"])
with overview:
    a,b,c,d=st.columns(4)
    a.metric("Demand units",f"{subset.demand_units.sum():,.0f}")
    b.metric("Unit fill rate",f"{subset.fulfilled_units.sum()/max(1,subset.demand_units.sum()):.1%}")
    c.metric("Unfulfilled units",f"{subset.lost_units.sum():,.0f}")
    d.metric("Late purchase orders",f"{order_subset.late_delivery.mean():.1%}" if len(order_subset) else "—")
    st.subheader("Demand and fulfillment")
    week=subset.assign(date=pd.to_datetime(subset.date)).set_index("date").resample("W")[["demand_units","fulfilled_units"]].sum()
    st.line_chart(week)
    a,b=st.columns(2)
    with a:
        st.subheader("Units by product category")
        st.bar_chart(subset.groupby("category")[["fulfilled_units","lost_units"]].sum())
    with b:
        st.subheader("Supplier late-order rate")
        st.bar_chart(order_subset.groupby("supplier").late_delivery.mean())
        st.caption("Observed outcomes in the simulated dataset; not supplier guarantees.")
    st.subheader("Decision-support brief")
    if not order_subset.empty and not p.empty:
        for insight in summarize(subset,order_subset,p): st.markdown("- "+insight)
    st.caption("Brief uses deterministic summaries of the displayed data; no LLM or paid API.")
    st.download_button("Download filtered operations CSV",subset.to_csv(index=False),"operations.csv","text/csv")
with forecast:
    st.subheader("One-day-ahead demand performance")
    st.caption(f"Chronological holdout from {metrics['test_start']}. Rolling one-day predictions use completed earlier daily demand, not future outcomes.")
    h=read("holdout_demand_stockout")
    h=h[h.warehouse.isin(warehouses)&h.category.isin(categories)]
    sku=st.selectbox("Product", sorted(h.sku.unique()),key="forecast_sku")
    hh=h[h.sku==sku]
    st.line_chart(hh.assign(date=pd.to_datetime(hh.date)).set_index("date")[["demand_units","forecast_units"]])
    mm=metrics["tasks"]["demand"]; a,b,c=st.columns(3)
    a.metric("Test MAE",f"{mm['MAE']:.2f} units"); b.metric("Test RMSE",f"{mm['RMSE']:.2f} units"); c.metric("7-day mean baseline RMSE",f"{mm['Naive_Test_RMSE']:.2f}")
    st.subheader("Next-day plan (no promotion, no new receipts assumed)")
    st.dataframe(p[["sku","product","warehouse","forecast_units","available_units","stockout_probability"]].round(3),hide_index=True,width="stretch")
with risk:
    a,b=st.columns(2)
    for col,task,label in [(a,"stockout","Stockout model"),(b,"delay","Delivery-delay model")]:
        m=metrics["tasks"][task]
        with col:
            st.subheader(label)
            st.metric("Holdout ROC-AUC",f"{m['ROC_AUC']:.3f}")
            st.metric("Holdout recall (0.5 cutoff)",f"{m['Recall']:.1%}")
            st.caption(f"Selected: {m['Selected_Model']} · {m['Test_Rows']:,} holdout rows")
    st.subheader("Next-day stockout watchlist")
    st.dataframe(p.sort_values("stockout_probability",ascending=False)[["sku","product","warehouse","available_units","forecast_units","stockout_probability"]].round(3),hide_index=True,width="stretch")
    st.subheader("Anomaly monitor")
    anomalies=read("anomalies")
    anomalies=anomalies[anomalies.warehouse.isin(warehouses)&anomalies.sku.isin(subset.sku.unique())& (anomalies.flagged==1)]
    st.caption("Isolation Forest flags unusual completed observations; this is retrospective, not a labeled fraud or fault detector.")
    st.dataframe(anomalies.nlargest(35,"anomaly_score"),hide_index=True,width="stretch")
with inventory:
    st.subheader("Interactive replenishment scenario")
    st.caption("Use synthetic SKU profiles to explore alternative inputs. Receipt and price assumptions are editable.")
    selected=st.selectbox("SKU",sorted(p.sku.unique()),key="scenario_sku")
    row=p.loc[p.sku==selected].iloc[0].to_dict()
    with st.form("planner"):
        c1,c2,c3=st.columns(3)
        with c1:
            stock=st.number_input("Available stock (units)",0,100000,int(row["available_units"]))
            transit=st.number_input("Outstanding stock (units)",0,100000,int(row["in_transit_units"]))
        with c2:
            lead=st.number_input("Planned lead time (days)",1,30,int(row["planned_lead_days"]))
            qty=st.number_input("Candidate purchase order (units)",1,100000,max(1,int(row["suggested_order"])))
        with c3:
            price=st.number_input("Unit price (demo currency)",0.01,10000.0,float(row["unit_price"]))
            promotion=st.checkbox("Promotion planned")
        buffer=st.slider("Safety-stock multiplier (heuristic)",0.0,3.0,1.65,.05)
        submit=st.form_submit_button("Run scenario",type="primary")
    if submit:
        try:
            result=scenario(bundle,row,stock=stock,transit=transit,lead=lead,promotion=promotion,order_qty=qty,price=price,buffer=buffer)
            c1,c2,c3,c4=st.columns(4)
            c1.metric("Forecast (units)",f"{result['forecast_units']:.1f}")
            c2.metric("Stockout score",f"{result['stockout_probability']:.1%}")
            c3.metric("Late order score",f"{result['late_probability']:.1%}")
            c4.metric("Suggested reorder",f"{result['suggested_order']} units")
            st.write(f"Safety stock: **{result['safety_stock']} units** · Reorder point: **{result['reorder_point']} units** · Inventory position: **{result['inventory_position']} units**")
            st.caption("Scores are uncalibrated simulation estimates. Reorder policy uses forecast × lead time plus a safety buffer; not a cost optimizer or service-level guarantee.")
        except Exception as e: st.error(str(e))
    st.subheader("Download replenishment plan")
    st.dataframe(p[["sku","product","inventory_position","safety_stock","reorder_point","suggested_order"]],hide_index=True,width="stretch")
    st.download_button("Download plan",p.to_csv(index=False),"replenishment_plan.csv","text/csv")
with evaluation:
    st.subheader("Chronological validation and holdout")
    st.write(f"Validation starts **{metrics['validation_start']}** · Holdout starts **{metrics['test_start']}**")
    comparison=read("model_comparison")
    chosen=st.selectbox("Model task",["demand","stockout","delay"])
    cc=comparison[comparison.Task==chosen].set_index("Model")
    metric="RMSE" if chosen=="demand" else "ROC_AUC"
    st.bar_chart(cc[[metric]])
    st.dataframe(cc.dropna(axis=1,how="all").round(4),width="stretch")
    mt=metrics["tasks"][chosen]
    st.write("Selected model:",mt["Selected_Model"])
    st.json(mt)
    if "Confusion_Matrix" in mt:
        st.dataframe(pd.DataFrame(mt["Confusion_Matrix"],index=["Actual negative","Actual positive"],columns=["Predicted negative","Predicted positive"]))
    imp=pd.read_csv(ROOT/"reports/feature_importance.csv")
    st.subheader("Permutation feature importance")
    st.bar_chart(imp[imp.Task==chosen].set_index("Feature")[["Importance"]].head(10))
    st.caption("Held-out importance measures association with model performance, not causal impact. No SHAP claims.")
st.caption("Project 04 · Simulated operations research · Local MLflow tracking and Power BI exports included.")
