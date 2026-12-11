"""
Domain module: Inventory & stock.

Input: one row per stock count (location x product x count date) with the
expected (book) quantity and the physically counted quantity; optionally the
opening stock, received and sold quantities and who counted.

Two analysis levels:
  stock_count  one count       unexplained shortages, counts higher than
                               possible (phantom stock)
  clerk_week   one counter x   small but repeated losses under the same
               one count date  person (a pattern no single count shows)
"""
import numpy as np
import pandas as pd

from ..schema import safe_div
from .base import Level


def build_levels(canon, settings):
    d = canon.copy()
    d["count_date"] = pd.to_datetime(d["count_date"]).dt.normalize()
    for col in ("location", "sku", "counted_by", "category"):
        if col not in d:
            d[col] = "Unknown"
        d[col] = d[col].astype("string").fillna("Unknown")
    if "expected_qty" not in d:
        d["expected_qty"] = d["opening_qty"] + d.get("received_qty", 0) - d.get("sold_qty", 0)
    if "unit_cost" not in d:
        d["unit_cost"] = 1.0
    lab = pd.to_numeric(d["label"], errors="coerce").fillna(0).astype(int) if "label" in d else 0
    typ = d["label_type"].astype("string").fillna("") if "label_type" in d else pd.Series("", index=d.index)
    d["_lab"], d["_typ"] = lab, typ
    levels = {}

    # ================= LEVEL 1: STOCK COUNT =================
    s = d.copy()
    base = s["expected_qty"].clip(lower=1)
    s["shortage_units"] = (s["expected_qty"] - s["counted_qty"]).clip(lower=0)
    s["surplus_units"] = (s["counted_qty"] - s["expected_qty"]).clip(lower=0)
    s["shortage_rate"] = safe_div(s["shortage_units"], base)
    s["surplus_rate"] = safe_div(s["surplus_units"], base)
    s["shortage_value"] = s["shortage_units"] * s["unit_cost"]
    s["usual_shortage_rate"] = s.groupby(["location", "sku"])["shortage_rate"].transform("mean")
    s["log_shortage_value"] = np.log1p(s["shortage_value"])
    allowed = settings.get("label_types", {}).get("stock_count")
    s["label"] = s["_lab"] * (s["_typ"].isin(allowed).astype(int) if allowed else 1)
    s["label_type"] = s["_typ"].where(s["label"] == 1, "")
    s["exclude_eval"] = (s["_lab"] == 1) & (s["label"] == 0)   # anomaly of another level
    s["timestamp"], s["employee_id"] = s["count_date"], s["counted_by"]
    s["record_id"] = s["location"] + " | " + s["sku"] + " | " + s["count_date"].dt.strftime("%Y-%m-%d")
    levels["stock_count"] = Level(
        name="stock_count", title="Stock counts", frame=s.drop(columns=["_lab", "_typ"]),
        features=["shortage_rate", "surplus_rate", "log_shortage_value"],
        display=["count_date", "location", "sku", "expected_qty", "counted_qty", "counted_by", "unit_cost"],
    )

    # ================= LEVEL 2: COUNTER x COUNT DATE =================
    if (d["counted_by"] != "Unknown").any():
        s["expected_value"] = s["expected_qty"].clip(lower=0) * s["unit_cost"]
        c = s.groupby(["counted_by", "location", "count_date"]).agg(
            n_counts=("sku", "size"), short_counts=("shortage_units", lambda x: int((x > 0).sum())),
            shortage_units=("shortage_units", "sum"), shortage_value=("shortage_value", "sum"),
            expected_value=("expected_value", "sum"),
        ).reset_index().sort_values(["counted_by", "count_date"]).reset_index(drop=True)
        c["shortage_value_rate"] = safe_div(c["shortage_value"], c["expected_value"])
        c["share_counts_short"] = safe_div(c["short_counts"], c["n_counts"])
        # Last 4 counts by the same person: a repeated pattern, not one bad week.
        roll = (c.groupby("counted_by")[["shortage_value", "expected_value", "short_counts", "n_counts"]]
                .rolling(4, min_periods=1).sum().reset_index(level=0, drop=True))
        c["loss_rate_4"] = safe_div(roll["shortage_value"], roll["expected_value"])
        c["short_share_4"] = safe_div(roll["short_counts"], roll["n_counts"])
        c["usual_loss_rate"] = c.groupby("location")["loss_rate_4"].transform("median")
        c["usual_short_share"] = c.groupby("location")["short_share_4"].transform("median")
        c["loss_rate_vs_store"] = (c["loss_rate_4"] - c["usual_loss_rate"]).clip(lower=0)
        c["short_share_vs_store"] = (c["short_share_4"] - c["usual_short_share"]).clip(lower=0)
        allowed = settings.get("label_types", {}).get("clerk_week")
        lab_rows = d[(d["_lab"] == 1) & (d["_typ"].isin(allowed) if allowed else True)]
        lab_c = lab_rows.groupby(["counted_by", "location", "count_date"])["_typ"].max().rename("label_type")
        c = c.join(lab_c, on=["counted_by", "location", "count_date"])
        c["label_type"] = c["label_type"].fillna("")
        c["label"] = (c["label_type"] != "").astype(int)
        other = d[(d["_lab"] == 1)].groupby(["counted_by", "location", "count_date"]).size()
        c["exclude_eval"] = [k in other.index for k in zip(c["counted_by"], c["location"], c["count_date"])]
        c["exclude_eval"] &= c["label"] == 0
        c["timestamp"], c["employee_id"] = c["count_date"], c["counted_by"]
        c["record_id"] = c["counted_by"] + " | " + c["count_date"].dt.strftime("%Y-%m-%d")
        levels["clerk_week"] = Level(
            name="clerk_week", title="Stock counters (per count date)", frame=c,
            features=["loss_rate_vs_store", "short_share_vs_store", "shortage_value_rate"],
            display=["counted_by", "location", "count_date", "n_counts", "short_counts", "shortage_units",
                     "shortage_value"],
        )
    return levels
