"""Train/compare on past data; use a strictly later holdout for final metrics."""
import argparse, json, time
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier, HistGradientBoostingRegressor, HistGradientBoostingClassifier, IsolationForest
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, roc_auc_score, average_precision_score, accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from sklearn.inspection import permutation_importance
from src.data_pipeline import ROOT, prepare
from src.features import *
from src.optimization import reorder_policy

SEED=42

def pipe(nums,model):
    return Pipeline([("transform",ColumnTransformer([("num",StandardScaler(),nums),("cat",OneHotEncoder(handle_unknown="ignore",sparse_output=False),CATS)])),("model",model)])

def regression(y,p):
    return dict(MAE=float(mean_absolute_error(y,p)),RMSE=float(np.sqrt(mean_squared_error(y,p))),R2=float(r2_score(y,p)))

def classification(y,p):
    yhat=(p>=.5).astype(int)
    return dict(ROC_AUC=float(roc_auc_score(y,p)),Average_Precision=float(average_precision_score(y,p)),Accuracy=float(accuracy_score(y,yhat)),Precision=float(precision_score(y,yhat,zero_division=0)),Recall=float(recall_score(y,yhat,zero_division=0)),F1=float(f1_score(y,yhat,zero_division=0)),Confusion_Matrix=confusion_matrix(y,yhat,labels=[0,1]).tolist())

def infer(model,df,kind):
    if kind=="regression": return np.maximum(0,model.predict(df))
    return model.predict_proba(df)[:,1]

def candidates(kind):
    if kind=="regression":
        return {"Ridge":Ridge(alpha=3),"Random forest":RandomForestRegressor(n_estimators=60,min_samples_leaf=4,max_depth=10,n_jobs=2,random_state=SEED),
                "Histogram gradient boosting":HistGradientBoostingRegressor(max_iter=120,max_leaf_nodes=15,random_state=SEED)}
    return {"Logistic regression":LogisticRegression(max_iter=1000),
            "Random forest":RandomForestClassifier(n_estimators=60,min_samples_leaf=5,max_depth=9,random_state=SEED,n_jobs=2),
            "Histogram gradient boosting":HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,min_samples_leaf=10,random_state=SEED)}

def select_task(task,kind,nums,target,train,val,test):
    cols=nums+CATS
    scoring=regression if kind=="regression" else classification
    best=None; results=[]; best_score=float("inf") if kind=="regression" else -float("inf")
    validation_residual_sd=0
    for name,est in candidates(kind).items():
        started=time.time(); model=pipe(nums,est)
        model.fit(train[cols],train[target])
        p=infer(model,val[cols],kind); m=scoring(val[target],p)
        m={k:v for k,v in m.items() if k!="Confusion_Matrix"}
        results.append({"Task":task,"Model":name,"Stage":"Validation",**m,"Seconds":time.time()-started})
        score=m["RMSE" if kind=="regression" else "ROC_AUC"]
        print(task,name,round(score,4),flush=True)
        if (score<best_score if kind=="regression" else score>best_score):
            best_score=score; best=name; validation_residual_sd=float(np.std(val[target].to_numpy()-p))
    # Fit selected architecture only, using data preceding test.
    refit=pd.concat([train,val],ignore_index=True)
    model=pipe(nums,candidates(kind)[best]); model.fit(refit[cols],refit[target])
    predictions=infer(model,test[cols],kind)
    metrics=scoring(test[target],predictions)
    metrics.update({"Selected_Model":best,"Train_Rows":len(train),"Validation_Rows":len(val),"Test_Rows":len(test),"Selection_Metric":"Validation RMSE" if kind=="regression" else "Validation ROC-AUC"})
    # Global association only; computed on held-out set and not used for selection.
    importance=permutation_importance(model,test[cols],test[target],n_repeats=3,random_state=SEED,n_jobs=1,scoring="neg_root_mean_squared_error" if kind=="regression" else "roc_auc")
    imp=pd.DataFrame({"Task":task,"Feature":cols,"Importance":importance.importances_mean}).sort_values("Importance",ascending=False)
    return model,metrics,results,predictions,imp,validation_residual_sd

