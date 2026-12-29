"""
SQLite storage: analysis runs, alerts with explanations, reviewer decisions,
evaluation results and the learning-from-reviews simulation.
One file (data/fraud_system.db), no server needed.
"""
import gzip
import json
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "fraud_system.db"
REVIEW_STATUSES = ["Not reviewed", "Under investigation", "Confirmed fraud", "False alarm"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT, domain TEXT, dataset TEXT, n_records INTEGER, n_alerts INTEGER, settings TEXT
);
CREATE TABLE IF NOT EXISTS alerts (
    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER, level TEXT, record_id TEXT, timestamp TEXT, location TEXT, employee_id TEXT,
    risk_score REAL, category TEXT, confidence TEXT, n_signals INTEGER, rules_fired TEXT,
    top_indicators TEXT, explanation TEXT, details TEXT, label INTEGER, label_type TEXT,
    review_status TEXT DEFAULT 'Not reviewed', review_note TEXT DEFAULT '', reviewed_at TEXT,
    FOREIGN KEY(run_id) REFERENCES runs(run_id)
);
CREATE TABLE IF NOT EXISTS level_summary (
    run_id INTEGER, level TEXT, date TEXT, location TEXT, records INTEGER, alerts INTEGER
);
CREATE TABLE IF NOT EXISTS evaluation (
    run_id INTEGER, level TEXT, method TEXT, role TEXT, test_records INTEGER, true_anomalies INTEGER,
    alerts INTEGER, precision REAL, recall REAL, precision_at_k REAL, PR_AUC REAL, ROC_AUC REAL
);
CREATE TABLE IF NOT EXISTS evaluation_by_type (
    run_id INTEGER, level TEXT, label_type TEXT, cases INTEGER, detected INTEGER, recall REAL
);
CREATE TABLE IF NOT EXISTS learning_curve (
    run_id INTEGER, level TEXT, reviews INTEGER, batch_real_with_learning INTEGER,
    batch_real_without_learning INTEGER, batch_size INTEGER, found_with_learning INTEGER,
    found_without_learning INTEGER, total_real INTEGER
);
"""
# Columns added after the first version: older databases are upgraded automatically.
NEW_ALERT_COLUMNS = {"features": "TEXT", "learned_score": "REAL", "rank_score": "REAL", "rank_pct": "REAL"}


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)
    existing = {row[1] for row in con.execute("PRAGMA table_info(alerts)")}
    for col, kind in NEW_ALERT_COLUMNS.items():
        if col not in existing:
            con.execute(f"ALTER TABLE alerts ADD COLUMN {col} {kind}")
    return con


def save_run(domain, dataset, results, settings_text=""):
    con = connect()
    n_records = sum(len(r["frame"]) for r in results.values())
    n_alerts = sum(int(r["frame"]["is_alert"].sum()) for r in results.values())
    cur = con.execute(
        "INSERT INTO runs(created_at, domain, dataset, n_records, n_alerts, settings) VALUES (?,?,?,?,?,?)",
        (datetime.now().isoformat(timespec="seconds"), domain, dataset, n_records, n_alerts, settings_text))
    run_id = cur.lastrowid

    for name, r in results.items():
        f = r["frame"]
        display = [c for c in r["level"].display if c in f.columns]
        a = f[f["is_alert"]].copy()
        alerts = pd.DataFrame({
            "run_id": run_id, "level": name, "record_id": a["record_id"].astype(str),
            "timestamp": pd.to_datetime(a["timestamp"]).dt.strftime("%Y-%m-%d %H:%M"),
            "location": a["location"].astype(str),
            "employee_id": a["employee_id"].astype(str) if "employee_id" in a else "",
            "risk_score": a["risk_score"].round(4), "category": a["risk_category"],
            "rank_score": a["rank_score"], "rank_pct": a["rank_pct"],
            "confidence": a["confidence"], "n_signals": a["n_signals"], "rules_fired": a["rules_fired"],
            "top_indicators": a["top_indicators"].fillna(""), "explanation": a["explanation"].fillna(""),
            "details": a[display].astype(str).to_json(orient="records", lines=True).splitlines() if len(a) else [],
            "label": a["label"], "label_type": a["label_type"].astype(str),
            # indicator values, so the system can later learn from real reviewer decisions
            "features": [json.dumps({k: float(v) for k, v in row.items()})
                         for row in a[r["level"].features].astype(float).fillna(0).to_dict("records")],
        })
        alerts.to_sql("alerts", con, if_exists="append", index=False)

        summary = (f.assign(date=pd.to_datetime(f["timestamp"]).dt.strftime("%Y-%m-%d"),
                            location=f["location"].astype(str))
                   .groupby(["date", "location"], dropna=False)   # keep records without a date in the totals
                   .agg(records=("record_id", "size"), alerts=("is_alert", "sum"))
                   .reset_index())
        summary.insert(0, "level", name)
        summary.insert(0, "run_id", run_id)
        summary.to_sql("level_summary", con, if_exists="append", index=False)

        if len(r["evaluation"]):
            r["evaluation"].assign(run_id=run_id).to_sql("evaluation", con, if_exists="append", index=False)
        if len(r.get("learning", [])):
            r["learning"].assign(run_id=run_id).to_sql("learning_curve", con, if_exists="append", index=False)
        if len(r["per_type"]):
            r["per_type"].rename(columns={"label_type": "label_type"}).assign(run_id=run_id).to_sql(
                "evaluation_by_type", con, if_exists="append", index=False)
    con.commit()
    con.close()
    return run_id


def query(sql, params=()):
    con = connect()
    try:
        return pd.read_sql_query(sql, con, params=params)
    finally:
        con.close()


def update_review(alert_id, status, note):
    con = connect()
    con.execute("UPDATE alerts SET review_status=?, review_note=?, reviewed_at=? WHERE alert_id=?",
                (status, note, datetime.now().isoformat(timespec="seconds"), int(alert_id)))
    con.commit()
    con.close()


def past_decisions(domain, run_id, from_demo_data=False):
    """Alerts of EARLIER analyses of the same business area that a person confirmed or rejected.

    Decisions on the built-in demo data and decisions on the company's own files
    are kept apart. A record reviewed in several analyses counts once (latest decision)."""
    past = query("""SELECT a.*, r.dataset FROM alerts a JOIN runs r ON r.run_id = a.run_id
                    WHERE r.domain = ? AND a.run_id < ? AND a.rank_pct IS NOT NULL
                      AND a.review_status IN ('Confirmed fraud', 'False alarm')""", (domain, int(run_id)))
    past = past[past["dataset"].map(is_demo_dataset) == from_demo_data]
    return (past.sort_values("reviewed_at").drop_duplicates(["level", "record_id", "timestamp"], keep="last")
            .drop(columns="dataset").reset_index(drop=True))


def is_demo_dataset(dataset):
    return str(dataset).lower().endswith(("demo dataset", "(demo data)", "(demo)"))


def save_learned_scores(scores):
    """scores = {alert_id: learned score}; other alerts of those levels keep NULL."""
    con = connect()
    con.executemany("UPDATE alerts SET learned_score=? WHERE alert_id=?",
                    [(float(v), int(k)) for k, v in scores.items()])
    con.commit()
    con.close()


def load_saved_analyses(packed):
    """Online demo: fill an EMPTY database with the ready analyses in `packed` (a gzipped database file).
    Returns False, and changes nothing, when the database already has analyses."""
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "saved.db"
        source.write_bytes(gzip.decompress(Path(packed).read_bytes()))
        con = connect()
        try:
            con.execute("ATTACH DATABASE ? AS saved", (str(source),))
            con.execute("BEGIN IMMEDIATE")      # two visitors at the same moment must not load it twice
            empty = con.execute("SELECT COUNT(*) FROM main.runs").fetchone()[0] == 0
            if empty:
                for table in ("runs", "alerts", "level_summary", "evaluation", "evaluation_by_type",
                              "learning_curve"):
                    cols = ", ".join(row[1] for row in con.execute(f"PRAGMA saved.table_info({table})"))
                    con.execute(f"INSERT INTO main.{table}({cols}) SELECT {cols} FROM saved.{table}")
            con.commit()
            return empty
        finally:
            con.close()


def delete_run(run_id):
    con = connect()
    for table in ("alerts", "level_summary", "evaluation", "evaluation_by_type", "learning_curve", "runs"):
        con.execute(f"DELETE FROM {table} WHERE run_id=?", (int(run_id),))
    con.commit()
    con.close()
