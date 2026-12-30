# Power BI integration
All exports in this folder are populated from the simulation pipeline. Do not label them as real business outcomes. Local CSV import: Power BI Desktop → Get Data → Text/CSV. Import the eight CSVs. Keep tables separate unless you deliberately set up dimension tables (avoid unintended many-to-many joins). Set dates to Date, units to whole number, probabilities and rates to decimal.

## Page 1 — Operations
Use daily_operations; cards for demand, unit fill rate, unmet demand, stockout rate. Weekly trend of demand_units and fulfilled_units. Category and warehouse slicers. Model comparison and holdout pages use their own filters.
```dax
Demand Units = SUM(daily_operations[demand_units])
Fulfilled Units = SUM(daily_operations[fulfilled_units])
Unit Fill Rate = DIVIDE([Fulfilled Units], [Demand Units])
Unfulfilled Units = SUM(daily_operations[lost_units])
Stockout Rate = AVERAGE(daily_operations[stockout])
```
## Page 2 — Supplier & inventory
Use purchase_orders for observed late-order rate, supplier breakdown. Use replenishment_plan for next-day forecast, stock, suggested order.
```dax
Purchase Orders = COUNTROWS(purchase_orders)
Late Order Rate = AVERAGE(purchase_orders[late_delivery])
Reorder Units = SUM(replenishment_plan[suggested_order])
```
## Page 3 — Model lab
holdout_demand_stockout: date, actual demand, forecast; use SKU slicer. model_comparison: Task/Model/validation RMSE or ROC_AUC. test_metrics: selected-model holdout metrics. Anomalies: flagged historical rows.
```dax
Holdout MAE = AVERAGE(holdout_demand_stockout[absolute_error])
Holdout RMSE =
SQRT(AVERAGEX(holdout_demand_stockout, POWER(holdout_demand_stockout[demand_units] - holdout_demand_stockout[forecast_units], 2)))
```
Apply SupplyChain_theme.json via View → Themes → Browse for themes. Save your PBIX inside this folder. Refresh after retraining. No completed PBIX or live streaming integration is included.