def log_mlflow(metrics,comparison):
    import mlflow
    # SQLite instead of deprecated filesystem tracking store.
    root=ROOT.as_posix()
    mlflow.set_tracking_uri("sqlite:///"+root+"/mlflow.db")
    mlflow.set_experiment("SupplyChainAI")
    for row in comparison.to_dict("records"):
        with mlflow.start_run(run_name=f"{row['Task']} | {row['Model']}"):
            mlflow.log_params({"task":row["Task"],"model":row["Model"],"seed":SEED,"data":"synthetic","stage":"validation"})
            mlflow.log_metrics({k:float(v) for k,v in row.items() if isinstance(v,(int,float)) and np.isfinite(v)})
    with mlflow.start_run(run_name="Selected models | chronological holdout"):
        mlflow.log_params({"dataset":"synthetic","selection":"chronological validation","version":sklearn.__version__})
        for task,m in metrics["tasks"].items():
            mlflow.log_metrics({f"{task}_{k}":float(v) for k,v in m.items() if isinstance(v,(int,float))})
        mlflow.log_artifacts(str(ROOT/"reports"),artifact_path="reports")
        mlflow.log_artifact(str(ROOT/"models/model_bundle.joblib"),artifact_path="demo_model")
    print("MLflow experiments recorded in mlflow.db.")

