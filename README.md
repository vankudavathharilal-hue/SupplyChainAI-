# SupplyChainAI — Supply Chain Intelligence
**Project 04 | Machine learning portfolio demonstration**

A ready-to-run Streamlit app for retail operations, demand forecasting, stockout risk, supplier delivery risk and inventory planning. The model bundle, dataset, reports and Power BI files are already included. No API keys or retraining needed to open the app.

> All data are synthetic, generated for this educational demonstration. The held-out evaluation is real computation on simulated records, not a real-world business validation. In particular, stockout risk is strongly related to inventory in the simulator and delivery-delay predictions are weak.

## Start in VS Code (Windows)
1. Extract this ZIP to **D:\SupplyChainAI_Streamlit** (not C: if space is low).
2. Open that exact folder in VS Code.
3. In PowerShell, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

The launcher finds an existing compatible Python 3.12 environment. If none exists, it creates a project-local `.venv-app` and installs only app dependencies from requirements.txt. Existing environments are not modified. It validates the data and model outputs before launching. Open **http://localhost:8504**. Keep the terminal running (Ctrl+C to stop).

### Manual alternative (if you prefer)
In a fresh Python 3.12 virtual environment, use:
```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv-app
.\.venv-app\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
.\.venv-app\Scripts\python.exe -m streamlit run app.py --server.port 8504
```
Do not use Python 3.14 for the pre-trained bundle. The included model versions match the pinned requirements. The launcher has no need to install JupyterLab, MLflow or matplotlib for the app.

## What is included
- Operations dashboard: demand, fulfillment and lost units, late deliveries, warehouse and category filters.
- Three predictive tasks, selected from three candidate models each using chronological validation: demand (Ridge), stockout (logistic regression), delivery delay (random forest).
- Held-out metrics, model comparison, exact saved test predictions, feature importance and confusion matrices.
- Isolation Forest for historical anomaly detection and transparent reorder/safety stock heuristic.
- Interactive replenishment scenario, Power BI CSVs, four notebooks, SQL analytics, optional MLflow and FastAPI code.
- Three supervised winners and the anomaly detector in `models/model_bundle.joblib`. Candidate comparisons are in `reports/model_comparison.csv`; only the winners were fitted again on pre-test rows and persisted.

## GitHub and Streamlit deployment
Create an empty GitHub repository named `SupplyChainAI`. If you already created a repo, use its exact HTTPS URL rather than the example. Open the extracted project in VS Code. Before pushing, review staged files and confirm no private data or credentials are included.

```powershell
git init
git add .
git status --short
git commit -m "Complete SupplyChainAI portfolio project"
git branch -M main
git remote add origin https://github.com/vankudavathharilal-hue/SupplyChainAI.git
git push -u origin main
```
If an origin already exists, use `git remote set-url origin <actual-repository-url>` instead of `git remote add origin`.

Go to https://share.streamlit.io/ and create an app:
- Repository: `vankudavathharilal-hue/SupplyChainAI`
- Branch: `main`
- Main file: `app.py`
- Python version: **3.12**, if selectable

Check the live app and the Inventory planner's Run scenario button. The app needs only the root requirements.txt; it does not train at startup. No live deployment was made by this package.

## Folder structure
```text
SupplyChainAI_Streamlit/
├── app.py                    Streamlit interface
├── start.ps1                 Simple Windows launcher
├── requirements.txt          App dependencies
├── data/                     Raw/processed synthetic CSVs
├── models/                   Selected trained models and versions
├── reports/                  EDA, validation and test outputs
├── src/                      Ingestion, features, training and inference
├── notebooks/                Four exploratory/training notebooks
├── powerbi/                  CSV exports and dashboard guide
├── tests/                    Data, model, metrics and app tests
├── sql/                      SQL analytics queries
├── api/                      Optional inference API
├── .github/workflows/        CI configuration
├── .streamlit/               App style/settings
├── run_all.ps1               Optional full training launcher
├── requirements-dev.txt      Optional training/Jupyter/MLflow dependencies
├── PIPELINE_GUIDE.md         Detailed reproducibility instructions
└── README.md
```

For EDA, training, comparison, MLflow and JupyterLab, follow PIPELINE_GUIDE.md. Re-training deliberately remains separate from the default app launch. See powerbi/README.md for the Power BI dashboard (CSV exports and guide, not a .pbix).
