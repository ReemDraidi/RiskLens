"""
Step 1 - Extend the Square POS dataset for the fraud/anomaly project.
 
What this script does:
  1. Loads the raw Square POS detail file (never modifies it).
  2. Selects N_STORES stores of different sizes (small, medium, large).
  3. Creates an employees table with morning/evening shifts and days off.
  4. Assigns every transaction to the employee who was logged in on that
     register (device) during that shift.
  5. Adds a small, normal rate of voided transactions.
  6. Saves the extended data to data/processed/.
 
Run from the project folder:
    python 01_extend_dataset.py
"""
from pathlib import Path
 
import numpy as np
import pandas as pd
 
# ============================================================
# CONFIGURATION
# ============================================================
PROJECT_DIR = Path(__file__).resolve().parent
RAW_FILE = PROJECT_DIR / "data" / "raw" / "01_square_item_sales_detail_24mo.csv.gz"
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
 
N_STORES = 5                 # 5 for development; set to 30 for the final run
SEED = 7                     # fixed seed -> same result on every run
VOID_RATE = 0.01             # ~1% of sales are voided in normal operations
EMPLOYEES_PER_SIZE = {"large": 8, "medium": 6, "small": 4}
EVENING_START_HOUR = 15      # Morning: 09:00-14:59, Evening: 15:00-20:59
 
rng = np.random.default_rng(SEED)
 
# ============================================================
# 1. LOAD RAW DATA
# ============================================================
print("Loading raw data...")
df = pd.read_csv(RAW_FILE, dtype={"Customer ID": "string"})
print(f"  Raw rows: {len(df):,} | stores: {df['Location'].nunique()}")
 
# ============================================================
# 2. SELECT STORES OF DIFFERENT SIZES
# ============================================================
# Stores in the raw data come in 3 hidden volume tiers. We rank stores by
# number of transactions and pick evenly spaced ones, so the selection
# always contains small, medium and large stores.
txn_per_store = df.groupby("Location")["Transaction ID"].nunique().sort_values()
positions = np.linspace(0, len(txn_per_store) - 1, min(N_STORES, len(txn_per_store)))
selected_stores = txn_per_store.index[positions.round().astype(int)].unique()
 
df = df[df["Location"].isin(selected_stores)].copy()
 
median_volume = txn_per_store.median()
def size_class(store):
    ratio = txn_per_store[store] / median_volume
    if ratio >= 1.4:
        return "large"
    if ratio <= 0.75:
        return "small"
    return "medium"
 
store_size = {store: size_class(store) for store in selected_stores}
print("  Selected stores:")
for store in selected_stores:
    print(f"    {store:<30} {store_size[store]:<7} {txn_per_store[store]:,} transactions")
 
# ============================================================
# 3. TIME COLUMNS AND SHIFTS
# ============================================================
df["Timestamp"] = pd.to_datetime(df["Date"] + " " + df["Time"])
df["Hour"] = df["Timestamp"].dt.hour
df["Shift"] = np.where(df["Hour"] < EVENING_START_HOUR, "Morning", "Evening")
 
# ============================================================
# 4. EMPLOYEES TABLE
# ============================================================
# Each store gets employees according to its size, split evenly between the
# two shifts. Each employee has 2 consecutive days off per week, which makes
# their working pattern realistic (not everyone works every day).
employee_rows = []
emp_counter = 0
for store in selected_stores:
    n_emp = EMPLOYEES_PER_SIZE[store_size[store]]
    store_code = store.split(" - ")[0].replace("Store ", "S")   # e.g. "S07"
    for k in range(n_emp):
        emp_counter += 1
        first_day_off = int(rng.integers(0, 7))                # 0 = Monday
        employee_rows.append({
            "Employee ID": f"EMP{emp_counter:03d}",
            "Location": store,
            "Store Code": store_code,
            "Home Shift": "Morning" if k % 2 == 0 else "Evening",
            "Day Off 1": first_day_off,
            "Day Off 2": (first_day_off + 1) % 7,
        })
