"""
Domain module: Procurement & purchasing.

Input: one row per purchase-order line, ideally with the whole
procure-to-pay trail (ordered -> received -> invoiced).

Three analysis levels:
  purchase_line   one line + its invoice      inflated prices, unusual
                                              quantities, duplicate invoices,
                                              paid-but-not-received
  purchase_order  one order (sum of lines)    missing approval, order
                                              splitting under the limit
  supplier_month  store x category x month    spending spikes, a sudden shift
                                              to one (more expensive) supplier
"""
import numpy as np
import pandas as pd

from ..schema import safe_div
from .base import Level


def _labels(d, level, settings):
    """Known labels (evaluation only), restricted to the types of this level."""
    raw = pd.to_numeric(d["label"], errors="coerce").fillna(0).astype(int) if "label" in d else pd.Series(0, index=d.index)
    typ = d["label_type"].astype("string").fillna("") if "label_type" in d else pd.Series("", index=d.index)
    allowed = settings.get("label_types", {}).get(level)
    lab = raw * typ.isin(allowed).astype(int) if allowed else raw
    return lab, typ.where(lab == 1, "")


def _other_level(d, level, settings):
    """Records with a known anomaly that belongs to ANOTHER level: neither a correct
    nor a wrong alert here, so they are left out of this level's evaluation."""
    raw = pd.to_numeric(d["label"], errors="coerce").fillna(0).astype(int) if "label" in d else pd.Series(0, index=d.index)
    lab, _ = _labels(d, level, settings)
    return (raw == 1) & (lab == 0)


