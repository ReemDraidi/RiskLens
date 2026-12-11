"""
Step 4 - Run the generalised framework from the command line.

Same engine as the Streamlit app: column mapping -> validation -> features
-> detectors + rules -> risk categories, confidence, explanations
-> evaluation on an independent (later) test period -> SQLite database.

Run from the project folder:
    python 04_run_analysis.py                 # all domains
    python 04_run_analysis.py procurement     # one domain
"""
import sys
from pathlib import Path

import pandas as pd

from fraud_system.pipeline import load_config, run_analysis
from fraud_system.schema import auto_map
from fraud_system.storage import save_run

PROJECT_DIR = Path(__file__).resolve().parent
PROCESSED = PROJECT_DIR / "data" / "processed"
DEMO_FILES = {"sales": "transactions_final", "procurement": "procurement_lines", "inventory": "stock_counts", "bank": "paysim_sample"}
pd.set_option("display.width", 200)


def read(stem):
    p = PROCESSED / f"{stem}.parquet"
    return pd.read_parquet(p) if p.exists() else pd.read_csv(PROCESSED / f"{stem}.csv.gz")


def analyse(domain):
    print("\n" + "#" * 70 + f"\n# DOMAIN: {domain}\n" + "#" * 70)
    df = read(DEMO_FILES[domain])
    cfg = load_config(domain)
    mapping, _ = auto_map(df.head(20000), cfg)
    print("Column mapping (automatic):")
    for field, col in mapping.items():
        print(f"  {field:<16} <- {col}")

    results, report = run_analysis(domain, df, mapping, compare=["lof", "random_forest"])
    print("\nValidation report:")
    for severity, msg in report:
        print(f"  [{severity}] {msg}")
    if results is None:
        raise SystemExit("Analysis stopped because of the errors above.")

    for r in results.values():
        f = r["frame"]
        print(f"\n===== {r['level'].title.upper()} =====")
        print(f"Records: {len(f):,} | alerts: {int(f['is_alert'].sum()):,}")
        print(f[f["is_alert"]]["risk_category"].value_counts().to_string())
        if len(r["evaluation"]):
            ev = r["evaluation"].drop(columns="level").copy()
            for c in ("precision", "recall", "precision_at_k", "PR_AUC", "ROC_AUC"):
                ev[c] = ev[c].map("{:.3f}".format)
            print("\nEvaluation on the independent test period (second half of the data):")
            print(ev.to_string(index=False))
            print(r["per_type"].drop(columns="level").to_string(index=False, formatters={"recall": "{:.0%}".format}))
        lc = r.get("learning")
        if lc is not None and len(lc):
            g = lc.set_index("reviews")
            pts = [n for n in (50, 100, 200, 300) if n in g.index]
            print("Learning from reviews (real cases found, with vs without learning): "
                  + " | ".join(f"{n}: {g.at[n, 'found_with_learning']} vs {g.at[n, 'found_without_learning']}"
                               for n in pts) + f"  (of {g['total_real'].iloc[0]})")
        example = f[f["is_alert"]].sort_values("rank_score", ascending=False).iloc[0]
        print(f"\nExample alert: {example['record_id']} | {example['risk_category']} | "
              f"confidence {example['confidence']}")
        print("  " + str(example["explanation"]).replace("\n", "\n  "))

    run_id = save_run(domain, f"{DEMO_FILES[domain]} (demo)", results)
    print(f"\nSaved to database as run #{run_id}: data/fraud_system.db")


for name in sys.argv[1:] or [d for d in DEMO_FILES if list(PROCESSED.glob(DEMO_FILES[d] + ".*"))]:
    analyse(name)
