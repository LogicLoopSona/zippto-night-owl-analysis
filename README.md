# Zippto Night Owl — India AI Open · Data Analyst (Build)

**Decision intelligence for late-night delivery.** Official v1.1 challenge data, 16 weeks; launch 28 September–22 November 2026 IST. The primary question is whether night delivery should expand.

## Key findings

- 316,981 clean delivered orders; 29,343 night orders since launch (16.89%).
- Night contribution: −₹21.52/order, −₹631,513 total, vs daytime +₹97.17/order.
- 85.72% night repeat; 80.31% night on-time vs 66.58% day.
- Free delivery: 14.85% higher night orders per assigned user (not proof of profit).
- Recommendation: hold expansion, controlled Bengaluru pilot and investigate store-night footprint.

## Live dashboard

[Open Zippto Night Owl](https://zippto-night-owl-intelligence.streamlit.app/) — deployed on Streamlit Community Cloud. Public sharing enabled; city and date filters tested against the full cohort.

## Deliverables

- [Full PDF report with one-page CFO memo and all 12 SQL answers](report/Zippto_Night_Owl_Report.pdf)
- [Report in Markdown](report/REPORT.md)
- [Executable SQL](sql/queries.sql) and [answer outputs](results/answers.json)
- [Cleaning / analysis pipeline](analysis.py), [aggregate daily data](results/daily.csv), [audit](results/audit.json), [reconciliation tests](tests/test_results.py)
- [Streamlit app](app.py): city/date filters, economics, service, experiment, answer explanations and downloads.

## Reproduce

Use Python 3.11+ and the official competition ZIP (not committed to protect underlying records / distribution rights). Extract it to a private directory such as `raw/`, containing `orders.csv`, `stores.csv`, `experiment_assignment.csv`, `cost_sheet.json` and `cost_rider_by_hour.csv`.

```bash
python -m venv .venv
# Activate the environment for your OS
pip install -r requirements.txt
python analysis.py --data raw
python -m unittest discover -s tests -v
streamlit run app.py
# optional report regeneration
pip install reportlab
python report/generate_report.py
```

The pipeline creates an in-memory SQLite database and executes all 12 labelled queries. Outputs contain only historical aggregates, no raw IDs, personal records, credentials or APIs. Dashboard runs without raw records. The original data remains with the participant. Data and queries use fixed launch window, original-order refund attribution, and all eligible store-night fixed costs.

## Deploy to Streamlit Community Cloud

Choose `LogicLoopSona/zippto-night-owl-analysis`, branch `main`, main file `app.py`. Use Python 3.11 or 3.12. No secrets required. Confirm a public app opens without login and test filters. Do not represent a URL as live before verification.

## AI disclosure / limitations

AI assisted data engineering, SQL, dashboard, report drafting and testing; the participant must run the project, independently review underlying data, explain the queries and decision, and accurately describe assistance per competition rules. Commit history reflects real work dates; do not backdate commits. Dataset is challenge data, not real-time company operations. The experiment is descriptive intent-to-treat, not evidence of treatment profitability or statistical certainty. Contribution uses the provided cost formula; see report's refund sensitivity. No unsupported claim of sole authorship.
