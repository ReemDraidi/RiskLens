"""Format/encoding stress test for RiskLens uploads.

Builds many versions of the SAME data (sales Jan-Apr 2024 and bank first
30,000 payments), each written in a different format, then loads each one
exactly like the app's upload reader does (app.read_uploaded), runs auto_map
and run_analysis, and compares the alerts with the clean English version.
Nothing is saved to the app database. Project code is not changed.

Run:  .venv\\Scripts\\python.exe test_inputs\\run_variants.py
"""
import io
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(PROJECT))
from fraud_system.pipeline import load_config, run_analysis  # noqa: E402
from fraud_system.schema import auto_map, to_datetime, to_number  # noqa: E402

OUT = HERE / "variants"
OUT.mkdir(exist_ok=True)
log = []


def say(s=""):
    print(s)
    log.append(s)


# ---------------------------------------------------------------- reader
def read_uploaded(content: bytes, name: str):
    """Copy of app.read_uploaded (app.py cannot be imported outside Streamlit)."""
    if name.lower().endswith((".xlsx", ".xls")):   # same as the upload page: combine same-column sheets
        from fraud_system.schema import combine_excel_sheets
        df, _ = combine_excel_sheets(pd.read_excel(io.BytesIO(content), sheet_name=None))
        return df
    for encoding in ("utf-8-sig", "cp1256", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(content), sep=None, engine="python", encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("Could not read the file. Save it as CSV (UTF-8) or Excel and try again.")


# ---------------------------------------------------------------- formats
AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
STORES = {"Store 16 - Charlotte": "فرع عمّان - الصويفية", "Store 29 - Minneapolis": "فرع إربد",
          "Store 03 - Houston": "فرع الزرقاء", "Store 20 - New York": "فرع العقبة",
          "Store 06 - Denver": "فرع السلط"}
NAMES = ["أحمد", "محمد", "ريم", "سارة", "خالد", "ليلى", "عمر", "نور", "يوسف", "هبة", "علي", "دانا",
         "زيد", "رنا", "سامي", "لينا", "طارق", "مها", "فادي", "جنى", "باسل", "سلمى", "حسن", "روان",
         "ماجد", "آية", "كريم", "شهد", "وليد", "تالا"]
EVENT_AR = {"Payment": "بيع", "Refund": "مرتجع", "Void": "إلغاء"}
PAY_AR = {"Card": "بطاقة", "Cash": "نقدي", "Other": "محفظة"}


def us(v):            # 1,250.50 and -35.00
    return f"{v:,.2f}"


def jod_prefix(v):    # JOD 1,250.50 / JOD (35.00)
    return f"JOD ({abs(v):,.2f})" if v < 0 else f"JOD {v:,.2f}"


def jd_suffix(v):     # 35.00 د.أ / -35.00 د.أ
    return f"{v:,.2f} د.أ"


def euro(v):          # 1.250,50
    s = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return "-" + s if v < 0 else s


def euro_no_dec(v):   # 1.250 for whole numbers (as Excel often exports), else 1.250,50
    s = euro(v)
    return s[:-3] if s.endswith(",00") else s


def spaced(v):        # 1 250.50
    return f"{v:,.2f}".replace(",", " ")


def mix_neg(v, i):    # alternate (35.00) and -35
    if v >= 0:
        return f"{v:,.2f}"
    return f"({abs(v):,.2f})" if i % 2 else f"-{abs(v):,.2f}"


def ar_digits(s):
    return str(s).translate(AR)


# ---------------------------------------------------------------- base data
def sales_base():
    d = pd.read_parquet(PROJECT / "data/processed/transactions_final.parquet")
    d = d[(d["Date"] >= "2024-01-01") & (d["Date"] < "2024-05-01")].reset_index(drop=True)
    return pd.DataFrame({
        "Transaction ID": d["Transaction ID"], "Date": pd.to_datetime(d["Date"]), "Time": d["Time"],
        "Location": d["Location"], "Employee ID": d["Employee ID"], "SKU": d["SKU"], "Qty": d["Qty"],
        "Discounts": d["Discounts"].round(2), "Net Sales": d["Net Sales"].round(2),
        "Event Type": d["Event Type"], "Payment Method": d["Payment Method"],
        "is_fraud": d["is_injected_anomaly"]})


def bank_base():
    d = pd.read_csv(PROJECT / "data/processed/paysim_sample.csv.gz", nrows=30000)
    return d


def arabic_headers_sales(b):
    emp = {e: NAMES[i % len(NAMES)] + f" {i + 1}" for i, e in enumerate(sorted(b["Employee ID"].unique()))}
    return pd.DataFrame({
        "رقم الفاتورة": b["Transaction ID"], "التاريخ": b["Date"].dt.strftime("%d/%m/%Y"), "الوقت": b["Time"],
        "الفرع": b["Location"].map(STORES), "الموظف": b["Employee ID"].map(emp), "رمز الصنف": b["SKU"],
        "الكمية": b["Qty"], "الخصم": b["Discounts"], "المبلغ": b["Net Sales"],
        "نوع العملية": b["Event Type"].map(EVENT_AR), "طريقة الدفع": b["Payment Method"].map(PAY_AR),
        "is_fraud": b["is_fraud"]})


def english(b, date_fmt="%Y-%m-%d", amount=None, combine_time=False):
    o = b.copy()
    if combine_time:
        o.insert(1, "Timestamp", o["Date"].dt.strftime(date_fmt) + " " + o["Time"])
        o = o.drop(columns=["Date", "Time"])
    else:
        o["Date"] = o["Date"].dt.strftime(date_fmt)
    if amount:
        o["Net Sales"] = [amount(v, i) if amount.__code__.co_argcount == 2 else amount(v)
                          for i, v in enumerate(o["Net Sales"])]
        o["Discounts"] = [amount(v, i) if amount.__code__.co_argcount == 2 else amount(v)
                          for i, v in enumerate(o["Discounts"])]
    return o


def build_sales_variants(b):
    ar = arabic_headers_sales(b)
    V = []
    V.append(("S00 clean English, ISO dates, UTF-8", english(b), "csv", {"encoding": "utf-8"}))
    V.append(("S01 UTF-8 with BOM", english(b), "csv", {"encoding": "utf-8-sig"}))
    V.append(("S02 Arabic headers + Arabic text values", ar, "csv", {"encoding": "utf-8-sig"}))
    v = ar.copy()
    v["المبلغ"] = [jod_prefix(x) for x in b["Net Sales"]]
    V.append(("S03 Arabic + 'JOD 1,250.50' / 'JOD (35.00)'", v, "csv", {"encoding": "utf-8-sig"}))
    v = ar.copy()
    v["المبلغ"] = [jd_suffix(x) for x in b["Net Sales"]]
    V.append(("S04 Arabic + suffix '35.00 د.أ', negatives '-35'", v, "csv", {"encoding": "utf-8-sig"}))
    v = ar.copy()
    for c in ("المبلغ", "الخصم", "الكمية", "التاريخ", "الوقت"):
        v[c] = v[c].map(ar_digits)
    v["المبلغ"] = [ar_digits(jd_suffix(x)) for x in b["Net Sales"]]
    V.append(("S05 Arabic-Indic digits in amounts, qty, dates, times", v, "csv", {"encoding": "utf-8-sig"}))
    v = ar.copy()
    for c in ("المبلغ", "الخصم", "الكمية", "التاريخ"):
        v[c] = v[c].map(ar_digits)
    v["المبلغ"] = [ar_digits(jd_suffix(x)) for x in b["Net Sales"]]
    V.append(("S06 Arabic-Indic digits, but times in Latin digits", v, "csv", {"encoding": "utf-8-sig"}))
    V.append(("S07 European '1.250,50', semicolon ';'", english(b, "%d.%m.%Y", euro), "csv",
              {"encoding": "utf-8", "sep": ";"}))
    V.append(("S08 European, whole numbers as '1.250' (no ,00)", english(b, "%d.%m.%Y", euro_no_dec), "csv",
              {"encoding": "utf-8", "sep": ";"}))
    V.append(("S09 amounts with spaces '1 250.50', tab-delimited", english(b, "%d/%m/%Y", spaced), "csv",
              {"encoding": "utf-8", "sep": "\t"}))
    V.append(("S10 negatives mixed '(35.00)' and '-35', commas", english(b, "%d/%m/%Y", mix_neg), "csv",
              {"encoding": "utf-8"}))
    V.append(("S11 dates '31-Dec-2025' + time in one column", english(b, "%d-%b-%Y", combine_time=True), "csv",
              {"encoding": "utf-8"}))
    V.append(("S12 month-first US dates '12/31/2025'", english(b, "%m/%d/%Y"), "csv", {"encoding": "utf-8"}))
    V.append(("S13 Windows-1256 (Arabic ANSI) encoding", ar, "csv", {"encoding": "cp1256"}))
    v = english(b)
    v["Date"] = pd.to_datetime(v["Date"])
    V.append(("S14 .xlsx with real date cells", v, "xlsx", {}))
    v = english(b)
    v["Date"] = (pd.to_datetime(v["Date"]) - pd.Timestamp("1899-12-30")).dt.days
    V.append(("S15 .xlsx with Excel serial dates (45292)", v, "xlsx", {}))
    V.append(("S16 .xlsx Arabic headers + Arabic text", ar, "xlsx", {}))
    return V


def build_bank_variants(b):
    V = [("B00 clean PaySim, UTF-8", b, "csv", {"encoding": "utf-8"})]
    ar = b.rename(columns={"step": "الساعة", "type": "نوع العملية", "amount": "المبلغ", "nameOrig": "الحساب",
                           "oldbalanceOrg": "الرصيد قبل", "newbalanceOrig": "الرصيد بعد", "nameDest": "المستفيد",
                           "oldbalanceDest": "رصيد المستفيد قبل", "newbalanceDest": "رصيد المستفيد بعد",
                           "isFraud": "isFraud", "isFlaggedFraud": "isFlaggedFraud"})
    V.append(("B01 Arabic headers", ar, "csv", {"encoding": "utf-8-sig"}))
    v = ar.copy()
    v["نوع العملية"] = v["نوع العملية"].map({"PAYMENT": "دفع", "TRANSFER": "تحويل", "CASH_OUT": "سحب نقدي",
                                             "CASH_IN": "إيداع نقدي", "DEBIT": "خصم"})
    V.append(("B02 Arabic headers + Arabic transaction types", v, "csv", {"encoding": "utf-8-sig"}))
    v = b.copy()
    for c in ("amount", "oldbalanceOrg", "newbalanceOrig", "oldbalanceDest", "newbalanceDest"):
        v[c] = [ar_digits(jd_suffix(x)) for x in b[c]]
    V.append(("B03 Arabic-Indic digits + 'د.أ' in all money columns", v, "csv", {"encoding": "utf-8-sig"}))
    v = b.copy()
    for c in ("amount", "oldbalanceOrg", "newbalanceOrig", "oldbalanceDest", "newbalanceDest"):
        v[c] = [euro(x) for x in b[c]]
    V.append(("B04 European '1.250,50', semicolon ';'", v, "csv", {"encoding": "utf-8", "sep": ";"}))
    V.append(("B05 .xlsx", b, "xlsx", {}))
    return V


def write(name, df, kind, opts):
    safe = name.split(" ")[0]
    if kind == "xlsx":
        p = OUT / f"{safe}.xlsx"
        df.to_excel(p, index=False)
    else:
        p = OUT / f"{safe}.csv"
        df.to_csv(p, index=False, encoding=opts.get("encoding", "utf-8"), sep=opts.get("sep", ","))
    return p


# ---------------------------------------------------------------- run one
def run_one(domain, title, path):
    r = {"variant": title, "file": path.name}
    try:
        df = read_uploaded(path.read_bytes(), path.name)
    except Exception as exc:
        r.update(loaded=f"NO: {type(exc).__name__}: {exc}")
        return r, None
    r["loaded"] = f"yes, {len(df):,} rows x {df.shape[1]} cols"
    cfg = load_config(domain)
    mapping, details = auto_map(df.head(20000), cfg)
    r["mapping"] = {f: d for f, d in details.items()}
    r["unused"] = [str(c) for c in df.columns if c not in mapping.values()]
    # parse failures per mapped number/date column (same parsers as the app)
    fails = {}
    for f, col in mapping.items():
        kind = cfg["fields"][f].get("type")
        raw = df[col]
        if kind == "number":
            n = int((to_number(raw).isna() & raw.notna()).sum())
        elif kind in ("date", "datetime"):
            n = int((to_datetime(raw).isna() & raw.notna()).sum())
        else:
            continue
        if n:
            fails[f"{col}->{f}"] = n
    r["parse_fail"] = fails
    t = time.time()
    try:
        results, report = run_analysis(domain, df, mapping)
    except Exception as exc:
        r["analysis"] = f"CRASH: {type(exc).__name__}: {exc}"
        return r, None
    r["seconds"] = round(time.time() - t, 1)
    r["report"] = [f"[{s}] {m}" for s, m in report if s != "info"]
    if results is None:
        r["analysis"] = "stopped"
        return r, None
    r["analysis"] = "ok"
    out = {}
    for lvl, res in results.items():
        fr = res["frame"]
        key = next(c for c in ("transaction_id", "account_id", "employee_id") if c in fr.columns)
        if lvl == "employee_day":
            ids = fr.loc[fr["is_alert"], "timestamp"].astype(str) + "|" + fr.loc[fr["is_alert"], key].astype(str)
            top = fr[fr["is_alert"]].nlargest(10, "rank_score")
            top_ids = top["timestamp"].astype(str) + "|" + top[key].astype(str)
        else:
            ids = fr.loc[fr["is_alert"], key].astype(str)
            top_ids = fr[fr["is_alert"]].nlargest(10, "rank_score")[key].astype(str)
        a = fr[fr["is_alert"]]
        ev = res["evaluation"]
        fin = ev[ev["method"] == "FINAL (combined)"].iloc[0] if len(ev) else None
        out[lvl] = {"records": len(fr), "alerts": len(a), "ids": set(ids), "top10": list(top_ids),
                    "cats": a["risk_category"].value_counts().to_dict(),
                    "recall": None if fin is None else fin.recall,
                    "precision": None if fin is None else fin.precision}
    return r, out


def compare(base, cur):
    if base is None or cur is None:
        return "–"
    parts = []
    for lvl, b in base.items():
        c = cur.get(lvl)
        if c is None:
            parts.append(f"{lvl}: level missing")
            continue
        inter = len(b["ids"] & c["ids"])
        union = len(b["ids"] | c["ids"]) or 1
        top_same = len(set(b["top10"]) & set(c["top10"]))
        same = "IDENTICAL" if b["ids"] == c["ids"] else f"overlap {inter / union:.0%}"
        parts.append(f"{lvl}: {c['records']:,} rec (clean {b['records']:,}), {c['alerts']} alerts "
                     f"(clean {b['alerts']}), {same}, top-10 same {top_same}/10")
    return "; ".join(parts)


def main():
    summary = []
    for domain, variants in (("sales", build_sales_variants(sales_base())),
                             ("bank", build_bank_variants(bank_base()))):
        base_out = None
        for title, df, kind, opts in variants:
            try:
                path = write(title, df, kind, opts)
            except Exception as exc:
                say(f"\n## {title}\nCOULD NOT WRITE TEST FILE: {type(exc).__name__}: {exc}")
                summary.append((title, "file not written", "", "", ""))
                continue
            r, out = run_one(domain, title, path)
            if base_out is None and out is not None:
                base_out = out
            say(f"\n## {title}\nfile: variants/{r['file']}\nloaded: {r['loaded']}")
            if "mapping" in r:
                say("mapping: " + " | ".join(f"{c} -> {f} ({conf})" for f, (c, s, conf) in r["mapping"].items()))
                say("not used: " + (", ".join(r["unused"]) or "none"))
                say("values that failed to parse: " + (", ".join(f"{k}: {v:,}" for k, v in r["parse_fail"].items())
                                                       or "none"))
                for line in r.get("report", []):
                    say("  " + line)
                say(f"analysis: {r.get('analysis')}" + (f" ({r['seconds']}s)" if "seconds" in r else ""))
            if out:
                for lvl, o in out.items():
                    rec = "" if o["recall"] is None else f", recall {o['recall']:.0%}, precision {o['precision']:.0%}"
                    say(f"  {lvl}: {o['records']:,} records, {o['alerts']} alerts {o['cats']}{rec}")
                cmp = compare(base_out, out)
                say("vs clean: " + cmp)
            else:
                cmp = "–"
            low = [f for f, d in r.get("mapping", {}).items() if d[2] != "High"]
            summary.append((title, r["loaded"].split(",")[0], r.get("analysis", "–"),
                            ", ".join(f"{k}: {v:,}" for k, v in r.get("parse_fail", {}).items()) or "0",
                            cmp))
    say("\n# SUMMARY")
    for row in summary:
        say(" || ".join(map(str, row)))
    (HERE / "variants_results.md").write_text("\n".join(log), encoding="utf-8")


if __name__ == "__main__":
    main()
