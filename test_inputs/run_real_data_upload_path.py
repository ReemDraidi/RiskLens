"""UCI Online Retail II through the PLAIN upload path, after the fixes:
read the xlsx like the upload page (all sheets, combined when columns match),
auto_map with no manual corrections, default config + 'Online shop / open 24 hours'.
No database writes. Source: https://archive.ics.uci.edu/dataset/502/online+retail+ii (CC BY 4.0)
"""
import io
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
from fraud_system.schema import auto_map, combine_excel_sheets  # noqa: E402

XLSX = PROJECT / "data/real/online_retail_ii/online_retail_II.xlsx"
CATS = ["High risk", "Policy violation", "Statistical anomaly"]
log = []


def say(s=""):
    print(s, flush=True)
    log.append(s)


t = time.time()
sheets = pd.read_excel(io.BytesIO(XLSX.read_bytes()), sheet_name=None)
df, note = combine_excel_sheets(sheets)
say("# UCI Online Retail II via the plain upload path (after fixes)")
say(f"read time: {time.time() - t:.0f}s | sheets: { {k: len(v) for k, v in sheets.items()} }")
say(f"sheet message shown in the app: {note}")
say(f"rows analysed: {len(df):,}")

mapping, details = auto_map(df.head(20000), load_config("sales"))
say("auto-mapping (no manual changes):")
for f, (col, score, conf) in details.items():
    say(f"  {col!s:14} -> {f:16} {conf} ({score})")
say("  not used: " + ", ".join(str(c) for c in df.columns if c not in mapping.values()))

for title, settings in (("default config", None), ("'Online shop / open 24 hours' ticked", {"always_open": True})):
    t = time.time()
    results, report = run_analysis("sales", df, mapping, settings=settings)
    say(f"\n## Run: {title} ({time.time() - t:.1f}s)")
    for sev, msg in report:
        if sev != "info":
            say(f"  [{sev}] {msg}")
    for lvl, r in results.items():
        fr = r["frame"]
        a = fr[fr["is_alert"]]
        cats = a["risk_category"].value_counts().to_dict()
        fired = a["rules_fired"].str.split(", ").explode()
        say(f"### {lvl}: {len(fr):,} records, {len(a):,} alerts | "
            + ", ".join(f"{c}={cats.get(c, 0)}" for c in CATS)
            + f" | rules: {fired[fired != ''].value_counts().to_dict()}")
        if lvl != "transaction":
            continue
        t_ = fr.set_index(fr["transaction_id"].astype(str))
        rank = t_["rank_score"].rank(ascending=False, method="min")
        for q, name in ((80995, "PAPER CRAFT, LITTLE BIRDIE"), (74215, "MEDIUM CERAMIC TOP STORAGE JAR")):
            inv = str(df.loc[df["Quantity"] == q, "Invoice"].iloc[0])
            say(f"  {q:,} x {name}: invoice {inv}, alert={bool(t_.loc[inv, 'is_alert'])}, "
                f"{t_.loc[inv, 'risk_category']}, rank {int(rank[inv])} of {len(t_):,}")
        top = a.sort_values(["n_signals", "rank_score"], ascending=False).head(5)
        for i, (_, row) in enumerate(top.iterrows(), 1):
            say(f"  top {i}: invoice {row['transaction_id']} | {row['risk_category']} | {row['confidence']} | "
                f"net {row['net_amount']:,.2f} | qty {row['total_qty']:,.0f}")
            for line in str(row["explanation"]).splitlines():
                say(f"        {line}")
(HERE / "real_data_results_upload_path.md").write_text("\n".join(log), encoding="utf-8")