def build_levels(canon, settings):
    limit = settings.get("approval_limit", 2500)
    d = canon.copy()
    d["order_date"] = pd.to_datetime(d["order_date"]).dt.normalize()
    for col in ("supplier_id", "requested_by", "approved_by", "category", "location", "sku"):
        if col not in d:
            d[col] = "Unknown" if col != "approved_by" else ""
        d[col] = d[col].astype("string").fillna("")
    if "line_total" not in d or d["line_total"].isna().all():
        d["line_total"] = d["qty_ordered"] * d["unit_price"]
    if "invoice_qty" not in d:
        d["invoice_qty"] = d.get("qty_received", d["qty_ordered"])
    if "qty_received" not in d:
        d["qty_received"] = d["invoice_qty"]
    if "invoice_amount" not in d:
        d["invoice_amount"] = d["invoice_qty"] * d["unit_price"]
    if "invoice_id" not in d:
        d["invoice_id"] = d["po_id"]
    d["invoice_date"] = pd.to_datetime(d["invoice_date"]) if "invoice_date" in d else d["order_date"]
    d["invoice_date"] = d["invoice_date"].fillna(d["order_date"])
    d = d.reset_index(drop=True)
    levels = {}

    # ================= LEVEL 1: PURCHASE LINE =================
    l = d.copy()
    l["typical_price"] = l.groupby("sku")["unit_price"].transform("median")
    l["price_premium"] = (safe_div(l["unit_price"], l["typical_price"]) - 1).clip(min=0)
    l["typical_qty"] = l.groupby(["location", "sku"])["qty_ordered"].transform("median")
    l["qty_vs_usual"] = pd.Series(safe_div(l["qty_ordered"], l["typical_qty"])).clip(lower=1).to_numpy()
    # Three-way match: what was invoiced vs. what actually arrived.
    l["missing_units"] = (l["invoice_qty"] - l["qty_received"]).clip(lower=0)
    l["receipt_gap"] = pd.Series(safe_div(l["missing_units"], l["invoice_qty"].clip(lower=1))).clip(lower=0).to_numpy()
    l["missing_value"] = l["missing_units"] * l["unit_price"]
    # Duplicate invoices: an EARLIER invoice (different number) for the same order line
    # (same PO, supplier, item, quantity and amount) within 45 days. Only the later
    # one is counted, so the original invoice is not flagged.
    l = l.sort_values("invoice_date").reset_index(drop=True)
    key = ["po_id", "supplier_id", "sku", "invoice_qty", "invoice_amount"]
    l["_k"] = l.groupby(key, sort=False).ngroup()
    l["duplicate_count"] = 0
    multi = l[l.duplicated("_k", keep=False) & (l["invoice_amount"] > 0)]
    for _, g in multi.groupby("_k"):
        dates, inv = g["invoice_date"].to_numpy(), g["invoice_id"].to_numpy()
        for pos, idx in enumerate(g.index):
            earlier = (dates[:pos] >= dates[pos] - np.timedelta64(45, "D")) & (inv[:pos] != inv[pos])
            l.at[idx, "duplicate_count"] = int(earlier.sum())
    l["first_invoice"] = ""
    l["log_line_total"] = np.log1p(l["line_total"].clip(lower=0))
    lab, typ = _labels(l, "purchase_line", settings)
    l["exclude_eval"] = _other_level(l, "purchase_line", settings)
    l["label"], l["label_type"] = lab, typ
    l["timestamp"], l["employee_id"] = l["invoice_date"], l["requested_by"]
    l["record_id"] = l["po_id"].astype(str) + " | " + l["sku"].astype(str) + " | " + l["invoice_id"].astype(str)
    levels["purchase_line"] = Level(
        name="purchase_line", title="Purchase lines & invoices", frame=l.drop(columns="_k"),
        features=["price_premium", "qty_vs_usual", "receipt_gap", "duplicate_count", "log_line_total"],
        display=["po_id", "order_date", "location", "supplier_id", "sku", "qty_ordered", "unit_price",
                 "qty_received", "invoice_id", "invoice_qty", "invoice_amount"],
    )

    # ================= LEVEL 2: PURCHASE ORDER =================
    first_lines = d.drop_duplicates(["po_id", "sku"])  # a duplicate invoice is not a second order
    o = first_lines.groupby("po_id").agg(
        order_date=("order_date", "first"), location=("location", "first"),
        supplier_id=("supplier_id", "first"), requested_by=("requested_by", "first"),
        approved=("approved_by", lambda s: (s.str.strip() != "").any()),
        po_total=("line_total", "sum"), n_lines=("sku", "size"),
    ).reset_index()
    o["limit"] = limit
    o["missing_approval"] = ((o["po_total"] >= limit) & ~o["approved"]).astype(int)
    o["limit_ratio"] = o["po_total"] / limit
    o["just_under_limit"] = ((o["limit_ratio"] >= 0.8) & (o["limit_ratio"] < 1)).astype(int)
    # Orders by the same person to the same supplier within +/-2 days (splitting).
    o = o.sort_values("order_date").reset_index(drop=True)
    o["orders_2d"], o["combined_total"] = 1, o["po_total"]
    for _, g in o.groupby(["requested_by", "supplier_id"]):
        t = g["order_date"].to_numpy()
        tot = g["po_total"].to_numpy()
        for pos, idx in enumerate(g.index):
            near = np.abs(t - t[pos]) <= np.timedelta64(2, "D")
            o.at[idx, "orders_2d"] = int(near.sum())
            o.at[idx, "combined_total"] = float(tot[near].sum())
    o["combined_vs_limit"] = o["combined_total"] / limit
    o["split_signal"] = (o["just_under_limit"] * (o["orders_2d"] - 1)).clip(lower=0)
    o["log_po_total"] = np.log1p(o["po_total"])
    po_lab = d.assign(_lab=_labels(d, "purchase_order", settings)[0], _typ=_labels(d, "purchase_order", settings)[1])
    po_lab = po_lab[po_lab["_lab"] == 1].groupby("po_id")["_typ"].max()
    o["label_type"] = o["po_id"].map(po_lab).fillna("")
    o["label"] = (o["label_type"] != "").astype(int)
    other = d[_other_level(d, "purchase_order", settings)]["po_id"].unique()
    o["exclude_eval"] = o["po_id"].isin(other) & (o["label"] == 0)
    o["timestamp"], o["employee_id"], o["record_id"] = o["order_date"], o["requested_by"], o["po_id"]
    levels["purchase_order"] = Level(
        name="purchase_order", title="Purchase orders & approvals", frame=o,
        features=["log_po_total", "missing_approval", "split_signal", "combined_vs_limit", "orders_2d"],
        display=["po_id", "order_date", "location", "supplier_id", "requested_by", "po_total", "approved",
                 "orders_2d", "combined_total"],
    )

    # ================= LEVEL 3: STORE x CATEGORY x MONTH =================
    f = first_lines.copy()
    f["month"] = f["order_date"].dt.to_period("M").dt.to_timestamp()
    f["typical_price"] = f.groupby("sku")["unit_price"].transform("median")
    f["price_x_qty_typical"] = f["typical_price"] * f["qty_ordered"]
    main = f.groupby(["location", "category"])["supplier_id"].agg(lambda s: s.value_counts().idxmax()).rename("main_supplier")
    f = f.join(main, on=["location", "category"])
    f["main_spend"] = np.where(f["supplier_id"] == f["main_supplier"], f["line_total"], 0.0)
    m = f.groupby(["location", "category", "month"]).agg(
        spend=("line_total", "sum"), typical_cost=("price_x_qty_typical", "sum"), main_spend=("main_spend", "sum"),
        n_suppliers=("supplier_id", "nunique"), main_supplier=("main_supplier", "first"),
        top_supplier=("supplier_id", lambda s: s.value_counts().idxmax()),
        requested_by=("requested_by", lambda s: s.value_counts().idxmax()),
    ).reset_index()
    m["usual_spend"] = m.groupby(["location", "category"])["spend"].transform("median")
    m["spend_vs_usual"] = pd.Series(safe_div(m["spend"], m["usual_spend"])).clip(lower=1).to_numpy()
    m["main_supplier_share"] = safe_div(m["main_spend"], m["spend"])
    m["usual_main_share"] = m.groupby(["location", "category"])["main_supplier_share"].transform("median")
    m["main_share_drop"] = (m["usual_main_share"] - m["main_supplier_share"]).clip(lower=0)
    m["price_index"] = safe_div(m["spend"], m["typical_cost"])
    m["price_index_vs_usual"] = (m["price_index"] - m.groupby(["location", "category"])["price_index"]
                                 .transform("median")).clip(lower=0)
    lab_l = d.assign(_lab=_labels(d, "supplier_month", settings)[0], _typ=_labels(d, "supplier_month", settings)[1])
    lab_l["month"] = lab_l["order_date"].dt.to_period("M").dt.to_timestamp()
    lab_m = lab_l[lab_l["_lab"] == 1].groupby(["location", "category", "month"])["_typ"].max().rename("label_type")
    m = m.join(lab_m, on=["location", "category", "month"])
    m["label_type"] = m["label_type"].fillna("")
    m["label"] = (m["label_type"] != "").astype(int)
    oth = lab_l[_other_level(lab_l, "supplier_month", settings)]
    oth = set(zip(oth["location"], oth["category"], oth["month"]))
    m["exclude_eval"] = [(a, b, c) in oth for a, b, c in zip(m["location"], m["category"], m["month"])]
    m["exclude_eval"] &= m["label"] == 0
    m["timestamp"], m["employee_id"] = m["month"], m["requested_by"]
    m["record_id"] = m["location"] + " | " + m["category"] + " | " + m["month"].dt.strftime("%Y-%m")
    levels["supplier_month"] = Level(
        name="supplier_month", title="Spending per category & supplier (monthly)", frame=m,
        features=["spend_vs_usual", "main_share_drop", "price_index_vs_usual"],
        display=["location", "category", "month", "spend", "usual_spend", "top_supplier", "main_supplier",
                 "main_supplier_share"],
    )
    return levels