def run(track=False):
    daily,orders=prepare()
    out=ROOT/"reports"; models=ROOT/"models"; power=ROOT/"powerbi"
    for p in [out,models,power]: p.mkdir(exist_ok=True)
    val_start,test_start=temporal_cutoffs(daily)
    d=daily_features(daily); o=order_features(orders)
    dt,dv,ds=split(d,val_start,test_start); ot,ov,os=split(o,val_start,test_start,"arrival_date")
    model_bundle={}; metric_tasks={}; all_results=[]; importance=[]; preds={}
    for task,kind,nums,target,tr,va,te in [
        ("demand","regression",DEMAND_NUM,"demand_units",dt,dv,ds),
        ("stockout","classification",STOCK_NUM,"stockout",dt,dv,ds),
        ("delay","classification",DELAY_NUM,"late_delivery",ot,ov,os)]:
        model,metric,rows,pred,imp,sd=select_task(task,kind,nums,target,tr,va,te)
        model_bundle[task]=model; metric_tasks[task]=metric; all_results+=rows; importance.append(imp); preds[task]=pred
        if task=="demand":
            model_bundle["residual_sd"]=sd
            metric["Naive_Test_MAE"]=regression(te[target],te.mean_7)["MAE"]
            metric["Naive_Test_RMSE"]=regression(te[target],te.mean_7)["RMSE"]
    metrics={"data_origin":"SIMULATED operational records; not field validation","validation_start":str(val_start.date()),"test_start":str(test_start.date()),"last_date":str(d.date.max().date()),"tasks":metric_tasks}
    comparison=pd.DataFrame(all_results); comparison.to_csv(out/"model_comparison.csv",index=False)
    pd.concat(importance).to_csv(out/"feature_importance.csv",index=False)
    hold=ds[["date","sku","product","category","warehouse","supplier","demand_units","stockout","available_units","lost_units"]].copy()
    hold["forecast_units"]=preds["demand"]; hold["absolute_error"]=(hold.forecast_units-hold.demand_units).abs(); hold["stockout_probability"]=preds["stockout"]; hold["stockout_prediction"]=(hold.stockout_probability>=.5).astype(int)
    delays=os[["order_id","date","sku","supplier","warehouse","planned_lead_days","order_qty","late_delivery"]].copy()
    delays["late_probability"]=preds["delay"]; delays["late_prediction"]=(delays.late_probability>=.5).astype(int)
    # Historical anomaly detector, retrospective only. No labeled accuracy claim.
    anomaly_cols=["demand_units","lost_units","receipts","ordered_units"]
    detector=IsolationForest(n_estimators=80,contamination=.025,random_state=SEED,n_jobs=2)
    detector.fit(dt[anomaly_cols]); anomaly=daily[["date","sku","product","warehouse"]+anomaly_cols].copy()
    anomaly["anomaly_score"]=-detector.score_samples(anomaly[anomaly_cols]); anomaly["flagged"]=(detector.predict(anomaly[anomaly_cols])==-1).astype(int)
    model_bundle["anomaly"]=detector
    # Next day forecast prepared per SKU using only finalized prior days; assumptions explicit.
    next_rows=[]
    for sku,g in daily.sort_values("date").groupby("sku"):
        last=g.iloc[-1]; date=last.date+pd.Timedelta(days=1)
        next_rows.append({"date":date,"sku":sku,"product":last["product"],"category":last.category,"warehouse":last.warehouse,"supplier":last.supplier,
                          "promotion":0,"unit_price":float(g.loc[g.promotion==0,"unit_price"].iloc[-1]),"planned_lead_days":int(last.planned_lead_days),
                          "lag_1":g.demand_units.iloc[-1],"lag_7":g.demand_units.iloc[-7],"mean_7":g.demand_units.tail(7).mean(),"mean_28":g.demand_units.tail(28).mean(),
                          "available_units":int(last.closing_stock),"in_transit_units":int(last.in_transit_units+last.ordered_units)})
    plan=calendar(pd.DataFrame(next_rows)); plan["forecast_units"]=infer(model_bundle["demand"],plan[DEMAND_NUM+CATS],"regression")
    plan["stockout_probability"]=infer(model_bundle["stockout"],plan[STOCK_NUM+CATS],"classification")
    actions=[reorder_policy(row.forecast_units,model_bundle["residual_sd"],row.planned_lead_days,row.available_units,row.in_transit_units) for row in plan.itertuples()]
    plan=pd.concat([plan,pd.DataFrame(actions)],axis=1)
    model_bundle["sklearn_version"]=sklearn.__version__; model_bundle["data_origin"]="synthetic"
    joblib.dump(model_bundle,models/"model_bundle.joblib",compress=3)
    (models/"versions.json").write_text(json.dumps({"python":"3.12","scikit-learn":sklearn.__version__,"numpy":np.__version__,"pandas":pd.__version__,"joblib":joblib.__version__},indent=2),encoding="utf-8")
    (out/"metrics.json").write_text(json.dumps(metrics,indent=2),encoding="utf-8")
    outputs={"daily_operations":daily,"purchase_orders":orders,"holdout_demand_stockout":hold,"holdout_delays":delays,"anomalies":anomaly,"replenishment_plan":plan,"model_comparison":comparison,
             "test_metrics":pd.DataFrame([{"Task":t,**{k:v for k,v in m.items() if k!="Confusion_Matrix"}} for t,m in metric_tasks.items()])}
    for name,frame in outputs.items():
        frame.to_csv(power/(name+".csv"),index=False)
        if name in ["holdout_demand_stockout","holdout_delays","replenishment_plan","anomalies"]: frame.to_csv(out/(name+".csv"),index=False)
    print(json.dumps(metrics,indent=2))
    if track: log_mlflow(metrics,comparison)
    return metrics

def sync_requirements():
    # Keep cloud inference versions aligned if local retraining uses a different environment.
    import importlib.metadata
    packages=["numpy","pandas","scikit-learn","joblib"]
    lines=[f"{name}=={importlib.metadata.version(name)}" for name in packages]
    lines.append("streamlit>=1.50,<2")
    (ROOT/"requirements.txt").write_text("# Cloud runtime matched to the latest local model.\n"+"\n".join(lines)+"\n",encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--mlflow",action="store_true")
    p.add_argument("--sync-requirements",action="store_true")
    args=p.parse_args(); run(args.mlflow)
    if args.sync_requirements: sync_requirements()
