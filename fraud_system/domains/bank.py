"""
Domain module: Bank payments & transfers (mobile money / online banking).

Input: one row per money movement: type (transfer, cash-out, payment, ...),
amount, the sender's account and balance before/after, and the receiver.
Tested on PaySim (Lopez-Rojas et al., 2016), whose fraud labels were NOT
created by us.

One analysis level:
  payment   one money movement   accounts that are emptied, amounts far
                                 above normal for the type, activity at night

What we deliberately do NOT use as model input
----------------------------------------------
The receiver's balances (oldbalanceDest / newbalanceDest in PaySim) and the
"balance does not add up" error are side effects of how the simulator books
fraudulent transfers. Models that use them look almost perfect on PaySim but
learn a simulator artefact, not fraud. They are mapped and shown to the
analyst, but never given to the detectors.
"""
import numpy as np
import pandas as pd

from .base import Level

MONEY_LEAVES = ("transfer", "cash_out")


def build_levels(canon, settings):
    d = canon.copy()

    # ---- time: a real timestamp, or PaySim-style hour numbers ("step") ----
    if "timestamp" not in d or d["timestamp"].isna().all():
        if "step" not in d:
            raise ValueError("map a date/time column or an hour-number column (step)")
        start = pd.Timestamp(settings.get("step_start", "2025-01-01"))
        d["timestamp"] = start + pd.to_timedelta(pd.to_numeric(d["step"], errors="coerce").fillna(0), unit="h")
    d["timestamp"] = pd.to_datetime(d["timestamp"])
    d["hour"] = d["timestamp"].dt.hour

    for col in ("account_id", "receiver_id", "location"):
        if col not in d:
            d[col] = "Unknown" if col != "location" else "All accounts"
        d[col] = d[col].astype("string").fillna("Unknown")
    if "tx_type" not in d:
        d["tx_type"] = "transfer"
    d["amount"] = pd.to_numeric(d["amount"], errors="coerce").abs().fillna(0)
    for col in ("balance_before", "balance_after"):
        d[col] = pd.to_numeric(d[col], errors="coerce") if col in d else np.nan

    # ---- features (sender side only, see module docstring) ----------------
    # 1. How large the amount is compared with the usual amount of the SAME type.
    usual = d.groupby("tx_type")["amount"].transform("median").clip(lower=1)
    d["usual_amount"] = usual
    d["amount_vs_type"] = np.log(d["amount"].clip(lower=1) / usual).clip(lower=0)

    # 2. Share of the available balance that was sent (0..1).
    bal = d["balance_before"].fillna(0)
    d["share_of_balance"] = np.where(bal > 0, (d["amount"] / bal.where(bal > 0, 1)).clip(upper=1), 0.0)

    # 3. Account emptied: the money WAS there and (almost) all of it left.
    #    Sending more than the balance is a different case (overdraft or bad data).
    d["emptied_account"] = ((bal > 0) & (d["amount"] >= 0.99 * bal) & (d["amount"] <= bal + 0.01)).astype(int)

    # 4. Hours outside the usual active time of day.
    start_h, end_h = settings.get("active_from_hour", 7), settings.get("active_to_hour", 22)
    d["night_activity"] = np.where(d["hour"] < start_h, start_h - d["hour"],
                                   np.where(d["hour"] >= end_h, d["hour"] - end_h + 1, 0))

    d["money_leaves"] = d["tx_type"].isin(MONEY_LEAVES)
    d["large_amount"] = float(settings.get("large_amount", 200000))   # so rules can use it

    # ---- labels (evaluation only, never model input) ----------------------
    lab = pd.to_numeric(d["label"], errors="coerce").fillna(0).astype(int) if "label" in d else 0
    d["label"] = lab
    typ = d["label_type"].astype("string").fillna("") if "label_type" in d else pd.Series("", index=d.index)
    d["label_type"] = np.where(d["label"] == 1, np.where(typ != "", typ, d["tx_type"] + " fraud"), "")

    d["employee_id"] = d["account_id"]      # the "person" behind a payment is the account holder
    ids = d["transaction_id"].astype("string") if "transaction_id" in d else pd.Series(d.index.astype(str), index=d.index)
    d["record_id"] = ids + " | " + d["account_id"] + " -> " + d["receiver_id"]
    d = d.sort_values("timestamp", kind="stable").reset_index(drop=True)

    return {
        "payment": Level(
            name="payment", title="Bank payments & transfers", frame=d,
            features=["amount_vs_type", "share_of_balance", "emptied_account", "night_activity"],
            display=["timestamp", "tx_type", "amount", "account_id", "balance_before", "balance_after",
                     "receiver_id", "receiver_balance_before", "receiver_balance_after", "system_flag"],
        )
    }
