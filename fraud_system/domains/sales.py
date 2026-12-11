"""
Domain module: Refund & Sales anomalies.

Input: canonical sales lines (one row per item line or per transaction)
with fields such as transaction_id, timestamp, location, employee_id,
event_type (sale / refund / void), quantity, amounts, payment_method.

Output: two analysis levels
  transaction   - one row per sale (amount, discount, time)
  employee_day  - one row per employee per day (refunds, voids, discounts)

Every feature compares a record with what is normal in its CONTEXT (same
store, same day, same employee, same shift), and keeps only the risky
direction (more than normal), because less-than-normal is not suspicious.
"""
import numpy as np
import pandas as pd

from ..schema import safe_div
from .base import Level


def _amounts(df):
    d = df.copy()
    disc = d["discount_amount"].abs() if "discount_amount" in d else 0.0
    if "gross_amount" in d:
        gross = d["gross_amount"]
    elif "unit_price" in d:
        gross = d["unit_price"] * d["quantity"]
    else:
        gross = d["net_amount"] + disc
    net = d["net_amount"] if "net_amount" in d else gross - disc
    d["gross_amount"], d["discount_amount"], d["net_amount"] = gross, disc, net
    return d


def _labels(d):
    d["label"] = (pd.to_numeric(d["label"], errors="coerce").fillna(0).astype(int)
                  if "label" in d else 0)
    d["label_type"] = d["label_type"].astype("string").fillna("") if "label_type" in d else ""
    return d


