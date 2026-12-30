import unittest
import numpy as np
import pandas as pd
from src.data_pipeline import read_raw,validate,generate,ROOT
from src.features import daily_features,order_features,temporal_cutoffs,split,DEMAND_NUM,STOCK_NUM,DELAY_NUM,CATS
from src.train import regression,classification,infer
import json
from src.optimization import reorder_policy
from src.scenario import load_bundle, scenario

class SupplyChainTests(unittest.TestCase):
    def test_data(self):
        d,o=read_raw(); self.assertTrue(validate(d,o)); self.assertGreater(len(d),1000)
    def test_generator(self):
        d,o=generate(days=35); self.assertTrue(validate(d,o))
    def test_lags_and_split(self):
        d,o=read_raw(); f=daily_features(d); a,b=temporal_cutoffs(d); tr,va,te=split(f,a,b)
        self.assertLess(tr.date.max(),va.date.min()); self.assertLess(va.date.max(),te.date.min())
        sku=f.iloc[0].sku; date=f.iloc[0].date
        prior=d[(d.sku==sku)&(d.date==date-pd.Timedelta(days=1))].demand_units.iloc[0]
        self.assertEqual(f.iloc[0].lag_1,prior)
        x,y,z=split(order_features(o),a,b,"arrival_date")
        self.assertTrue((x.arrival_date<a).all()); self.assertTrue((y.arrival_date<b).all())
    def test_reorder(self):
        r=reorder_policy(20,4,3,5,0)
        self.assertGreater(r["suggested_order"],0)
        self.assertEqual(reorder_policy(20,4,3,500,0)["suggested_order"],0)
    def test_prediction(self):
        b=load_bundle(); row=pd.read_csv(ROOT/"powerbi/replenishment_plan.csv").iloc[0].to_dict()
        r=scenario(b,row,stock=20,transit=5,lead=4,promotion=False,order_qty=40,price=15)
        self.assertGreaterEqual(r["forecast_units"],0)
        for k in ["stockout_probability","late_probability"]: self.assertTrue(0<=r[k]<=1)
        self.assertGreaterEqual(r["suggested_order"],0)

    def test_report_metrics(self):
        saved=json.loads((ROOT/"reports/metrics.json").read_text())["tasks"]
        hold=pd.read_csv(ROOT/"reports/holdout_demand_stockout.csv")
        late=pd.read_csv(ROOT/"reports/holdout_delays.csv")
        recomputed={
            "demand":regression(hold.demand_units,hold.forecast_units),
            "stockout":classification(hold.stockout,hold.stockout_probability),
            "delay":classification(late.late_delivery,late.late_probability)
        }
        for task,metrics in recomputed.items():
            for metric,value in metrics.items():
                if isinstance(value,list): self.assertEqual(value,saved[task][metric])
                else: self.assertAlmostEqual(value,saved[task][metric],places=10)
    def test_bundle_reproduces_holdout(self):
        bundle=load_bundle()
        daily,orders=read_raw()
        a,b=temporal_cutoffs(daily)
        _,_,d=split(daily_features(daily),a,b)
        _,_,o=split(order_features(orders),a,b,"arrival_date")
        hold=pd.read_csv(ROOT/"reports/holdout_demand_stockout.csv")
        late=pd.read_csv(ROOT/"reports/holdout_delays.csv")
        for task,kind,rows,cols,expected in [
            ("demand","regression",d,DEMAND_NUM,hold.forecast_units),
            ("stockout","classification",d,STOCK_NUM,hold.stockout_probability),
            ("delay","classification",o,DELAY_NUM,late.late_probability)]:
            actual=infer(bundle[task],rows[cols+CATS],kind)
            np.testing.assert_allclose(actual,expected.to_numpy(),rtol=1e-10,atol=1e-10)

if __name__=="__main__": unittest.main()