employees = pd.DataFrame(employee_rows)
print(f"  Employees created: {len(employees)}")
 
# ============================================================
# 5. DAILY ROSTER: WHO IS ON WHICH REGISTER?
# ============================================================
# For every store, day and shift, the employees on duty log into the
# registers. Each register (Device Name) is assigned to one employee for the
# whole shift. If fewer employees than registers are on duty, one employee
# covers more than one register (common in small shops).
devices = sorted(df["Device Name"].unique())
dates = sorted(df["Date"].unique())
roster_rows = []
 
for store in selected_stores:
    store_emps = employees[employees["Location"] == store]
    for day in dates:
        weekday = pd.Timestamp(day).weekday()
        for shift in ("Morning", "Evening"):
            shift_emps = store_emps[store_emps["Home Shift"] == shift]
            on_duty = shift_emps[
                (shift_emps["Day Off 1"] != weekday) & (shift_emps["Day Off 2"] != weekday)
            ]["Employee ID"].tolist()
            if not on_duty:
                # Nobody scheduled: one employee from this shift covers the day.
                on_duty = [rng.choice(shift_emps["Employee ID"].tolist())]
            on_duty = list(rng.permutation(on_duty))
            for i, device in enumerate(devices):
                roster_rows.append({
                    "Location": store,
                    "Date": day,
                    "Shift": shift,
                    "Device Name": device,
                    "Employee ID": on_duty[i % len(on_duty)],
                })
roster = pd.DataFrame(roster_rows)
 
df = df.merge(roster, on=["Location", "Date", "Shift", "Device Name"], how="left")
missing = df["Employee ID"].isna().sum()
if missing:
    raise RuntimeError(f"{missing} rows could not be assigned to an employee.")
 
# ============================================================
# 6. NORMAL VOIDS
# ============================================================
# A voided transaction was rung up and then cancelled. In normal operations
# this happens occasionally (customer changes mind, scanning mistake).
# We mark ~1% of sale transactions as voids. Their amounts show what was
# cancelled; they must NOT be counted as revenue.
sale_ids = df.loc[df["Event Type"] == "Payment", "Transaction ID"].unique()
n_voids = int(round(len(sale_ids) * VOID_RATE))
void_ids = rng.choice(sale_ids, size=n_voids, replace=False)
df.loc[df["Transaction ID"].isin(void_ids), "Event Type"] = "Void"
 
# ============================================================
# 7. SAVE
# ============================================================
df = df.sort_values(["Timestamp", "Transaction ID"]).reset_index(drop=True)
df["is_injected_anomaly"] = 0   # filled in Step 2 (anomaly injection)
 
out_transactions = PROCESSED_DIR / "transactions_extended.parquet"
out_employees = PROCESSED_DIR / "employees.csv"
out_roster = PROCESSED_DIR / "roster.csv"
 
try:
    df.to_parquet(out_transactions, index=False)
except ImportError:
    # pyarrow not installed -> fall back to compressed CSV
    # (install it with: pip install pyarrow)
    out_transactions = PROCESSED_DIR / "transactions_extended.csv.gz"
    df.to_csv(out_transactions, index=False)
employees.to_csv(out_employees, index=False)
roster.to_csv(out_roster, index=False)
 
# ============================================================
# 8. SANITY CHECKS (copy these results and send them back)
# ============================================================
print("\n===== SUMMARY =====")
print(f"Rows: {len(df):,}")
print("Rows by event type:")
print(df["Event Type"].value_counts().to_string())
txn_level = df.drop_duplicates("Transaction ID")
print(f"\nVoid rate (of transactions): {(txn_level['Event Type'] == 'Void').mean():.2%}")
per_emp = txn_level.groupby("Employee ID").size()
print(f"Transactions per employee: min {per_emp.min():,} | median {int(per_emp.median()):,} | max {per_emp.max():,}")
print("\nTransactions per shift:")
print(txn_level["Shift"].value_counts().to_string())
print(f"\nSaved:\n  {out_transactions}\n  {out_employees}\n  {out_roster}")