def build_levels(canon, settings):
    open_h, close_h = settings.get("open_hour", 0), settings.get("close_hour", 23)
    d = _labels(_amounts(canon))
    d["date"] = d["timestamp"].dt.normalize()
    d["hour"] = d["timestamp"].dt.hour
    if "employee_id" not in d:
        d["employee_id"] = "Unknown"
    levels = {}

    # ================= LEVEL 1: TRANSACTION =================
    sales = d[d["event_type"] == "sale"]
    t = sales.groupby("transaction_id").agg(
        timestamp=("timestamp", "first"), date=("date", "first"), hour=("hour", "first"),
        location=("location", "first"), employee_id=("employee_id", "first"),
        net_amount=("net_amount", "sum"), gross_amount=("gross_amount", "sum"),
        discount_amount=("discount_amount", "sum"), total_qty=("quantity", "sum"),
        max_line_qty=("quantity", "max"), label=("label", "max"), label_type=("label_type", "max"),
    ).reset_index()
    t["discount_rate"] = safe_div(t["discount_amount"], t["gross_amount"])
    t["store_median_amount"] = t.groupby("location")["net_amount"].transform("median")
    t["store_median_qty"] = t.groupby("location")["total_qty"].transform("median")
    t["day_avg_discount"] = t.groupby("date")["discount_rate"].transform("mean")
    t["amount_ratio"] = safe_div(t["net_amount"], t["store_median_amount"])

    t["amount_vs_store"] = (np.log1p(t["net_amount"].clip(lower=0))
                            - np.log1p(t["store_median_amount"])).clip(lower=0)
    t["qty_vs_store"] = pd.Series(safe_div(t["total_qty"], t["store_median_qty"])).clip(lower=1).to_numpy()
    t["discount_vs_day"] = (t["discount_rate"] - t["day_avg_discount"]).clip(lower=0)
    if settings.get("always_open"):   # online shop / open 24h: no opening-hours check
        t["hours_outside_open"] = 0
    else:
        t["hours_outside_open"] = np.maximum(0, open_h - t["hour"]) + np.maximum(0, t["hour"] - close_h)
    t["record_id"] = t["transaction_id"]
    levels["transaction"] = Level(
        name="transaction", title="Transactions", frame=t,
        features=["amount_vs_store", "qty_vs_store", "max_line_qty", "discount_rate",
                  "discount_vs_day", "hours_outside_open"],
        display=["transaction_id", "timestamp", "location", "employee_id", "net_amount",
                 "discount_rate", "total_qty"],
    )

    # ================= LEVEL 2: EMPLOYEE-DAY =================
    if (d["employee_id"].notna() & (d["employee_id"] != "Unknown").fillna(False)).any():
        d = d.sort_values("timestamp")
        if "shift" not in d:
            d["shift"] = np.where(d["hour"] < settings.get("shift_change_hour", 15), "Morning", "Evening")
        txn = d.drop_duplicates("transaction_id").copy()
        money = sales.groupby("transaction_id")[["gross_amount", "discount_amount"]].sum()
        txn = txn.drop(columns=["gross_amount", "discount_amount"]).join(money, on="transaction_id")

        refunds = txn[txn["event_type"] == "refund"]

        def max_in_hour(times):
            s = pd.Series(1, index=pd.DatetimeIndex(times).sort_values())
            return int(s.rolling("60min").sum().max()) if len(s) else 0

        keys = ["employee_id", "date"]
        if len(refunds):
            burst = refunds.groupby(keys)["timestamp"].apply(max_in_hour).rename("max_refunds_1h").reset_index()
            refund_value = refunds.groupby(keys)["net_amount"].sum().abs().rename("refund_value").reset_index()
        else:
            burst = pd.DataFrame(columns=keys + ["max_refunds_1h"])
            refund_value = pd.DataFrame(columns=keys + ["refund_value"])
        if "payment_method" in refunds and (refunds["payment_method"] == "cash").any():
            cash = (refunds[refunds["payment_method"] == "cash"].groupby(keys).size()
                    .rename("cash_refunds").reset_index())
        else:
            cash = pd.DataFrame(columns=keys + ["cash_refunds"])

        txn["is_refund"] = (txn["event_type"] == "refund").astype(int)
        txn["is_void"] = (txn["event_type"] == "void").astype(int)
        e = txn.groupby(["employee_id", "date"]).agg(
            location=("location", "first"), shift=("shift", "first"),
            n_txn=("transaction_id", "size"), n_refunds=("is_refund", "sum"), n_voids=("is_void", "sum"),
            gross=("gross_amount", "sum"), disc=("discount_amount", "sum"),
        ).reset_index()
        for part in (burst, cash, refund_value):
            part["date"] = pd.to_datetime(part["date"])
            e = e.merge(part, on=keys, how="left")
        e[["max_refunds_1h", "cash_refunds", "refund_value"]] = (
            e[["max_refunds_1h", "cash_refunds", "refund_value"]].astype(float).fillna(0))

        e["refund_rate"] = safe_div(e["n_refunds"], e["n_txn"])
        e["peer_refund_rate"] = e.groupby(["location", "date", "shift"])["refund_rate"].transform("mean")
        e["refund_rate_vs_peers"] = (e["refund_rate"] - e["peer_refund_rate"]).clip(lower=0)

        # Behaviour over the last 7 working days (one noisy day is not a pattern).
        e = e.sort_values(["employee_id", "date"]).reset_index(drop=True)
        roll = (e.groupby("employee_id")[["n_txn", "n_voids", "gross", "disc"]]
                .rolling(7, min_periods=1).sum().reset_index(level=0, drop=True))
        e["void_rate_7d"] = safe_div(roll["n_voids"], roll["n_txn"])
        e["discount_rate_7d"] = safe_div(roll["disc"], roll["gross"])
        for col in ("void_rate_7d", "discount_rate_7d"):
            e[f"usual_{col}"] = e.groupby("employee_id")[col].transform("median")
            e[f"peer_{col}"] = e.groupby(["location", "date"])[col].transform("median")
            e[f"{col}_vs_self"] = (e[col] - e[f"usual_{col}"]).clip(lower=0)
            e[f"{col}_vs_peers"] = (e[col] - e[f"peer_{col}"]).clip(lower=0)

        # Labels (only for evaluation): which injected/known cases belong here.
        level_types = settings.get("label_types", {}).get("employee_day")
        lab = d[d["label"] == 1]
        if level_types:
            lab = lab[lab["label_type"].isin(level_types)]
        lab = lab.groupby(["employee_id", "date"])["label_type"].max().rename("label_type")
        e = e.join(lab, on=["employee_id", "date"])
        e["label"] = e["label_type"].notna().astype(int)
        e["label_type"] = e["label_type"].fillna("")
        e["timestamp"] = e["date"]
        e["record_id"] = e["employee_id"].astype(str) + " | " + e["date"].dt.strftime("%Y-%m-%d")
        levels["employee_day"] = Level(
            name="employee_day", title="Employee behaviour (per day)", frame=e,
            features=["max_refunds_1h", "cash_refunds", "refund_rate_vs_peers",
                      "void_rate_7d_vs_self", "void_rate_7d_vs_peers",
                      "discount_rate_7d_vs_self", "discount_rate_7d_vs_peers"],
            display=["employee_id", "date", "location", "shift", "n_txn", "n_refunds", "n_voids"],
        )

    tx_types = settings.get("label_types", {}).get("transaction")
    if tx_types:
        t.loc[~t["label_type"].isin(tx_types), "label"] = 0
    return levels
