# Zippto Night Owl | Data Analyst project

**Decision:** Modify the midnight delivery program, do not expand blanket free delivery.

## Start here (no MySQL required)
- `Zippto_Final_Report.pdf`: eight-page report, including one-page CFO memo and the 12 answers with SQL.
- `results/answer_table.csv`: question number, exact answer and SQL.
- `results/unit_economics.csv`: city/band economics. `results/experiment_metrics.csv` and `weekly_experiment.csv`: treatment effects and CIs.
- `analysis.py`: reproducible cleaning, economics, all SQL queries, experiment and bonus analyses. Uses SQLite in memory, not a MySQL server.
- `business_questions.sql`: queries actually executed in the Python pipeline.
- `data/orders_clean.parquet`: 316,981 clean delivered orders, ready for the dashboard.
- `data/orders_clean.csv.gz`: the same clean delivered-order fact table for Power BI; extract with 7-Zip or Python before importing the CSV.
- `data/assigned_users.csv`: all 42,000 assigned customers, including customers with zero orders.
- `data/store_nights.csv`: 896 scheduled store-nights, including explicit zero-demand slots.
- `app.py`: Streamlit dashboard, no DB credentials required.

## Run dashboard locally (Windows, VS Code)
Open this folder in VS Code. Open Terminal > New Terminal.
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```
Open the local URL printed in the terminal (typically http://localhost:8501). If Python is not installed, install a current supported Python version from python.org first. The app needs the parquet data and results folders which are included.

## Publish project (required before submission)
1. Create a NEW public GitHub repository named e.g. zippto-night-owl, after the contest unlock date.
2. Upload this folder's **contents** (not the enclosing ZIP); preserve data/ and results/ directory structure. GitHub web upload or GitHub Desktop can be used. You can omit the redundant gz CSV from the online repo if permitted; keep the parquet.
3. For the report link, open Zippto_Final_Report.pdf in the public repository and copy its URL.
4. Go to Streamlit Community Cloud (https://share.streamlit.io), sign in with your GitHub account, create an app from your public repository and select app.py as its entry point. Deploy.
5. Check both report and dashboard using a private/incognito browser window with no login. Only submit URLs that actually work, publicly. A localhost URL is NOT an eligible live dashboard link.

Verify that you are allowed to publish supplied data before uploading. The cleaned data has pseudonymous customer IDs but no names; the raw dataset is excluded from Git by default.

## Reproduce all analysis
Extract the original contest dataset into a local `raw/` directory (CSV and JSON files directly inside it).
```powershell
.\.venv\Scripts\python.exe analysis.py raw
```
This regenerates the dashboard data and results. An optional report regeneration needs reportlab:
```powershell
.\.venv\Scripts\python.exe -m pip install reportlab
.\.venv\Scripts\python.exe make_report.py
```
The notebook is an alternative walkthrough: open `analysis_notebook.ipynb` with the Python/Jupyter VS Code extensions, select the venv and run cells.

## Power BI option
See POWER_BI_SETUP.md for direct CSV or parquet import and DAX measures; no MySQL is necessary. If your Power BI account cannot publish publicly without login, deploy the prepared Streamlit app instead.

## Definitions & interpretation
- Night: 00:00 <= order timestamp < 04:00 IST. Since launch: 28 Sep 2026 through 22 Nov inclusive.
- Delivered orders only; deduplicate after city/time normalization, exclude test and cancelled records.
- Refunds are negative rows with '-R' suffix. Attach to originating order. Net GMV = gross GMV - refund.
- Cost sheet: net revenue = 22% * (gross GMV - discount) + delivery fee. Refund-adjusted goods margin is reported separately. Store costs are allocated per scheduled night, not omitted when no orders. There are no actual empty store-nights in the dataset.
- Experiment: intent-to-treat user denominators, including users with zero orders. Unadjusted 95% intervals; secondary metrics exploratory. AOV ratio uses customer clusters.
- AI assistance used and documented. Review and run the analysis yourself before asserting independent authorship.

No public repo or externally deployed dashboard is created by this package.
