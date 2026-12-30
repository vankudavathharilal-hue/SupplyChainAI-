# SupplyChainAI — Intelligent Supply Chain Pipeline
Project 04 | Portfolio research demonstration. Runs entirely offline using the bundled, clearly labeled synthetic operations data. It is an ML and data engineering demo, not a production supply-chain optimization product.

## One command in VS Code (Windows)
Extract the folder onto **D:\SupplyChainAI_Streamlit**. Open that folder in VS Code.
```powershell
powershell -ExecutionPolicy Bypass -File .\run_all.ps1
```
The script searches your existing BigMart and Customer Churn environments, verifies core libraries, then runs EDA, training/evaluation, tests, optional MLflow logging and Streamlit. It does not modify a working existing environment. If neither environment works it creates a new local environment and installs dependencies on D:. Logs and temp files are local to D:. Use `-Python "D:\path\to\python.exe"` to specify an existing interpreter. If MLflow is missing, it explicitly skips tracking. Use `-NoMLflow` to train without MLflow. If you only want to open the included pretrained demo:
```powershell
powershell -ExecutionPolicy Bypass -File .\run_all.ps1 -NoTrain
```
The pre-trained bundle uses scikit-learn 1.8.0. If the version differs, retrain with the normal command. Retraining syncs the cloud inference package versions to the local model; do not publish private training data or unrelated artifacts.

Open http://localhost:8504 once Streamlit starts.

## Separate tools (new PowerShell terminal)
Read the interpreter selected by the script:
```powershell
$py = (Get-Content .\.runtime\python_path.txt -Raw).Trim()
& $py -m mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5002
```
Open http://localhost:5002 after a successful tracked training run. SQLite avoids the older filesystem-backend issue. MLflow is optional; its runtime has not been tested in the creation environment.
For notebooks, open a new terminal in the same project and run:
```powershell
$py = (Get-Content .\.runtime\python_path.txt -Raw).Trim()
& $py -m jupyterlab --port 8890
```
Optional local prediction API:
```powershell
$py = (Get-Content .\.runtime\python_path.txt -Raw).Trim()
& $py -m uvicorn api.main:app --port 8004
```
Open http://localhost:8004/docs. Existing env needs FastAPI and Uvicorn.

## Pipeline
- Data validation, daily stock balance and order history, SQLite storage (SQL).
- EDA charts, interpretable numeric and calendar features, lag-1/lag-7 and trailing demand means.
- Demand: Ridge, Random Forest, Histogram Gradient Boosting against historical 7-day mean baseline.
- Stockout and delivery delay: Logistic Regression, Random Forest, Histogram Gradient Boosting.
- Selected model by chronological validation RMSE or ROC-AUC; untouched later holdout. For delay, only already-arrived orders enter train/validation. Demand forecast is rolling one-day-ahead with prior observed demand, not a 63-day recursive forecast.
- Isolation Forest retrospective anomaly monitor; no ground-truth anomaly accuracy.
- Transparent reorder-point/safety-buffer heuristic (not mathematical cost optimization or guaranteed service levels).
- Global permutation importance (not SHAP); deterministic data-based brief (not an LLM).
- Streamlit scenario explorer, test report and Power BI CSVs, optional local FastAPI and MLflow, GitHub CI configuration.
- All data outcomes are simulated. The stockout task is intentionally strongly related to known available inventory, and high synthetic ROC-AUC is not real-world performance. The delivery-delay model is weak; at the fixed 0.5 cutoff it misses many late orders. No production, causal or savings claims.

## Deployment
1. Create an empty GitHub repo named SupplyChainAI.
2. Open the D: project folder. Review all files before public upload; generated data is synthetic. Exclude .venv, secrets, SQLite runtime files and MLflow logs using .gitignore.
```powershell
git init
git add .
git status --short
git commit -m "Project 04 - SupplyChainAI intelligence pipeline"
git branch -M main
git remote add origin https://github.com/vankudavathharilal-hue/SupplyChainAI.git
git push -u origin main
```
3. Streamlit Community Cloud: https://share.streamlit.io/ → Create app → repo `vankudavathharilal-hue/SupplyChainAI`, branch `main`, app.py; choose Python 3.12 if offered. The bundle and CSVs are already included. App requirements are separate from development dependencies; no need to install MLflow/Jupyter in the cloud. Proposed subdomain: supplychain-ai-04 (availability not verified).
4. Verify the app and scenario on the live URL. This package is not uploaded or deployed yet.

## Folder map
```text
data/raw/          Synthetic dataset (two CSVs)
data/processed/    Validated copies, SQLite warehouse (regenerated)
notebooks/         Four editable notebooks
src/               Ingestion, features, EDA, training, planner, insights, scenario
models/            Trained models, versions
reports/           Actual simulation metrics, predictions, charts, comparisons
powerbi/           Pre-populated BI exports, DAX guide and theme
api/               Optional prediction API
tests/             Unit and integration checks
.github/workflows/ GitHub Actions checks
.streamlit/        App theme
app.py             Streamlit UI
run_all.ps1        Reuse environment, run pipeline, launch
requirements.txt   Cloud inference requirements
requirements-dev.txt   Additional local tools
```
See data/README.md for the real DataCo source and schema restrictions. See powerbi/README.md for dashboard creation.
