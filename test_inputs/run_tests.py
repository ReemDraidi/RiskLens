"""Try RiskLens on several CSV files WITHOUT the app and WITHOUT saving runs
to data/fraud_system.db. Uses the same functions the app uses:
sample file (head 300, labels removed) -> read CSV -> auto_map -> run_analysis.

Run from the project folder:  .venv\\Scripts\\python.exe test_inputs\\run_tests.py
"""
import io
import sys
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(PROJECT))

from fraud_system.pipeline import load_config, run_analysis  # noqa: E402
from fraud_system.schema import _norm, auto_map  # noqa: E402

DEMO = {
    "sales": PROJECT / "data/processed/transactions_final.parquet",
    "procurement": PROJECT / "data/processed/procurement_lines.parquet",
    "inventory": PROJECT / "data/processed/stock_counts.parquet",
    "bank": PROJECT / "data/processed/paysim_sample.csv.gz",
}
LABEL_FIELDS = ("label", "label_type")
CATS = ["High risk", "Policy violation", "Statistical anomaly"]
out_lines = []


def say(s=""):
    print(s)
    out_lines.append(s)


def load_demo(domain):
    p = DEMO[domain]
    return pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p)


def strip_labels(domain, df):
    fields = load_config(domain)["fields"]
    names = {_norm(a) for f in LABEL_FIELDS for a in [f] + fields.get(f, {}).get("aliases", [])}
    return df[[c for c in df.columns if _norm(c) not in names]]


def read_like_app(path):
    content = path.read_bytes()
    for enc in ("utf-8-sig", "cp1256", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(content), sep=None, engine="python", encoding=enc)
        except UnicodeDecodeError:
            continue


def analyse(domain, path, title):
    say(f"\n## {title}\nfile: {path.name}  | domain: {domain}")
    df = read_like_app(path)
    say(f"rows: {len(df):,} | columns: {df.shape[1]}")
    cfg = load_config(domain)
    mapping, details = auto_map(df.head(20000), cfg)
    say("auto-mapping:")
    for f, (col, score, conf) in details.items():
        say(f"  {col!s:28} -> {f:18} {conf} ({score})")
    unused = [c for c in df.columns if c not in mapping.values()]
    say(f"  not used: {', '.join(map(str, unused)) or 'none'}")
    t = time.time()
    try:
        results, report = run_analysis(domain, df, mapping)
    except Exception as exc:
        say(f"CRASH: {type(exc).__name__}: {exc}")
        return
    for sev, msg in report:
        if sev != "info":
            say(f"  [{sev}] {msg}")
    if results is None:
        say("analysis stopped (see errors above)")
        return
    say(f"analysis time: {time.time() - t:.1f}s")
    for lvl, r in results.items():
        fr = r["frame"]
        a = fr[fr["is_alert"]]
        cats = a["risk_category"].value_counts().to_dict()
        conf = a["confidence"].value_counts().to_dict()
        say(f"\n### level: {lvl} — {len(fr):,} records, {len(a):,} alerts")
        say("  categories: " + ", ".join(f"{c}={cats.get(c, 0)}" for c in CATS))
        say("  confidence: " + ", ".join(f"{c}={conf.get(c, 0)}" for c in ["High", "Medium", "Low"]))
        ev = r["evaluation"]
        if len(ev):
            fin = ev[ev["method"] == "FINAL (combined)"].iloc[0]
            say(f"  evaluation (test period): true anomalies={fin.true_anomalies}, alerts={fin.alerts}, "
                f"recall={fin.recall:.1%}, precision={fin.precision:.1%}, P@k={fin.precision_at_k:.1%}, "
                f"PR-AUC={fin.PR_AUC:.3f}")
        top = a.sort_values(["n_signals", "rank_score"], ascending=False).head(3)
        id_col = next((c for c in ("transaction_id", "po_id", "invoice_id", "sku", "employee_id", "payment_id")
                       if c in fr.columns), None)
        for i, (_, row) in enumerate(top.iterrows(), 1):
            ident = f"{id_col}={row[id_col]}" if id_col else f"row {row.name}"
            say(f"  top {i}: {ident} | {row['risk_category']} | {row['confidence']} | score={row['rank_score']:.3f}")
            for line in str(row["explanation"]).splitlines():
                say(f"      {line}")


def make_messy_sales(df):
    """Same sales data, exported like a local Arabic POS system."""
    d = df[(df["Date"] >= "2024-01-01") & (df["Date"] < "2024-05-01")].copy()
    ev = {"Payment": "بيع", "Refund": "مرتجع", "Void": "إلغاء"}
    pay = {"Card": "بطاقة", "Cash": "نقدي", "Other": "other"}
    ar = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")

    def money(v, i):
        s = f"{abs(v):,.2f}"
        s = f"({s})" if v < 0 else s
        s = f"JOD {s}" if i % 2 == 0 else f"{s} JD"
        return s.translate(ar) if i % 5 == 0 else s

    out = pd.DataFrame({
        "رقم الفاتورة": d["Transaction ID"],
        "التاريخ": pd.to_datetime(d["Date"]).dt.strftime("%d/%m/%Y"),
        "الوقت": d["Time"],
        "الفرع": d["Location"],
        "الكاشير": d["Employee ID"],
        "الكمية": d["Qty"],
        "خصم": d["Discounts"].round(2),
        "المبلغ": [money(v, i) for i, v in enumerate(d["Net Sales"])],
        "نوع العملية": d["Event Type"].map(ev),
        "طريقة الدفع": d["Payment Method"].map(pay),
        "ملاحظات": "",
        "is_fraud": d["is_injected_anomaly"],
    })
    return out


def main():
    HERE.mkdir(exist_ok=True)
    say("# RiskLens CSV tests")
    files = []
    for domain in DEMO:
        df = load_demo(domain)
        sample = strip_labels(domain, df).head(300)          # exactly like 'Download a sample file'
        p = HERE / f"sample_{domain}.csv"
        sample.to_csv(p, index=False, encoding="utf-8-sig")
        files.append((domain, p, f"Sample file — {domain} (300 rows, no labels)"))
        if domain == "sales":
            messy = make_messy_sales(df)
            p2 = HERE / "messy_sales_arabic.csv"
            messy.to_csv(p2, index=False, encoding="utf-8-sig")
            messy_file = ("sales", p2, "Messy Arabic sales export (Jan–Apr 2024, with is_fraud labels)")
        # a larger labelled file so accuracy can be measured
        big = df if domain != "bank" else df.head(100_000)
        if domain == "sales":
            big = df[(df["Date"] >= "2024-01-01") & (df["Date"] < "2024-07-01")]
        p3 = HERE / f"labelled_{domain}.csv"
        big.to_csv(p3, index=False, encoding="utf-8-sig")
        files.append((domain, p3, f"Labelled file — {domain} ({len(big):,} rows, with known anomalies)"))
    files.append(messy_file)
    for domain, path, title in files:
        analyse(domain, path, title)
    (HERE / "results.md").write_text("\n".join(out_lines), encoding="utf-8")


if __name__ == "__main__":
    main()
