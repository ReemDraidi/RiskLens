"""Run C / D on UCI Online Retail II with the mapping a user would correct by hand
in the app ('Change the matching'): Invoice -> transaction_id, InvoiceDate -> timestamp,
Customer -> employee_id (stand-in), Store(=Country) -> location, Event Type -> event_type.

Run D additionally treats the shop as open 24h, IN MEMORY ONLY (config/sales.yaml is
not changed), because an online shop has no opening hours.
Then checks known real-world cases: the 80,995-unit PAPER CRAFT order, manual
StockCodes (M, POST, AMAZONFEE, BANK CHARGES ...), huge cancellations.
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
sys.path.insert(0, str(HERE))
import fraud_system.pipeline as pipeline  # noqa: E402
import run_real_data as rr  # noqa: E402

log = []


def say(s=""):
    print(s, flush=True)
    log.append(s)


rr.say = say  # reuse its printing into this log

both, _ = pd.read_pickle(PROJECT / "data/real/online_retail_ii/both_sheets.pkl")
d = pd.read_csv(PROJECT / "data/real/online_retail_ii_derived.csv", encoding="utf-8-sig",
                dtype={"Invoice": str, "StockCode": str, "Customer": str})
MAP = {"transaction_id": "Invoice", "timestamp": "InvoiceDate", "employee_id": "Customer",
       "location": "Store", "event_type": "Event Type", "quantity": "Quantity", "unit_price": "Price",
       "sku": "StockCode"}

say("# RiskLens on UCI Online Retail II, corrected mapping")
say(f"mapping used: {MAP}")


def show(results, title):
    say(f"\n## {title}")
    for lvl, r in results.items():
        if lvl == "employee_day":
            rr.analyse_level_print(lvl, r)
            continue
        fr = r["frame"]
        a = fr[fr["is_alert"]]
        cats, conf = a["risk_category"].value_counts().to_dict(), a["confidence"].value_counts().to_dict()
        fired = a["rules_fired"].str.split(", ").explode()
        say(f"\n### level {lvl}: {len(fr):,} records, {len(a):,} alerts")
        say("  categories: " + ", ".join(f"{c}={cats.get(c, 0)}" for c in rr.CATS))
        say("  confidence: " + ", ".join(f"{c}={conf.get(c, 0)}" for c in ["High", "Medium", "Low"]))
        say("  rules fired on alerts: " + str(fired[fired != ""].value_counts().to_dict()))
        top = a.sort_values(["n_signals", "rank_score"], ascending=False).head(10)
        for i, (_, row) in enumerate(top.iterrows(), 1):
            lines = both[both["Invoice"] == str(row["transaction_id"])]
            main = lines.loc[lines["Quantity"].abs().idxmax()] if len(lines) else None
            what = f" | biggest line: {main['Quantity']:,} x {main['Description']} @ {main['Price']}" if main is not None else ""
            say(f"  {i:>2}. invoice {row['transaction_id']} | {row['risk_category']} | {row['confidence']} | "
                f"{row['timestamp']:%Y-%m-%d %H:%M} | {row['location']} | customer {row['employee_id']} | "
                f"net {row['net_amount']:,.2f} | {len(lines)} lines{what}")
            for line in str(row["explanation"]).splitlines():
                say(f"        {line}")


def run(title):
    t = time.time()
    results, report = pipeline.run_analysis("sales", d, MAP)
    for sev, msg in report:
        say(f"  [{sev}] {msg}")
    say(f"analysis time: {time.time() - t:.1f}s")
    show(results, title)
    return results


resC = run("Run C: corrected mapping, project config unchanged (store hours 9-20)")

orig = pipeline.load_config
pipeline.load_config = lambda dom: {**orig(dom), "settings": {**orig(dom)["settings"], "open_hour": 0, "close_hour": 23}}
resD = run("Run D: corrected mapping + shop treated as open 24h (in memory only)")
pipeline.load_config = orig

# ---- plausibility: known real-world cases
say("\n## Known cases in the data: did Run D flag them?")
tD = resD["transaction"]["frame"].set_index("transaction_id")
rank = tD["rank_score"].rank(ascending=False)
cases = {
    "80,995 x PAPER CRAFT, LITTLE BIRDIE (2011-12-09)": both.loc[both["Quantity"] == 80995, "Invoice"],
    "74,215 x MEDIUM CERAMIC TOP STORAGE JAR (2011-01-18)": both.loc[both["Quantity"] == 74215, "Invoice"],
}
for name, inv in cases.items():
    for i in inv.astype(str):
        if i in tD.index:
            r = tD.loc[i]
            say(f"  {name}: invoice {i}, alert={bool(r['is_alert'])}, {r['risk_category']}, "
                f"rank {int(rank[i]):,} of {len(tD):,}")
        else:
            say(f"  {name}: invoice {i} not in the transaction level")
manual = both[both["StockCode"].isin(["M", "POST", "DOT", "AMAZONFEE", "BANK CHARGES", "ADJUST", "ADJUST2",
                                      "B", "CRUK", "D", "S", "C2", "TEST001", "TEST002"])]
mi = set(manual["Invoice"].astype(str)) & set(tD.index)
flagged = [i for i in mi if tD.loc[i, "is_alert"]]
say(f"  invoices containing manual/fee StockCodes (M, POST, AMAZONFEE, BANK CHARGES, ADJUST...): "
    f"{len(mi):,} in sales level, {len(flagged)} alerted")
big_c = both[both["Invoice"].astype(str).str.startswith("C")].copy()
big_c["value"] = big_c["Quantity"] * big_c["Price"]
worst = big_c.groupby("Invoice")["value"].sum().nsmallest(5)
say(f"  5 largest cancellations (value): {worst.round(2).to_dict()}")
say("  cancellations are refunds: they are not in the transaction level (sales only); "
    "they feed the customer-day level.")
(HERE / "real_data_results_fixed_mapping.md").write_text("\n".join(log), encoding="utf-8")
