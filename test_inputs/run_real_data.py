"""RiskLens on REAL data: UCI Online Retail II (UK online gift shop, 2009-2011).
Source: https://archive.ics.uci.edu/dataset/502/online+retail+ii  (CC BY 4.0)
Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository.

Run A: the xlsx exactly as the app reads an upload (pd.read_excel -> FIRST sheet only).
Run B: both sheets + a derived file (data/real/online_retail_ii_derived.csv) with
       stand-ins the shop data lacks: Event Type (Invoice starting with 'C' = refund),
       Store = Country, and Customer ID used in place of an employee.
No results are saved to the app database. Project code is not changed.
"""
import sys
import time
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(PROJECT))
from fraud_system.pipeline import load_config, run_analysis  # noqa: E402
from fraud_system.schema import auto_map  # noqa: E402

REAL = PROJECT / "data/real/online_retail_ii"
XLSX = REAL / "online_retail_II.xlsx"
CATS = ["High risk", "Policy violation", "Statistical anomaly"]
log = []


def say(s=""):
    print(s, flush=True)
    log.append(s)


def load_sheets():
    cache = REAL / "both_sheets.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    t = time.time()
    sheets = pd.read_excel(XLSX, sheet_name=None)
    secs = time.time() - t
    both = pd.concat(sheets.values(), ignore_index=True)
    for c in ("Invoice", "StockCode", "Description"):   # Excel mixes numbers and text here
        both[c] = both[c].where(both[c].isna(), both[c].astype(str))
    info = (secs, {k: len(v) for k, v in sheets.items()})
    pd.to_pickle((both, info), cache)
    return both, info


def analyse(title, df, extra_lines_cols=None):
    say(f"\n## {title}\nrows: {len(df):,} | columns: {list(df.columns)}")
    cfg = load_config("sales")
    mapping, details = auto_map(df.head(20000), cfg)
    say("auto-mapping:")
    for f, (col, score, conf) in details.items():
        say(f"  {col!s:16} -> {f:16} {conf} ({score})")
    say("  not used: " + (", ".join(str(c) for c in df.columns if c not in mapping.values()) or "none"))
    t = time.time()
    results, report = run_analysis("sales", df, mapping)
    for sev, msg in report:
        say(f"  [{sev}] {msg}")
    if results is None:
        say("analysis stopped")
        return None
    say(f"analysis time: {time.time() - t:.1f}s")
    for lvl, r in results.items():
        fr = r["frame"]
        a = fr[fr["is_alert"]]
        cats, conf = a["risk_category"].value_counts().to_dict(), a["confidence"].value_counts().to_dict()
        say(f"\n### level {lvl}: {len(fr):,} records, {len(a):,} alerts")
        say("  categories: " + ", ".join(f"{c}={cats.get(c, 0)}" for c in CATS))
        say("  confidence: " + ", ".join(f"{c}={conf.get(c, 0)}" for c in ["High", "Medium", "Low"]))
        if len(r["rule_errors"]):
            say(f"  rule errors: {r['rule_errors']}")
        fired = a["rules_fired"].str.split(", ").explode()
        say("  rules fired on alerts: " + str(fired[fired != ""].value_counts().to_dict()))
        top = a.sort_values(["n_signals", "rank_score"], ascending=False).head(10)
        for i, (_, row) in enumerate(top.iterrows(), 1):
            extra = ""
            if lvl == "transaction":
                extra = (f" | {row['timestamp']:%Y-%m-%d %H:%M} | {row['location']} | net {row['net_amount']:,.2f}"
                         f" | qty {row['total_qty']:,.0f} (max line {row['max_line_qty']:,.0f})")
            else:
                extra = f" | {row['location']} | txns {row['n_txn']} refunds {row['n_refunds']}"
            say(f"  {i:>2}. {row['record_id']} | {row['risk_category']} | {row['confidence']}{extra}")
            for line in str(row["explanation"]).splitlines():
                say(f"        {line}")
    return results


def main():
    say("# RiskLens on real data: UCI Online Retail II")
    say("Source: UCI Machine Learning Repository, dataset 502 (Chen, 2012), licence CC BY 4.0.")
    both, info = load_sheets()
    both = both.copy()
    say(f"xlsx read time (both sheets, openpyxl): {info[0]:.0f}s; sheets: {info[1]}")
    first_sheet_rows = info[1][next(iter(info[1]))]
    say(f"total rows (both sheets): {len(both):,}")

    # ---- Run A: what the app sees when this xlsx is uploaded (first sheet only)
    raw = both.iloc[:first_sheet_rows]
    analyse("Run A: xlsx as uploaded in the app (first sheet only, no changes)", raw.copy())

    # ---- Run B: both years + clearly-marked stand-ins
    d = both.copy()
    d.insert(1, "Event Type", d["Invoice"].str.upper().str.startswith("C").map({True: "refund", False: "sale"}))
    d["Store"] = d["Country"]
    d = d.rename(columns={"Customer ID": "Customer"})
    d["Customer"] = d["Customer"].astype("Int64").astype("string").fillna("guest")
    d = d.drop(columns=["Country"])
    derived = PROJECT / "data/real/online_retail_ii_derived.csv"
    d.to_csv(derived, index=False, encoding="utf-8-sig")
    say(f"\nderived file written: {derived.relative_to(PROJECT)}")
    res = analyse("Run B: both years, derived stand-ins (Event Type from 'C' invoices, Store=Country, "
                  "Customer as 'employee')", d, )
    # customer mapped to employee_id only if auto_map picks it; otherwise map it by hand
    if res is not None and "employee_day" not in res:
        cfg = load_config("sales")
        mapping, _ = auto_map(d.head(20000), cfg)
        mapping["employee_id"] = "Customer"
        mapping["location"] = "Store"
        mapping["event_type"] = "Event Type"
        say("\n(auto-mapping did not pick Customer as employee; mapped by hand: "
            f"{ {k: mapping[k] for k in ('employee_id', 'location', 'event_type')} })")
        t = time.time()
        results, report = run_analysis("sales", d, mapping)
        say(f"analysis time: {time.time() - t:.1f}s")
        for lvl in ("employee_day",):
            if results and lvl in results:
                analyse_level_print(lvl, results[lvl])
    (HERE / "real_data_results.md").write_text("\n".join(log), encoding="utf-8")


def analyse_level_print(lvl, r):
    fr = r["frame"]
    a = fr[fr["is_alert"]]
    cats, conf = a["risk_category"].value_counts().to_dict(), a["confidence"].value_counts().to_dict()
    say(f"\n### level {lvl} (customer-day stand-in): {len(fr):,} records, {len(a):,} alerts")
    say("  categories: " + ", ".join(f"{c}={cats.get(c, 0)}" for c in CATS))
    say("  confidence: " + ", ".join(f"{c}={conf.get(c, 0)}" for c in ["High", "Medium", "Low"]))
    top = a.sort_values(["n_signals", "rank_score"], ascending=False).head(10)
    for i, (_, row) in enumerate(top.iterrows(), 1):
        say(f"  {i:>2}. {row['record_id']} | {row['risk_category']} | {row['confidence']} | {row['location']}"
            f" | txns {row['n_txn']} refunds {row['n_refunds']}")
        for line in str(row["explanation"]).splitlines():
            say(f"        {line}")


if __name__ == "__main__":
    main()
