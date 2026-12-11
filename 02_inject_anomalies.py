"""
Step 2 - Build the purchases table and inject known anomalies.

What this script does:
  1. Loads the extended transactions from Step 1.
  2. Builds a weekly purchases table (store re-orders from suppliers),
     derived from what each store actually sold, so purchases are
     consistent with sales.
  3. Injects 8 types of suspicious activity (A-H, proposal section 6.3).
  4. Records every injected case in an "answer sheet"
     (injected_anomalies.csv) used later to evaluate the model.

Run from the project folder:
    python 02_inject_anomalies.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

# ============================================================
# CONFIGURATION
# ============================================================
PROJECT_DIR = Path(__file__).resolve().parent
RAW_DIR = PROJECT_DIR / "data" / "raw"
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
CALENDAR_FILE = RAW_DIR / "02_ground_truth_event_calendar.csv"

SEED = 11
TAX_RATE = 0.0825

# How many cases of each type to inject.
N_LARGE_TXN = 40          # A
N_EXCESS_DISCOUNT = 40    # B
N_REFUND_BURSTS = 15      # C
N_ODD_HOURS = 30          # D
N_BEHAVIOR_CHANGE = 4     # E (employees)
N_EXCESS_VOIDS = 4        # F (employees)
N_ODD_QUANTITY = 25       # G (purchase lines)
N_SPEND_SPIKES = 6        # H (store x category x month)
WINDOW_DAYS = 14          # length of E and F episodes

ANOMALY_NAMES = {
    "A": "Unusually large transaction",
    "B": "Excessive discount",
    "C": "Repeated refunds in a short period",
    "D": "Transaction at unusual time",
    "E": "Sudden change in employee discount behavior",
    "F": "Excessive voids by employee",
    "G": "Unusual purchase quantity",
    "H": "Spending spike for a category",
}

rng = np.random.default_rng(SEED)


# ============================================================
# HELPERS
# ============================================================
def load_table(stem):
    """Read data/processed/<stem>.parquet, or the .csv.gz fallback."""
    parquet = PROCESSED_DIR / f"{stem}.parquet"
    if parquet.exists():
        return pd.read_parquet(parquet)
    return pd.read_csv(PROCESSED_DIR / f"{stem}.csv.gz")


def save_table(df, stem):
    try:
        path = PROCESSED_DIR / f"{stem}.parquet"
        df.to_parquet(path, index=False)
    except ImportError:
        path = PROCESSED_DIR / f"{stem}.csv.gz"
        df.to_csv(path, index=False)
    return path


def recompute_money(df, idx, discount_rate):
    """Recalculate all money columns for rows idx, keeping accounting rules
    (Net = Gross + Discounts, Total = Net + Tax) exactly as in the raw data."""
    gross = (df.loc[idx, "Unit Price"] * df.loc[idx, "Qty"]).round(2)
    disc = -(gross * discount_rate).round(2)
    net = (gross + disc).round(2)
    tax = (net * TAX_RATE).round(2)
    df.loc[idx, "Gross Sales"] = gross
    df.loc[idx, "Discounts"] = disc
    df.loc[idx, "Net Sales"] = net
    df.loc[idx, "Tax"] = tax
    df.loc[idx, "Total Collected"] = (net + tax).round(2)
    df.loc[idx, "Gross Profit"] = (net - df.loc[idx, "Unit Cost"] * df.loc[idx, "Qty"]).round(2)


answer_rows = []
def record(atype, level, location, employee="", ids=(), start=None, end=None, details=""):
    anomaly_id = f"ANOM{len(answer_rows) + 1:04d}"
    answer_rows.append({
        "anomaly_id": anomaly_id,
        "anomaly_type": atype,
        "type_name": ANOMALY_NAMES[atype],
        "level": level,
        "Location": location,
        "Employee ID": employee,
        "record_ids": ";".join(map(str, ids)),
        "date_start": str(start)[:10] if start is not None else "",
        "date_end": str(end)[:10] if end is not None else "",
        "details": details,
    })
    return anomaly_id


def mark(df, mask, atype, anomaly_id):
    df.loc[mask, "is_injected_anomaly"] = 1
    df.loc[mask, "anomaly_type"] = atype
    df.loc[mask, "anomaly_id"] = anomaly_id


# ============================================================
# 1. LOAD DATA
# ============================================================
print("Loading data from Step 1...")
tx = load_table("transactions_extended")
tx["Timestamp"] = pd.to_datetime(tx["Timestamp"])
tx["Date"] = tx["Date"].astype(str)
tx["is_injected_anomaly"] = 0
tx["anomaly_type"] = ""
tx["anomaly_id"] = ""

calendar = pd.read_csv(CALENDAR_FILE)
calendar["Event"] = calendar["Event"].fillna("")
# "Ordinary" days: no retail event and not December (heavy promotions).
ordinary_days = set(
    calendar.loc[
        (calendar["Event"] == "") & (pd.to_datetime(calendar["Date"]).dt.month != 12),
        "Date",
    ]
)
print(f"  Transactions rows: {len(tx):,} | ordinary days: {len(ordinary_days)}")

# ============================================================
# 2. BUILD THE PURCHASES TABLE (from clean sales, before injection)
# ============================================================
# Each Monday a store re-orders every product it sold the previous week.
# Ordered quantity = units sold x random factor (0.90-1.15), so purchases
# follow real demand with normal noise. Each category has one supplier.
sales = tx[tx["Event Type"] == "Payment"].copy()
sales["Week End"] = sales["Timestamp"].dt.to_period("W-SUN").dt.end_time.dt.normalize()

weekly = (
    sales.groupby(["Location", "Week End", "Category", "Item", "SKU", "Unit Cost"], as_index=False)
    .agg(units_sold=("Qty", "sum"))
)
weekly["Qty Ordered"] = np.maximum(
    1, np.round(weekly["units_sold"] * rng.uniform(0.90, 1.15, len(weekly)))
).astype(int)
weekly["Unit Purchase Cost"] = (weekly["Unit Cost"] * rng.uniform(0.97, 1.03, len(weekly))).round(2)

suppliers = {c: f"SUP-{i + 1:02d}" for i, c in enumerate(sorted(weekly["Category"].unique()))}
purchases = pd.DataFrame({
    "Purchase ID": [f"PO{i + 1:06d}" for i in range(len(weekly))],
    "Order Date": (weekly["Week End"] + pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d"),
    "Location": weekly["Location"],
    "Supplier ID": weekly["Category"].map(suppliers),
    "Category": weekly["Category"],
    "Item": weekly["Item"],
    "SKU": weekly["SKU"],
    "Qty Ordered": weekly["Qty Ordered"],
    "Unit Purchase Cost": weekly["Unit Purchase Cost"],
})
purchases["Total Cost"] = (purchases["Qty Ordered"] * purchases["Unit Purchase Cost"]).round(2)
purchases["is_injected_anomaly"] = 0
purchases["anomaly_type"] = ""
purchases["anomaly_id"] = ""
print(f"  Purchase lines created: {len(purchases):,}")

# ============================================================
# 3. TRANSACTION-LEVEL ANOMALIES (A, B, D)
# ============================================================
# Pick distinct normal sale transactions so the types never overlap.
txn_info = (
    tx[tx["Event Type"] == "Payment"]
    .groupby("Transaction ID")
    .agg(Location=("Location", "first"), Employee=("Employee ID", "first"),
         Date=("Date", "first"), Timestamp=("Timestamp", "first"))
)
ordinary_txns = txn_info[txn_info["Date"].isin(ordinary_days)].index.to_numpy()
n_needed = N_LARGE_TXN + N_EXCESS_DISCOUNT + N_ODD_HOURS
chosen = rng.choice(ordinary_txns, size=n_needed, replace=False)
large_ids = chosen[:N_LARGE_TXN]
discount_ids = chosen[N_LARGE_TXN:N_LARGE_TXN + N_EXCESS_DISCOUNT]
odd_hour_ids = chosen[N_LARGE_TXN + N_EXCESS_DISCOUNT:]

# A - quantities multiplied 6-12x (e.g. a "sale" used to move stock out).
for tid in large_ids:
    m = tx["Transaction ID"] == tid
    idx = tx.index[m]
    old_rate = (-tx.loc[idx, "Discounts"] / tx.loc[idx, "Gross Sales"]).fillna(0)
    factor = int(rng.integers(6, 13))
    tx.loc[idx, "Qty"] = tx.loc[idx, "Qty"] * factor
    recompute_money(tx, idx, old_rate)
    info = txn_info.loc[tid]
    aid = record("A", "transaction", info.Location, info.Employee, [tid], info.Date, info.Date,
                 f"Quantities multiplied by {factor}")
    mark(tx, m, "A", aid)

# B - 60-90% discount on an ordinary day (normal max outside events is 20%).
for tid in discount_ids:
    m = tx["Transaction ID"] == tid
    rate = round(float(rng.uniform(0.60, 0.90)), 2)
    recompute_money(tx, tx.index[m], rate)
    info = txn_info.loc[tid]
    aid = record("B", "transaction", info.Location, info.Employee, [tid], info.Date, info.Date,
                 f"Discount {rate:.0%} on all lines")
    mark(tx, m, "B", aid)

# D - moved outside opening hours (store opens 09:00-20:59).
for tid in odd_hour_ids:
    m = tx["Transaction ID"] == tid
    hour = int(rng.choice([6, 7, 8, 21, 22, 23]))
    minute = int(rng.integers(0, 60))
    tx.loc[m, "Time"] = f"{hour:02d}:{minute:02d}"
    tx.loc[m, "Hour"] = hour
    tx.loc[m, "Timestamp"] = pd.to_datetime(tx.loc[m, "Date"] + f" {hour:02d}:{minute:02d}")
    info = txn_info.loc[tid]
    aid = record("D", "transaction", info.Location, info.Employee, [tid], info.Date, info.Date,
                 f"Time changed to {hour:02d}:{minute:02d}")
    mark(tx, m, "D", aid)

# ============================================================
# 4. EMPLOYEE-LEVEL ANOMALIES (C, E, F)
# ============================================================
employees = tx["Employee ID"].unique()
special = rng.choice(employees, size=N_BEHAVIOR_CHANGE + N_EXCESS_VOIDS, replace=False)
behavior_emps = special[:N_BEHAVIOR_CHANGE]
void_emps = special[N_BEHAVIOR_CHANGE:]

ordinary_sorted = sorted(ordinary_days)
def pick_window():
    start = pd.Timestamp(str(rng.choice(ordinary_sorted[: max(1, len(ordinary_sorted) - WINDOW_DAYS)])))
    return start, start + pd.Timedelta(days=WINDOW_DAYS - 1)

# E - for 2 weeks the employee gives large discounts (30-50%) on ~70% of sales.
for emp in behavior_emps:
    start, end = pick_window()
    in_window = (
        (tx["Employee ID"] == emp) & (tx["Event Type"] == "Payment")
        & (tx["Timestamp"].dt.normalize().between(start, end))
        & (tx["is_injected_anomaly"] == 0)
    )
    txns = tx.loc[in_window, "Transaction ID"].unique()
    hit = txns[rng.random(len(txns)) < 0.70]
    m = tx["Transaction ID"].isin(hit)
    for tid in hit:
        recompute_money(tx, tx.index[tx["Transaction ID"] == tid], round(float(rng.uniform(0.30, 0.50)), 2))
    location = tx.loc[tx["Employee ID"] == emp, "Location"].iloc[0]
    aid = record("E", "employee_period", location, emp, hit, start, end,
                 f"{len(hit)} of {len(txns)} sales discounted 30-50%")
    mark(tx, m, "E", aid)

# F - for 2 weeks the employee voids ~15% of sales (normal is ~1%).
for emp in void_emps:
    start, end = pick_window()
    in_window = (
        (tx["Employee ID"] == emp) & (tx["Event Type"] == "Payment")
        & (tx["Timestamp"].dt.normalize().between(start, end))
        & (tx["is_injected_anomaly"] == 0)
    )
    txns = tx.loc[in_window, "Transaction ID"].unique()
    hit = txns[rng.random(len(txns)) < 0.15]
    m = tx["Transaction ID"].isin(hit)
    tx.loc[m, "Event Type"] = "Void"
    location = tx.loc[tx["Employee ID"] == emp, "Location"].iloc[0]
    aid = record("F", "employee_period", location, emp, hit, start, end,
                 f"{len(hit)} of {len(txns)} sales voided")
    mark(tx, m, "F", aid)

# C - burst of 5-8 cash refunds by one employee within one hour.
work_days = (
    tx[(tx["Event Type"] == "Payment") & (tx["Date"].isin(ordinary_days))]
    [["Employee ID", "Date", "Location", "Shift", "Device Name"]]
    .drop_duplicates(["Employee ID", "Date"])
    .reset_index(drop=True)
)
work_days = work_days[~work_days["Employee ID"].isin(special)]
burst_days = work_days.iloc[rng.choice(len(work_days), size=N_REFUND_BURSTS, replace=False)]
catalog = tx[tx["Event Type"] == "Payment"].drop_duplicates("SKU")[
    ["Category", "Item", "Price Point Name", "SKU", "Unit Price", "Unit Cost"]
].reset_index(drop=True)

new_rows = []
template_cols = list(tx.columns)
for k, row in enumerate(burst_days.itertuples(index=False)):
    n_refunds = int(rng.integers(5, 9))
    first_hour = int(rng.integers(9, 14)) if row.Shift == "Morning" else int(rng.integers(15, 20))
    minutes = np.sort(rng.integers(0, 60, n_refunds))
    ids = []
    for j in range(n_refunds):
        item = catalog.iloc[int(rng.integers(0, len(catalog)))]
        price = float(item["Unit Price"])
        tax = round(price * TAX_RATE, 2)
        tid = f"INJR{k + 1:03d}{j + 1:02d}"
        ids.append(tid)
        time = f"{first_hour:02d}:{int(minutes[j]):02d}"
        new_rows.append({
            "Date": row.Date, "Time": time, "Time Zone": "CST",
            "Category": item["Category"], "Item": item["Item"], "Qty": -1,
            "Price Point Name": item["Price Point Name"], "SKU": item["SKU"],
            "Unit Price": price, "Gross Sales": -price, "Discounts": 0.0, "Net Sales": -price,
            "Tax": -tax, "Total Collected": round(-(price + tax), 2), "Transaction ID": tid,
            "Payment Method": "Cash", "Device Name": row._4, "Location": row.Location,
            "Customer ID": pd.NA, "Event Type": "Refund",
            "Unit Cost": float(item["Unit Cost"]),
            "Gross Profit": round(-price + float(item["Unit Cost"]), 2),
            "Timestamp": pd.Timestamp(f"{row.Date} {time}"), "Hour": first_hour,
            "Shift": row.Shift, "Employee ID": row._0,
        })
    aid = record("C", "employee_period", row.Location, row._0, ids, row.Date, row.Date,
                 f"{n_refunds} cash refunds within one hour")
    for r in new_rows[-n_refunds:]:
        r.update({"is_injected_anomaly": 1, "anomaly_type": "C", "anomaly_id": aid})

tx = pd.concat([tx, pd.DataFrame(new_rows)[template_cols]], ignore_index=True)

# ============================================================
# 5. PURCHASE-LEVEL ANOMALIES (G, H)
# ============================================================
purchases["Month"] = purchases["Order Date"].str[:7]
months = sorted(m for m in purchases["Month"].unique() if m[5:7] not in ("12", "01"))

# H - all orders of one category in one store-month multiplied 4-7x
#     (like normally spending ~600 and suddenly ~4,000).
combos = purchases[purchases["Month"].isin(months)][["Location", "Category", "Month"]].drop_duplicates()
spike = combos.iloc[rng.choice(len(combos), size=N_SPEND_SPIKES, replace=False)]
for row in spike.itertuples(index=False):
    m = (
        (purchases["Location"] == row.Location) & (purchases["Category"] == row.Category)
        & (purchases["Month"] == row.Month)
    )
    factor = round(float(rng.uniform(4, 7)), 1)
    before = purchases.loc[m, "Total Cost"].sum()
    purchases.loc[m, "Qty Ordered"] = np.round(purchases.loc[m, "Qty Ordered"] * factor).astype(int)
    purchases.loc[m, "Total Cost"] = (purchases.loc[m, "Qty Ordered"] * purchases.loc[m, "Unit Purchase Cost"]).round(2)
    after = purchases.loc[m, "Total Cost"].sum()
    aid = record("H", "store_category_month", row.Location, "", purchases.loc[m, "Purchase ID"],
                 f"{row.Month}-01", f"{row.Month}-28",
                 f"{row.Category} spending {before:,.0f} -> {after:,.0f} (x{factor})")
    mark(purchases, m, "H", aid)

# G - single purchase lines with 8-12x the normal quantity.
candidates = purchases.index[purchases["is_injected_anomaly"] == 0]
for i in rng.choice(candidates, size=N_ODD_QUANTITY, replace=False):
    factor = int(rng.integers(8, 13))
    old_qty = int(purchases.at[i, "Qty Ordered"])
    purchases.at[i, "Qty Ordered"] = old_qty * factor
    purchases.at[i, "Total Cost"] = round(old_qty * factor * purchases.at[i, "Unit Purchase Cost"], 2)
    aid = record("G", "purchase", purchases.at[i, "Location"], "", [purchases.at[i, "Purchase ID"]],
                 purchases.at[i, "Order Date"], purchases.at[i, "Order Date"],
                 f"Qty {old_qty} -> {old_qty * factor}")
    mark(purchases, purchases.index == i, "G", aid)

purchases = purchases.drop(columns="Month")

# ============================================================
# 6. SAVE
# ============================================================
tx = tx.sort_values(["Timestamp", "Transaction ID"]).reset_index(drop=True)
answers = pd.DataFrame(answer_rows)

tx_path = save_table(tx, "transactions_final")
po_path = save_table(purchases, "purchases_final")
ans_path = PROCESSED_DIR / "injected_anomalies.csv"
answers.to_csv(ans_path, index=False)

# ============================================================
# 7. SUMMARY (copy these results and send them back)
# ============================================================
print("\n===== SUMMARY =====")
print("Injected cases by type:")
summary = answers.groupby(["anomaly_type", "type_name"]).size().rename("cases")
print(summary.to_string())
txn_level = tx.drop_duplicates("Transaction ID")
print(f"\nTransactions: {len(txn_level):,} | injected: {txn_level['is_injected_anomaly'].sum():,} "
      f"({txn_level['is_injected_anomaly'].mean():.2%})")
print(f"Purchase lines: {len(purchases):,} | injected: {purchases['is_injected_anomaly'].sum():,} "
      f"({purchases['is_injected_anomaly'].mean():.2%})")
print(f"\nSaved:\n  {tx_path}\n  {po_path}\n  {ans_path}")
