from src.data_pipeline import prepare,ROOT
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

def run():
    d,o=prepare()
    out=ROOT/"reports"; figs=out/"figures"; figs.mkdir(parents=True,exist_ok=True)
    d.describe(include="all").to_csv(out/"data_summary.csv")
    d.isna().sum().rename("missing").to_csv(out/"missing_values.csv")
    summary=d.groupby("category",as_index=False).agg(demand_units=("demand_units","sum"),fulfilled_units=("fulfilled_units","sum"),lost_units=("lost_units","sum"),sales_value=("sales_value","sum"))
    summary.to_csv(out/"category_summary.csv",index=False)
    # Use weekly aggregation for readable trend.
    fig,ax=plt.subplots(figsize=(10,4)); d.set_index("date").resample("W").demand_units.sum().plot(ax=ax,color="#087F8C"); ax.set(title="Weekly simulated demand",ylabel="Units"); fig.tight_layout(); fig.savefig(figs/"weekly_demand.png",dpi=130); plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4)); summary.set_index("category")[["fulfilled_units","lost_units"]].plot.bar(stacked=True,ax=ax,color=["#087F8C","#E7A23C"]); ax.set(ylabel="Units",title="Fulfillment by category"); fig.tight_layout(); fig.savefig(figs/"fulfillment.png",dpi=130); plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4)); o.groupby("supplier").late_delivery.mean().plot.bar(ax=ax,color="#3766AB"); ax.set(title="Simulated late purchase-order rate",ylabel="Fraction"); fig.tight_layout(); fig.savefig(figs/"supplier_delay.png",dpi=130); plt.close(fig)
    print(f"EDA complete: {len(d)} daily rows, {len(o)} purchase orders, stockout rate {d.stockout.mean():.1%}")
if __name__=="__main__": run()
