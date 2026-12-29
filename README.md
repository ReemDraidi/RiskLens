# RiskLens

**Operational fraud and anomaly detection for small and medium businesses.**

RiskLens reads an ordinary export from a business system (CSV or Excel, in English or Arabic), learns what is normal for each store, employee, supplier or account, and gives a short list of records worth checking. Each alert explains why it was flagged.

> RiskLens **supports decisions; it does not prove fraud.** It never labels a record as fraud by itself. A person reviews each alert and records the decision.

Graduation project by **Reem Draidi**.

- **Live demo:** https://risklens-reem.streamlit.app/
- Code: https://github.com/ReemDraidi/RiskLens

---

## What it flags

| Category | Meaning |
|---|---|
| **Statistical anomaly** | Unusual compared with normal history, but no business rule is broken. Often harmless, sometimes a hidden pattern. |
| **Policy violation** | A written business rule is broken, for example a sale while the store is closed, or an order above the approval limit without approval. |
| **High risk** | A rule is broken and the models agree, or all models strongly agree. These are checked first. |
| Confirmed fraud / False alarm | Set **only by a human reviewer** in the app. |

## Business areas and levels

RiskLens covers 4 business areas and analyses each one at one or more levels (8 levels in total):

| Area | Levels analysed |
|---|---|
| Refund & Sales Anomalies | Sales transactions; Employee behaviour (per day) |
| Procurement & Purchasing | Purchase lines & invoices; Purchase orders & approvals; Monthly spending per category |
| Inventory & Stock | Stock counts; Stock counters (per count date) |
| Bank Payments & Transfers | Bank payments & transfers |

Rules, column names and thresholds for each area are kept in `config/<area>.yaml`. They can be changed without touching the code, including from the **Rules** page of the app. The app checks each rule before saving it: only plain conditions on known columns are accepted, so a rule can never run code.

## How it works

1. **Automatic column matching (`auto_map`)**: RiskLens recognises the columns from their names (English and Arabic aliases) and from their values. Files from different systems work without manual setup, and the user can correct the matching in the app. A confirmed matching is remembered for files with the same columns.
2. **Cleaning**: RiskLens reads Arabic-Indic digits, currency text (`JOD`, `د.أ`), negatives in brackets, European and US number and date formats, Excel serial dates, different encodings (UTF-8, Windows-1256) and delimiters.
3. **Features in context**: Each record is compared with its own context, such as the same store, day, employee, supplier or product. For example, a discount is compared with the employee's usual level and with colleagues in the same store.
4. **Three independent checks**:
   - **YAML business rules**: clear policy breaches.
   - **Robust z-score** (median / MAD): extreme values.
   - **Isolation Forest** (scikit-learn): unusual combinations that break no rule.

   The models learn "normal" from the earlier part of the data (time-based split) and score the later part.
5. **Alert budget**: Each level produces a fixed share of alerts, for example 0.5% of sales transactions and 1% of employee-days. This keeps the review list short enough to check.
6. **Confidence**: Each check that finds a record unusual adds points. A model ranking it in the top 1% of normal history adds 1 point, and the top 0.1% adds 2. A broken rule adds 1 point, and a policy violation adds 2. **3+ points = High, 2 = Medium, 1 = Low.**
7. **Explanations**: Every alert lists its reasons in plain language, for example *"Discounts of 25% over the last 7 working days; usual level 6%."*
8. **Learning from reviews**: Once a reviewer has confirmed at least 3 alerts and rejected at least 3 in an area, a Random Forest is trained on those decisions and moves similar alerts up the list. Decisions from earlier analyses of the same business area are remembered, so a new file starts with this order. Learning changes only the order: no alert is added or removed. The memory is switched off in the shared online demo, which opens with one ready analysis per area. The reviews in these analyses are simulated from the known answers, not made by a person.

Results are stored in a local SQLite file (`data/fraud_system.db`), so no database server is needed.

## Results on data with known answers

The evaluation uses demo data where the anomalies are known: anomalies injected by this project into a public multi-store Square POS dataset (sales, and the procurement and inventory data built from it) and the simulator's own fraud labels in PaySim (bank). The labels are **only used for measuring**, never for detection. Measured on the test period (the later half of the data):

| Level | Test records | Known anomalies | Alerts | Precision | Recall | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sales transactions | 47,616 | 72 | 238 | 0.29 | 0.94 | 0.78 | 0.999 |
| Employee behaviour (per day) | 6,875 | 25 | 69 | 0.29 | 0.80 | 0.49 | 0.94 |
| Purchase lines & invoices | 16,213 | 57 | 81 | 0.70 | 1.00 | 1.00 | 1.00 |
| Purchase orders & approvals | 1,502 | 19 | 20 | 0.95 | 1.00 | 1.00 | 1.00 |
| Monthly spending per category | 306 | 4 | 6 | 0.67 | 1.00 | 1.00 | 1.00 |
| Stock counts | 17,241 | 36 | 37 | 0.97 | 1.00 | 0.99 | 0.99997 |
| Stock counters (per count date) | 229 | 6 | 11 | 0.55 | 1.00 | 0.93 | 0.998 |
| Bank payments & transfers (PaySim) | 314,855 | 224 | 315 | 0.70 | 0.98 | 0.87 | 0.998 |

