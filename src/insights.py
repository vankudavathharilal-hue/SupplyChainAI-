"""Grounded, deterministic analytics summaries — not a generative LLM."""
def summarize(daily,orders,plan):
    demand=int(daily.demand_units.sum()); filled=int(daily.fulfilled_units.sum())
    suppliers=orders.groupby("supplier").late_delivery.agg(["mean","size"]).sort_values("mean",ascending=False)
    high=plan.sort_values("stockout_probability",ascending=False).iloc[0]
    return [
        f"The simulated unit fill rate is {filled/max(1,demand):.1%}; {demand-filled:,} requested units were not fulfilled.",
        f"{suppliers.index[0]} has the highest observed late-order rate ({suppliers.iloc[0]['mean']:.1%}, {int(suppliers.iloc[0]['size'])} orders). Association does not establish supplier causation.",
        f"{high['sku']} has the largest modeled next-day stockout score ({high['stockout_probability']:.1%}) under the stated inventory assumptions.",
        f"The heuristic suggests a total of {int(plan.suggested_order.sum()):,} replenishment units. Verify receipts and available storage before acting."
    ]
