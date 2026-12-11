"""
Step 5 - Build the procurement and inventory data (domain 2).

Creates two files, each like an export from a real system:

  procurement_lines  one row per purchase-order line, with the full
                     procure-to-pay trail: ordered -> received -> invoiced
  stock_counts       one row per store x product x week: opening stock,
                     received, sold, expected (book) stock, counted stock

Everything is derived from the CLEAN sales data of Step 1, so purchases
follow real demand and stock follows purchases and sales. Then known
suspicious cases are injected and recorded in an answer sheet
(procurement_inventory_anomalies.csv), used ONLY for evaluation.

Run from the project folder:
    python 05_build_procurement_inventory.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent
PROCESSED = PROJECT_DIR / "data" / "processed"
SEED = 21
APPROVAL_LIMIT = 2500        # orders at or above this total need a manager's approval
APPROVER = "MGR-01"          # regional manager who approves large orders
rng = np.random.default_rng(SEED)

ANOMALY_NAMES = {
    "PR1": "Order splitting below the approval limit",
    "PR2": "Inflated unit price",
    "PR3": "Duplicate invoice",
    "PR4": "Invoiced but not received",
    "PR5": "Unusual order quantity",
    "PR6": "Supplier favouritism (expensive supplier)",
    "PR7": "Spending spike for a category",
    "PR8": "Large order without approval",
    "IN1": "Unexplained stock shortage",
    "IN2": "Repeated shrinkage under one stock clerk",
    "IN3": "Inflated stock count (phantom stock)",
}


def load(stem):
    p = PROCESSED / f"{stem}.parquet"
    return pd.read_parquet(p) if p.exists() else pd.read_csv(PROCESSED / f"{stem}.csv.gz")


def save(df, stem):
    try:
        df.to_parquet(PROCESSED / f"{stem}.parquet", index=False)
        return PROCESSED / f"{stem}.parquet"
    except ImportError:
        df.to_csv(PROCESSED / f"{stem}.csv.gz", index=False)
        return PROCESSED / f"{stem}.csv.gz"


answers = []
def record(atype, level, location, ids, start, end, details, employee=""):
    aid = f"{atype}-{sum(a['anomaly_type'] == atype for a in answers) + 1:03d}"
    answers.append({"anomaly_id": aid, "anomaly_type": atype, "type_name": ANOMALY_NAMES[atype],
                    "level": level, "Location": location, "Employee ID": employee,
                    "record_ids": ";".join(map(str, ids)), "date_start": str(start)[:10],
                    "date_end": str(end)[:10], "details": details})
    return aid


# ============================================================
# 1. INPUTS: clean sales + employees
# ============================================================
print("Loading clean sales from Step 1...")
tx = load("transactions_extended")
tx["Timestamp"] = pd.to_datetime(tx["Timestamp"])
employees = pd.read_csv(PROCESSED / "employees.csv")
stores = sorted(tx["Location"].unique())
catalog = (tx.drop_duplicates("SKU")[["SKU", "Item", "Price Point Name", "Category", "Unit Cost"]]
           .set_index("SKU"))
categories = sorted(catalog["Category"].unique())

# Units moved per store x SKU x week (sales out, refunds back in).
sign = tx["Event Type"].map({"Payment": 1, "Refund": -1}).fillna(0)  # voids do not move stock
tx["units_out"] = tx["Qty"].abs() * sign
tx["week_end"] = tx["Timestamp"].dt.to_period("W-SUN").dt.end_time.dt.normalize()
weekly = tx.groupby(["Location", "SKU", "week_end"])["units_out"].sum().rename("sold").reset_index()
weeks = sorted(weekly["week_end"].unique())

# Who buys and who counts stock in each store (from the employees table).
staff = {}
for store in stores:
    ids = employees.loc[employees["Location"] == store, "Employee ID"].tolist()
    staff[store] = {"buyer": ids[0], "backup_buyer": ids[1], "clerks": ids[2:4]}

# ============================================================
# 2. SUPPLIERS: three per category with different prices
# ============================================================
supplier_rows = []
for i, cat in enumerate(categories):
    for j, factor in enumerate((0.97, 1.00, 1.05)):
        supplier_rows.append({"supplier_id": f"SUP-{i + 1}{j + 1}", "category": cat, "price_factor": factor,
                              "supplier_name": f"{cat} Supplier {'ABC'[j]}"})
suppliers = pd.DataFrame(supplier_rows)
# Each store has its own normal mix: a main supplier, a second one, and rarely the third.
store_mix = {(s, c): rng.permutation(suppliers.loc[suppliers["category"] == c, "supplier_id"].to_numpy())
             for s in stores for c in categories}
MIX_P = [0.65, 0.28, 0.07]

# ============================================================
# 3. PURCHASE ORDERS (normal behaviour)
# ============================================================
# Every Monday each store re-orders, per category, what it sold last week
# (x 0.90-1.15). One purchase order = one store + one supplier + one week.
print("Building purchase orders...")
lines = []
po_seq = 0
weekly_cat = weekly.merge(catalog[["Category", "Unit Cost"]].rename(columns={"Unit Cost": "unit_cost"}),
                          left_on="SKU", right_index=True)
for (store, week_end, cat), g in weekly_cat.groupby(["Location", "week_end", "Category"]):
    g = g[g["sold"] > 0]
    if g.empty:
        continue
    po_seq += 1
    supplier = rng.choice(store_mix[(store, cat)], p=MIX_P)
    factor = suppliers.set_index("supplier_id").at[supplier, "price_factor"]
    order_date = week_end + pd.Timedelta(days=1)
    buyer = staff[store]["buyer"] if rng.random() < 0.85 else staff[store]["backup_buyer"]
    for r in g.itertuples(index=False):
        qty = max(1, int(round(r.sold * rng.uniform(0.90, 1.15))))
        price = round(r.unit_cost * factor * rng.uniform(0.98, 1.02), 2)
        lines.append({"po_id": f"PO{po_seq:06d}", "order_date": order_date, "location": store,
                      "supplier_id": supplier, "category": cat, "sku": r.SKU, "item": catalog.at[r.SKU, "Item"],
                      "qty_ordered": qty, "unit_price": price, "requested_by": buyer})
po = pd.DataFrame(lines)

def finish_trail(df):
    """Receipt, invoice and approval columns that follow from the order."""
    df["line_total"] = (df["qty_ordered"] * df["unit_price"]).round(2)
    po_total = df.groupby("po_id")["line_total"].transform("sum")
    df["approved_by"] = np.where(po_total >= APPROVAL_LIMIT, APPROVER, "")
    return df

po = finish_trail(po)
# Normal delivery: nearly always complete; a supplier occasionally ships 1-2 units short
# and then also invoices only what was delivered.
po["qty_received"] = po["qty_ordered"]
short = rng.random(len(po)) < 0.03
po.loc[short, "qty_received"] = np.maximum(0, po.loc[short, "qty_ordered"] - rng.integers(1, 3, short.sum()))
po["receipt_date"] = po["order_date"] + pd.to_timedelta(rng.integers(2, 6, len(po)), unit="D")
po["invoice_qty"] = po["qty_received"]
po["invoice_amount"] = (po["invoice_qty"] * po["unit_price"]).round(2)
inv_no = {p: f"INV{i + 1:06d}" for i, p in enumerate(po["po_id"].unique())}
po["invoice_id"] = po["po_id"].map(inv_no)
po["invoice_date"] = po["receipt_date"] + pd.to_timedelta(rng.integers(0, 4, len(po)), unit="D")
po["is_injected_anomaly"] = 0
po["anomaly_type"] = ""
print(f"  {po['po_id'].nunique():,} purchase orders, {len(po):,} lines; "
      f"{(po.groupby('po_id')['line_total'].sum() >= APPROVAL_LIMIT).mean():.1%} need approval")

# ============================================================
# 4. PROCUREMENT ANOMALIES
# ============================================================
print("Injecting procurement anomalies...")
quiet_months = [m for m in sorted(po["order_date"].dt.to_period("M").astype(str).unique())
                if m[5:7] not in ("11", "12", "01")]
def mark(mask, atype, aid):
    po.loc[mask, ["is_injected_anomaly", "anomaly_type", "anomaly_id"]] = [1, atype, aid]
po["anomaly_id"] = ""

def update_invoice(mask):
    po.loc[mask, "line_total"] = (po.loc[mask, "qty_ordered"] * po.loc[mask, "unit_price"]).round(2)
    po.loc[mask, "invoice_amount"] = (po.loc[mask, "invoice_qty"] * po.loc[mask, "unit_price"]).round(2)

# PR6 - favouritism: for 2 months a store sends ALL orders of a category to its most
# expensive supplier, at an extra 8-15% (e.g. a buyer receiving kickbacks).
combos = [(s, c) for s in stores for c in categories]
for k in rng.choice(len(combos), 5, replace=False):
    store, cat = combos[k]
    m0 = str(rng.choice(quiet_months[:-2]))
    months = [m0, str(pd.Period(m0) + 1)]
    expensive = suppliers[(suppliers["category"] == cat)].sort_values("price_factor")["supplier_id"].iloc[-1]
    m = ((po["location"] == store) & (po["category"] == cat)
         & po["order_date"].dt.to_period("M").astype(str).isin(months) & (po["is_injected_anomaly"] == 0))
    extra = rng.uniform(1.08, 1.15)
    po.loc[m, "supplier_id"] = expensive
    po.loc[m, "unit_price"] = (po.loc[m, "unit_price"] * extra * 1.05 / 0.99).round(2)
    update_invoice(m)
    aid = record("PR6", "supplier_month", store, po.loc[m, "po_id"].unique(), f"{months[0]}-01",
                 f"{months[1]}-28", f"{cat}: all orders to {expensive}, prices +{(extra * 1.06 - 1):.0%}",
                 staff[store]["buyer"])
    mark(m, "PR6", aid)

# PR7 - spending spike: one category-month in a store orders 4-7x the normal quantity.
for k in rng.choice(len(combos), 5, replace=False):
    store, cat = combos[k]
    month = str(rng.choice(quiet_months))
    m = ((po["location"] == store) & (po["category"] == cat)
         & (po["order_date"].dt.to_period("M").astype(str) == month) & (po["is_injected_anomaly"] == 0))
    if not m.any():
        continue
    f = rng.uniform(4, 7)
    before = po.loc[m, "line_total"].sum()
    for col in ("qty_ordered", "qty_received", "invoice_qty"):
        po.loc[m, col] = np.round(po.loc[m, col] * f).astype(int)
    update_invoice(m)
    aid = record("PR7", "supplier_month", store, po.loc[m, "po_id"].unique(), f"{month}-01", f"{month}-28",
                 f"{cat} spend {before:,.0f} -> {po.loc[m, 'line_total'].sum():,.0f}")
    mark(m, "PR7", aid)

normal_idx = lambda: po.index[po["is_injected_anomaly"] == 0]

# PR2 - inflated unit price on single lines (+30-80%).
for i in rng.choice(normal_idx(), 30, replace=False):
    f = rng.uniform(1.3, 1.8)
    old = po.at[i, "unit_price"]
    po.at[i, "unit_price"] = round(old * f, 2)
    update_invoice(po.index == i)
    aid = record("PR2", "purchase_line", po.at[i, "location"], [po.at[i, "po_id"]], po.at[i, "order_date"],
                 po.at[i, "order_date"], f"{po.at[i, 'sku']}: price {old} -> {po.at[i, 'unit_price']}",
                 po.at[i, "requested_by"])
    mark(po.index == i, "PR2", aid)

# PR4 - invoiced in full but only 40-80% received (paid for goods that never arrived).
for i in rng.choice(normal_idx(), 25, replace=False):
    if po.at[i, "qty_ordered"] < 4:
        po.at[i, "qty_ordered"] = po.at[i, "invoice_qty"] = po.at[i, "qty_received"] = 4
    q = po.at[i, "qty_ordered"]
    po.at[i, "qty_received"] = int(q * rng.uniform(0.4, 0.8))
    po.at[i, "invoice_qty"] = q
    update_invoice(po.index == i)
    aid = record("PR4", "purchase_line", po.at[i, "location"], [po.at[i, "po_id"]], po.at[i, "order_date"],
                 po.at[i, "order_date"], f"Invoiced {q}, received {po.at[i, 'qty_received']}")
    mark(po.index == i, "PR4", aid)

# PR5 - unusual order quantity on single lines (x8-12), delivered and invoiced.
for i in rng.choice(normal_idx(), 25, replace=False):
    f = int(rng.integers(8, 13))
    for col in ("qty_ordered", "qty_received", "invoice_qty"):
        po.at[i, col] = po.at[i, col] * f
    update_invoice(po.index == i)
    aid = record("PR5", "purchase_line", po.at[i, "location"], [po.at[i, "po_id"]], po.at[i, "order_date"],
                 po.at[i, "order_date"], f"Quantity x{f}", po.at[i, "requested_by"])
    mark(po.index == i, "PR5", aid)

# PR3 - duplicate invoice: an already-paid line is invoiced again 5-25 days later
# under a new invoice number (same supplier, item, quantity and amount).
dups = []
for i in rng.choice(normal_idx(), 20, replace=False):
    row = po.loc[i].copy()
    row["invoice_id"] = f"INV9{len(dups) + 1:05d}"
    row["invoice_date"] = row["invoice_date"] + pd.Timedelta(days=int(rng.integers(5, 26)))
    aid = record("PR3", "purchase_line", row["location"], [row["po_id"], row["invoice_id"]],
                 row["invoice_date"], row["invoice_date"], f"Invoice repeated for {row['sku']}, "
                 f"{row['invoice_amount']:,.2f}")
    row[["is_injected_anomaly", "anomaly_type", "anomaly_id"]] = [1, "PR3", aid]
    dups.append(row)
po = pd.concat([po, pd.DataFrame(dups)], ignore_index=True)

# PR8 - order above the limit placed without approval.
po_totals = po[po["is_injected_anomaly"] == 0].groupby("po_id")["line_total"].sum()
for pid in rng.choice(po_totals[po_totals >= APPROVAL_LIMIT].index, 10, replace=False):
    m = po["po_id"] == pid
    po.loc[m, "approved_by"] = ""
    aid = record("PR8", "purchase_order", po.loc[m, "location"].iloc[0], [pid], po.loc[m, "order_date"].iloc[0],
                 po.loc[m, "order_date"].iloc[0], f"Total {po_totals[pid]:,.2f} without approval",
                 po.loc[m, "requested_by"].iloc[0])
    mark(m, "PR8", aid)

# PR1 - order splitting: one large purchase is placed as 3-4 orders to the same supplier
# within 2 days, each just under the approval limit, so nobody has to approve it.
new_lines = []
for k in range(8):
    store = rng.choice(stores)
    cat = rng.choice(["Electronics", "Footwear", "Apparel"])
    day0 = pd.Timestamp(str(rng.choice(quiet_months))) + pd.Timedelta(days=int(rng.integers(2, 25)))
    supplier = store_mix[(store, cat)][0]
    factor = suppliers.set_index("supplier_id").at[supplier, "price_factor"]
    skus = catalog[catalog["Category"] == cat].index.to_numpy()
    ids = []
    for part in range(int(rng.integers(3, 5))):
        po_seq += 1
        pid = f"PO{po_seq:06d}"
        ids.append(pid)
        target = APPROVAL_LIMIT * rng.uniform(0.85, 0.98)
        total = 0.0
        for sku in rng.permutation(skus):
            price = round(catalog.at[sku, "Unit Cost"] * factor, 2)
            qty = int(min(40, (target - total) // price))
            if qty < 1:
                continue
            total += qty * price
            new_lines.append({"po_id": pid, "location": store, "supplier_id": supplier, "category": cat,
                              "sku": sku, "item": catalog.at[sku, "Item"], "qty_ordered": qty,
                              "unit_price": price, "requested_by": staff[store]["buyer"],
                              "order_date": day0 + pd.Timedelta(days=int(part > 1))})
            if total > target * 0.97:
                break
    aid = record("PR1", "purchase_order", store, ids, day0, day0 + pd.Timedelta(days=1),
                 f"{len(ids)} orders to {supplier} just under {APPROVAL_LIMIT}", staff[store]["buyer"])
    for ln in new_lines:
        if ln["po_id"] in ids:
            ln.update({"is_injected_anomaly": 1, "anomaly_type": "PR1", "anomaly_id": aid})
split = pd.DataFrame(new_lines)
split["line_total"] = (split["qty_ordered"] * split["unit_price"]).round(2)
split["approved_by"] = ""
split["qty_received"] = split["invoice_qty"] = split["qty_ordered"]
split["invoice_amount"] = split["line_total"]
split["receipt_date"] = split["order_date"] + pd.Timedelta(days=3)
split["invoice_date"] = split["receipt_date"] + pd.Timedelta(days=1)
split["invoice_id"] = "INV8" + split["po_id"].str[-5:]
po = pd.concat([po, split], ignore_index=True)

# Final procurement file: like a procure-to-pay export
po["supplier_name"] = po["supplier_id"].map(suppliers.set_index("supplier_id")["supplier_name"])
proc_cols = ["po_id", "order_date", "location", "supplier_id", "supplier_name", "category", "sku", "item",
             "qty_ordered", "unit_price", "line_total", "requested_by", "approved_by", "receipt_date",
             "qty_received", "invoice_id", "invoice_date", "invoice_qty", "invoice_amount",
             "is_injected_anomaly", "anomaly_type"]
procurement = po.sort_values(["order_date", "po_id", "sku"])[proc_cols].reset_index(drop=True)

# ============================================================
# 5. STOCK COUNTS (weekly book stock vs. counted stock)
# ============================================================
# Book (expected) stock = opening + received - sold. Each week the stock is counted;
# normally a little is missing (damage, small theft, scanning errors): ~0-2%.
print("Building weekly stock counts...")
received = (po.assign(week_end=(po["receipt_date"].dt.to_period("W-SUN").dt.end_time.dt.normalize()))
            .groupby(["location", "sku", "week_end"])["qty_received"].sum())
sold = weekly.set_index(["Location", "SKU", "week_end"])["sold"]
inv_rows = []
for store in stores:
    clerks = staff[store]["clerks"]
    for sku in catalog.index:
        avg = sold.loc[store, sku].mean() if (store, sku) in sold.index.droplevel(2) else 0
        if not avg or np.isnan(avg):
            continue
        stock = int(round(avg * 2)) + 2
        for w_i, w in enumerate(weeks):
            rec = int(received.get((store, sku, w), 0))
            out = int(sold.get((store, sku, w), 0))
            expected = stock + rec - out
            shrink = int(rng.binomial(max(expected, 0), 0.006)) if expected > 0 else 0
            counted = expected - shrink
            inv_rows.append({"count_date": w, "location": store, "sku": sku, "item": catalog.at[sku, "Item"],
                             "category": catalog.at[sku, "Category"], "unit_cost": catalog.at[sku, "Unit Cost"],
                             "opening_qty": stock, "received_qty": rec, "sold_qty": out, "expected_qty": expected,
                             "counted_qty": counted, "counted_by": clerks[w_i % 2]})
            stock = max(counted, 0)
stock = pd.DataFrame(inv_rows)
stock["is_injected_anomaly"] = 0
stock["anomaly_type"] = ""

print("Injecting inventory anomalies...")
ordinary = stock.index[(stock["expected_qty"] >= 6) & ~stock["count_date"].dt.month.isin([11, 12, 1])]
# IN1 - unexplained shortage: 20-50% of the expected stock is missing at one count.
for i in rng.choice(ordinary, 40, replace=False):
    miss = max(3, int(stock.at[i, "expected_qty"] * rng.uniform(0.2, 0.5)))
    stock.at[i, "counted_qty"] = stock.at[i, "expected_qty"] - miss
    aid = record("IN1", "stock_count", stock.at[i, "location"], [f"{stock.at[i, 'sku']}@{stock.at[i, 'count_date']:%Y-%m-%d}"],
                 stock.at[i, "count_date"], stock.at[i, "count_date"], f"{miss} units missing",
                 stock.at[i, "counted_by"])
    stock.loc[i, ["is_injected_anomaly", "anomaly_type"]] = [1, "IN1"]
# IN3 - phantom stock: the count is 25-60% HIGHER than possible (hiding an earlier loss).
for i in rng.choice(stock.index[(stock["is_injected_anomaly"] == 0) & stock.index.isin(ordinary)], 20, replace=False):
    extra = max(3, int(stock.at[i, "expected_qty"] * rng.uniform(0.25, 0.6)))
    stock.at[i, "counted_qty"] = stock.at[i, "expected_qty"] + extra
    aid = record("IN3", "stock_count", stock.at[i, "location"], [f"{stock.at[i, 'sku']}@{stock.at[i, 'count_date']:%Y-%m-%d}"],
                 stock.at[i, "count_date"], stock.at[i, "count_date"], f"{extra} units more than possible",
                 stock.at[i, "counted_by"])
    stock.loc[i, ["is_injected_anomaly", "anomaly_type"]] = [1, "IN3"]
# IN2 - one clerk, 6 weeks in a row, small but repeated losses (6-15%) on valuable items.
for k in range(4):
    store = stores[k % len(stores)]
    clerk = staff[store]["clerks"][k % 2]
    start = pd.Timestamp(rng.choice(weeks[10:-20]))
    period = (stock["count_date"] >= start) & (stock["count_date"] < start + pd.Timedelta(weeks=12))
    m = ((stock["location"] == store) & (stock["counted_by"] == clerk) & period
         & stock["category"].isin(["Electronics", "Footwear", "Accessories"])
         & (stock["expected_qty"] >= 3) & (stock["is_injected_anomaly"] == 0))
    take = np.maximum(1, (stock.loc[m, "expected_qty"] * rng.uniform(0.06, 0.15, m.sum())).astype(int))
    stock.loc[m, "counted_qty"] = stock.loc[m, "expected_qty"] - take
    record("IN2", "clerk_week", store, [clerk], start, start + pd.Timedelta(weeks=12),
           f"{int(take.sum())} units lost over {int(m.sum())} counts", clerk)
    stock.loc[m, ["is_injected_anomaly", "anomaly_type"]] = [1, "IN2"]
stock = stock.sort_values(["count_date", "location", "sku"]).reset_index(drop=True)

# ============================================================
# 6. SAVE + SUMMARY
# ============================================================
p1 = save(procurement, "procurement_lines")
p2 = save(stock, "stock_counts")
ans = pd.DataFrame(answers)
ans.to_csv(PROCESSED / "procurement_inventory_anomalies.csv", index=False)
suppliers.to_csv(PROCESSED / "suppliers.csv", index=False)

print("\n===== SUMMARY =====")
print(f"Procurement lines: {len(procurement):,} | orders: {procurement['po_id'].nunique():,} | "
      f"injected lines: {int(procurement['is_injected_anomaly'].sum()):,}")
print(f"Stock counts: {len(stock):,} | injected rows: {int(stock['is_injected_anomaly'].sum()):,}")
print("\nInjected cases by type:")
print(ans.groupby(["anomaly_type", "type_name"]).size().rename("cases").to_string())
print(f"\nSaved:\n  {p1}\n  {p2}\n  {PROCESSED / 'procurement_inventory_anomalies.csv'}\n  {PROCESSED / 'suppliers.csv'}")