Precision is limited by the fixed alert budget: when there are fewer real anomalies than alert slots, some alerts are necessarily normal records. The default budget of each level was compared with 50 values from 0.1% to 5%. It was changed only when another value was better in the evaluation and lost no known case, either there or in the alert list of the app. The defaults therefore fit this demo data, and another business may need other values. The **Evaluation** page of the app shows each method on its own (Isolation Forest, robust z-score, rules, and Local Outlier Factor / supervised Random Forest for comparison) next to the combined result.

## Robustness tests

The same sales and bank data was saved in **23 different file formats** that real companies produce, and analysed through the same path as an upload (`test_inputs/run_variants.py`, results in `test_inputs/variants_results.md`). The variants cover:

- Arabic headers and Arabic text values
- Arabic-Indic digits in amounts, quantities, dates and times
- Jordanian currency formats (`JOD 1,250.50`, `JOD (35.00)`, `35.00 د.أ`)
- European `1.250,50` and US number formats, and day-first / month-first dates
- UTF-8, UTF-8 with BOM and Windows-1256 encodings
- Comma, semicolon and tab delimiters
- `.xlsx` files with real date cells and with Excel serial dates

All 23 files loaded and were analysed without errors. All 6 bank files and all sales files with English headers (number formats, dates, delimiters, `.xlsx`) gave **identical** alerts to the clean file. In the sales files with Arabic headers, the transaction alerts were also identical, and the employee level gave 31 of the same 32 alerts. The results file shows 0% overlap for that level only because the test also replaces the employee codes with Arabic names, so the same person has a different ID. `الموظف` (employee) is matched with Low confidence, and the app asks the user to check Low matches.

## Test on real company data

RiskLens was also run, without any changes, on **UCI Online Retail II** (a UK online gift shop, 2009–2011, about 1.07 million rows in 2 Excel sheets). The two sheets were combined automatically, and the columns were matched without manual help. This data has **two known bulk-entry errors** (80,995 and 74,215 units of a single product in one invoice). With the *"Online shop / open 24 hours"* option ticked, both were ranked **#1** out of 41,944 invoices (`test_inputs/run_real_data_upload_path.py`, results in `test_inputs/real_data_results_upload_path.md`).

## Run it locally (Windows)

Requires Python 3.13.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

Then open http://localhost:8501. The app starts with an empty database. Go to **New analysis**, choose an area, keep **Use the demo dataset**, and click **Run analysis**.

The online demo uses the small copies in `demo_data/`. To rebuild the full data in `data/processed/` from the original datasets, place the raw files in `data/raw/` and run the numbered scripts in order (`01_extend_dataset.py`, `02_inject_anomalies.py`, `05_build_procurement_inventory.py`, `08_prepare_paysim.py`).

## Project structure

```
app.py                 Streamlit app (pages: Overview, New analysis, Alerts, Evaluation, Rules, How it works)
ui.py                  Look and feel: colours, cards, tags
fraud_system/          Detection engine
  schema.py            Automatic column matching and cleaning
  domains/             Features per business area
  detectors.py         Isolation Forest and robust z-score
  rules.py             YAML business rules
  pipeline.py          Analysis, categories, confidence, explanations, evaluation
  learning.py          Learning from reviewer decisions
  storage.py           SQLite storage
config/                Rules and column names per area (YAML)
demo_data/             Small demo datasets and ready analyses used by the online demo
test_inputs/           Test scripts, sample files and test results
```

## Datasets and licences

- **Square POS sales data**: Shubho, O. Q. (2026). *A Synthetic Multi-Store Retail Point-of-Sale Transaction Dataset in Square POS Export Format* (Version 1) [Data set]. Mendeley Data. https://doi.org/10.17632/39xdjxgnmf.1. Licence CC BY 4.0. It is the base for the sales data, and the procurement and inventory data are built from it. The anomalies were injected by this project (`02_inject_anomalies.py`).
- **PaySim**: Lopez-Rojas, E. A., Elmir, A., & Axelsson, S. (2016). *PaySim: A financial mobile money simulator for fraud detection.* 28th European Modeling and Simulation Symposium (EMSS), Larnaca, Cyprus. Data from Kaggle (`ealaxi/paysim1`), licence CC BY-SA 4.0. `demo_data/` holds a random sample of 150,000 rows.
- **UCI Online Retail II**: Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D. Licence CC BY 4.0. Used only for testing; it is not included in this repository.

`demo_data/` contains samples derived from the Square POS and PaySim datasets above. They are redistributed under their licences (CC BY 4.0 and CC BY-SA 4.0), with the attribution given here.

## AI assistance

AI tools (Claude by Anthropic) were used to help with coding, testing and documentation. Reem Draidi designed the project, reviewed the results and is responsible for its content.
