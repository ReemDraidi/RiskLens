"""
Column mapping and data validation.

Every business domain (sales, procurement, payments, ...) defines a set of
CANONICAL fields in its YAML config, e.g. `transaction_id`, `timestamp`,
`net_amount`. A user's CSV can use any column names: the mapping
{canonical field -> user column} translates it, so the detection logic never
depends on one specific dataset.
"""
from difflib import SequenceMatcher

import numpy as np
import pandas as pd


def _norm(name):
    return "".join(ch for ch in str(name).lower() if ch.isalnum())


# ---------------------------------------------------------------------
# Automatic column matching
# ---------------------------------------------------------------------
# Each column gets a score for each field from two independent clues:
#   1. its NAME   (exact alias, alias contained in the name, or similar spelling)
#   2. its VALUES (looks like dates? times? 'refund/void'? small integers? ...)
# The best pairs are assigned first, so every column is used once.

def _name_score(column, field, aliases):
    col = _norm(column)
    best = 0.0
    for alias in [field] + list(aliases):
        a = _norm(alias)
        if not a:
            continue
        if col == a:
            return 1.0
        if len(a) >= 3 and (a in col or (len(col) >= 3 and col in a)):
            best = max(best, 0.85)
        else:
            ratio = SequenceMatcher(None, col, a).ratio()
            if ratio >= 0.6:
                best = max(best, 0.8 * ratio)
    return best


def _value_lookup(values_map):
    return {_norm(v) for variants in values_map.values() for v in variants}


def _content_score(series, hint, values_map=None):
    """How well the VALUES of a column fit a kind of field (0..1)."""
    s = series.dropna()
    if s.empty:
        return 0.3 if hint == "sparse_text" else 0.0
    s = s.sample(min(len(s), 3000), random_state=0)
    # Arabic-Indic digits -> 0-9 first, so '٠٩:١١' is recognised as a time like '09:11'
    text = s.astype(str).str.strip().str.translate(_ARABIC_DIGITS)
    numeric = to_number(s)
    num_share = numeric.notna().mean()
    if hint in ("datetime", "date"):
        if num_share > 0.9 or text.str.fullmatch(r"\d{1,2}:\d{2}(:\d{2})?").mean() > 0.5:
            return 0.0  # plain numbers or clock times are not dates
        parsed = to_datetime(text)
        if parsed.notna().mean() < 0.9:
            return 0.0
        has_time = (parsed.dropna().dt.time.astype(str) != "00:00:00").mean() > 0.05
        return 1.0 if has_time == (hint == "datetime") else 0.35
    if hint == "time":
        return float(text.str.fullmatch(r"\d{1,2}:\d{2}(:\d{2})?").mean() >= 0.9)
    if hint == "values":
        lookup = _value_lookup(values_map or {})
        share = text.map(_norm).isin(lookup).mean()
        return 1.0 if share >= 0.8 else (0.5 if share >= 0.5 else 0.0)
    if hint == "binary":
        return float(num_share > 0.99 and set(numeric.dropna().unique()) <= {0, 1})
    if num_share < 0.95:   # remaining numeric hints
        if hint == "low_cardinality_text":
            ratio = text.nunique() / len(text)
            # fewer distinct values -> more likely a store/branch than a person
            return 0.6 - min(text.nunique(), 200) / 2000 if 1 < text.nunique() <= 200 and ratio < 0.05 else 0.0
        if hint == "few_values":   # e.g. a shift column: Morning / Evening / Night
            return 0.6 if 2 <= text.nunique() <= 4 else 0.0
        if hint == "code":
            return 0.5 if 3 <= text.nunique() <= 5000 and text.nunique() / len(text) < 0.3 else 0.0
        if hint == "repeating_id":
            ratio = text.nunique() / len(text)
            # e.g. receipt numbers: many different values, repeated on each line of a basket
            return 0.9 if 0.2 <= ratio <= 0.98 else (0.6 if ratio > 0.98 else 0.0)
        if hint == "sparse_text":
            return 0.6 if (text == "").mean() > 0.8 else 0.0
        return 0.0
    n = numeric.dropna()
    if hint == "small_integer":
        integer = (n == n.round()).mean() > 0.97
        return 0.9 if integer and 1 <= n.abs().median() <= 20 and (n != 0).mean() > 0.95 else 0.0
    if hint == "mostly_zero":
        zero = (n == 0).mean()
        return 0.9 if 0.4 <= zero < 1 and n.nunique() > 2 else 0.0
    if hint == "amount":
        return 0.4 if (n != 0).mean() > 0.6 else 0.1
    if hint == "repeating_id":
        # Whole-number IDs such as invoice 489434 repeat on each line just like text IDs,
        # so they get the same score (amounts with decimals are not IDs).
        if not (n == n.round()).all():
            return 0.0
        ratio = n.nunique() / len(n)
        return 0.9 if 0.2 <= ratio <= 0.98 else (0.6 if ratio > 0.98 else 0.0)
    return 0.0


DISTINCTIVE = {"datetime", "date", "time", "values", "binary", "small_integer", "mostly_zero", "repeating_id"}


def auto_map(df, config, threshold=0.4):
    """Match the user's columns to canonical fields automatically.

    Returns (mapping, details). details[field] = (column, score, confidence)
    where confidence is High / Medium / Low, shown to the user to check.
    """
    fields = config["fields"]
    values = config.get("values", {})
    pairs = []
    for field, spec in fields.items():
        hint = spec.get("detect")
        for col in df.columns:
            name = _name_score(col, field, spec.get("aliases", []))
            content = _content_score(df[col], hint, values.get(field)) if hint else 0.0
            score = 0.6 * name + 0.4 * content if hint else name
            if hint in DISTINCTIVE and content >= 0.9:
                score = max(score, 0.55)   # values alone are convincing (e.g. 'HH:MM' times)
            if name >= 1.0:
                # The exact name of the field (or a listed alias, e.g. 'Invoice') is strong
                # evidence: it must beat a column that only LOOKS similar by its values.
                score = max(score, 0.75)
            if name == 0 and content < 0.9:
                # Weak value clues alone (e.g. "few distinct values" fits a store,
                # a shift or an employee equally) are not enough: the user decides.
                score = min(score, 0.3)
            pairs.append((score, field, col))
    mapping, details, used = {}, {}, set()
    for score, field, col in sorted(pairs, key=lambda p: p[0], reverse=True):
        if score < threshold or field in mapping or col in used:
            continue
        mapping[field] = col
        used.add(col)
        details[field] = (col, round(score, 2), "High" if score >= 0.75 else "Medium" if score >= 0.55 else "Low")
    # A full timestamp makes separate date/time columns unnecessary.
    if "timestamp" in mapping:
        for f in ("date", "time"):
            if f in mapping:
                details.pop(f), mapping.pop(f)
    return mapping, details


def suggest_mapping(columns, fields):
    """Name-only matching (kept for scripts that only have column names)."""
    return auto_map(pd.DataFrame(columns=list(columns)), {"fields": fields})[0]


def apply_mapping(df, mapping, config):
    """Rename + convert the user's data to canonical fields.

    Returns (canonical_df, report). `report` is a list of
    (severity, message) with severity in {"error", "warning", "info"}.
    Records are never silently dropped: problems are reported.
    """
    fields = config["fields"]
    report = []
    if df.empty:
        return None, [("error", "The file has no data rows.")]
    mapping = {f: c for f, c in mapping.items() if c}

    # --- required fields -------------------------------------------------
    for field, spec in fields.items():
        if spec.get("required") and field not in mapping:
            alt = spec.get("or")
            if alt and all(a in mapping for a in alt):
                continue
            report.append(("error", f"Required field '{field}' is not mapped. {spec.get('help', '')}".strip()))
    missing_cols = [c for c in mapping.values() if c not in df.columns]
    for c in missing_cols:
        report.append(("error", f"Mapped column '{c}' does not exist in the file."))
    if any(s == "error" for s, _ in report):
        return None, report

    out = pd.DataFrame(index=df.index)
    for field, col in mapping.items():
        spec = fields.get(field, {})
        kind = spec.get("type", "text")
        raw = df[col]
        if kind == "number":
            values = to_number(raw)
            bad = values.isna() & raw.notna()
            if bad.any():
                report.append(("warning", f"'{col}' -> {field}: {int(bad.sum()):,} non-numeric values set to empty."))
            out[field] = values
        elif kind in ("datetime", "date"):
            values = to_datetime(raw)
            bad = values.isna() & raw.notna()
            if bad.mean() > 0.5:
                report.append(("error", f"'{col}' could not be read as dates ({bad.mean():.0%} invalid)."))
            elif bad.any():
                report.append(("warning", f"'{col}' -> {field}: {int(bad.sum()):,} invalid dates."))
            if date_order(raw) == "ambiguous":
                report.append(("warning", f"'{col}': no date has a day above 12, so day/month order cannot be "
                                          "proven. Read as day/month (e.g. 03/04 = 3 April). If the file uses "
                                          "month/day, convert it to YYYY-MM-DD first."))
            out[field] = values
        elif field == "time":
            # '٠٩:١١' -> '09:11' so it can be combined with the date
            out[field] = raw.astype("string").str.strip().str.translate(_ARABIC_DIGITS)
        else:
            out[field] = raw.astype("string")

    # --- build a single timestamp from date (+ time) if needed ----------
    if "timestamp" not in out and "date" in out:
        if "time" in out:
            out["timestamp"] = pd.to_datetime(
                out["date"].dt.strftime("%Y-%m-%d") + " " + out["time"].fillna("00:00"),
                errors="coerce")
        else:
            out["timestamp"] = out["date"]

    # --- defaults for optional fields -----------------------------------
    for field, spec in fields.items():
        if field not in out and "default" in spec:
            out[field] = spec["default"]
            report.append(("info", f"'{field}' not mapped: using default value '{spec['default']}'."))
            # e.g. no sale/refund column: a negative quantity or amount is a return/cancellation
            infer = spec.get("infer_when_missing")
            if infer:
                neg = pd.Series(False, index=out.index)
                for f in infer.get("negative", []):
                    if f in out:
                        neg |= pd.to_numeric(out[f], errors="coerce").fillna(0) < 0
                if neg.any():
                    out.loc[neg, field] = infer["value"]
                    report.append(("warning", f"No '{field}' column: {int(neg.sum()):,} rows with a negative "
                                              f"{' or '.join(infer['negative'])} are treated as '{infer['value']}'."))

    # --- blank IDs of people (e.g. no cashier recorded) ------------------
    # They are left out of the per-person checks instead of being merged into
    # one giant 'unknown' person whose totals would dominate the alerts.
    for field, spec in fields.items():
        if spec.get("entity") and field in mapping and field in out:
            out[field] = out[field].str.strip().replace("", pd.NA)
            missing = int(out[field].isna().sum())
            if missing:
                report.append(("warning", f"{missing:,} rows have no {field.replace('_', ' ')}: they are kept for the "
                                          f"other checks but left out of the per-{field.split('_')[0]} checks."))

    # --- translate category values (e.g. 'Payment' -> 'sale') ------------
    for field, values_map in config.get("values", {}).items():
        if field not in out:
            continue
        lookup = {_norm(v): canon for canon, variants in values_map.items() for v in variants}
        known = out[field].map(lambda v: pd.notna(v) and _norm(v) in lookup)
        translated = out[field].map(lambda v: lookup.get(_norm(v), "other") if pd.notna(v) else "other")
        unknown = out.loc[~known, field].dropna().unique()
        if len(unknown):
            report.append(("warning", f"{field}: unrecognised values {list(unknown[:5])} treated as 'other'. "
                                      f"Add them under 'values' in the config to use them."))
        out[field] = translated

    # --- general quality checks ------------------------------------------
    if "timestamp" in out and out["timestamp"].isna().all():
        report.append(("error", "No valid timestamps found."))
    for field in out.columns:
        share = out[field].isna().mean()
        if 0 < share and fields.get(field, {}).get("required"):
            report.append(("warning", f"{field}: {share:.1%} missing values."))
    report.append(("info", f"{len(out):,} records and {len(mapping)} mapped fields loaded."))
    if any(s == "error" for s, _ in report):
        return None, report
    return out, report


# ---------------------------------------------------------------------
# Reading numbers and dates written in local formats
# ---------------------------------------------------------------------
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,")


# Arabic letters and currency signs are written as real characters (not \\u
# escapes) because the newer pandas string engine does not accept \\u in regexes.
_LETTERS = "A-Za-z" + chr(0x0600) + "-" + chr(0x06FF)
_CURRENCY = "$" + chr(0x20AC) + chr(0x00A3) + chr(0x00A5)
_NUMBER_TEXT = (
    rf"\s*(?:[{_LETTERS}.]{{1,4}}\s+|[{_CURRENCY}])?"     # optional currency before: 'JOD ', '$'
    r"\(?[-+]?\s*\d[\d.,\s]*\)?"                           # the number, maybe (negative)
    rf"\s*(?:%|[{_LETTERS}.$" + chr(0x20AC) + r"]{1,4})?\s*"  # optional unit after: '%', ' JD'
)


def to_number(raw):
    """'JOD 1,250.50', '(35.00)', '-35', '\u0661\u0662\u0663', '12 %' -> numbers.
    Codes such as 'SQ-1047' or 'SUP-11' are NOT numbers and stay empty."""
    if pd.api.types.is_numeric_dtype(raw):
        return pd.to_numeric(raw, errors="coerce")
    text = raw.astype("string").str.strip().str.translate(_ARABIC_DIGITS)
    looks_numeric = text.str.fullmatch(_NUMBER_TEXT, na=False)
    negative = text.str.match(r"^\s*\(.*\)\s*$", na=False) | text.str.match(r"^\D{0,5}-\s*\d", na=False)
    # keep only the number itself, so a dot in a currency such as 'د.أ' is not read as a decimal point
    core = text.str.extract(r"(\d[\d.,\s]*)", expand=False).fillna("")
    cleaned = core.str.replace(r"[^0-9.,]", "", regex=True).str.rstrip(".,")
    # '1.250,50' (European) -> '1250.50'; '1,250.50' -> '1250.50'
    euro = cleaned.str.contains(r"\.\d{3},\d{1,2}$", na=False) | cleaned.str.match(r"^\d+,\d{1,2}$", na=False)
    # Decided per COLUMN: if the column clearly writes decimals with a comma (and never
    # '1,250.50'), a whole number such as '1.250' is 1250, not 1.25. Without that evidence
    # '1.250' stays 1.25, because Jordanian dinars are often written with 3 decimals (fils).
    us_style = cleaned.str.contains(r",\d{3}\.\d{1,2}$", na=False)
    if euro.any() and not us_style.any():
        euro = euro | cleaned.str.fullmatch(r"\d{1,3}(?:\.\d{3})+", na=False)
    cleaned = cleaned.where(~euro, cleaned.str.replace(".", "", regex=False).str.replace(",", ".", regex=False))
    cleaned = cleaned.str.replace(",", "", regex=False)
    values = pd.to_numeric(cleaned, errors="coerce").where(looks_numeric)
    return values.where(~negative, -values.abs())


def to_datetime(raw):
    """Reads dates whether the day or the month comes first (29/10/2025 or
    10/29/2025), and Arabic digits. The reading that makes sense for more
    values wins; if both are possible, day-first (as in Jordan and Europe)."""
    if pd.api.types.is_datetime64_any_dtype(raw):
        return raw
    serial = _excel_serial(raw)
    if serial is not None:
        return serial
    text = raw.astype("string").str.strip().str.translate(_ARABIC_DIGITS)
    iso = text.str.match(r"^\d{4}-\d{1,2}-\d{1,2}", na=False).mean() > 0.9
    if iso:
        return pd.to_datetime(text, errors="coerce", format="mixed")
    order = date_order(text)
    if order in ("day-first", "month-first"):
        # Evidence from the whole column (a part above 12 can only be the day), so
        # 01/02 is read the same way as 31/12 or 12/31 in the same file.
        return pd.to_datetime(text, errors="coerce", dayfirst=order == "day-first", format="mixed")
    dayfirst = pd.to_datetime(text, errors="coerce", dayfirst=True, format="mixed")
    monthfirst = pd.to_datetime(text, errors="coerce", dayfirst=False, format="mixed")
    return dayfirst if dayfirst.notna().sum() >= monthfirst.notna().sum() else monthfirst


def combine_excel_sheets(sheets):
    """sheets = {name: DataFrame} from pd.read_excel(sheet_name=None).
    Returns (df, message). Sheets with the same columns (e.g. one per year) are
    stacked into one table; otherwise df is None and the user must pick a sheet."""
    sheets = {k: v for k, v in sheets.items() if not v.empty}
    if not sheets:
        return pd.DataFrame(), "The Excel file has no data."
    if len(sheets) == 1:
        return next(iter(sheets.values())), None
    first = list(next(iter(sheets.values())).columns)
    if all(list(v.columns) == first for v in sheets.values()):
        df = pd.concat(sheets.values(), ignore_index=True)
        return df, (f"Found {len(sheets)} sheets with the same columns ({', '.join(map(str, sheets))}): "
                    f"they were combined into one table of {len(df):,} rows.")
    return None, f"Found {len(sheets)} sheets with different columns: {', '.join(map(str, sheets))}."


def _excel_serial(raw):
    """Excel sometimes saves dates as day numbers (45292 = 1 Jan 2024, 45292.5 =
    noon). Only used for a column that is ALREADY being read as a date, and only
    when almost every value is such a number (20000-60000 = years 1954-2064)."""
    values = pd.to_numeric(raw.astype("string").str.strip().str.translate(_ARABIC_DIGITS), errors="coerce")
    present = raw.notna().sum()
    if not present or values.notna().sum() < 0.95 * present:
        return None
    if values.dropna().between(20000, 60000).mean() < 0.95:
        return None
    return pd.to_datetime(values.where(values.between(20000, 60000)), unit="D", origin="1899-12-30").dt.round("s")


def date_order(raw):
    """For dates like 03/04/2025: 'day-first' if some first part is above 12,
    'month-first' if some second part is above 12, 'ambiguous' if neither is,
    None if the column is not written as N/N/YYYY (or both orders occur)."""
    text = raw.astype("string").str.strip().str.translate(_ARABIC_DIGITS)
    parts = text.str.extract(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-]\d{2,4}\b")
    parts = parts.dropna().astype(int)
    if parts.empty or len(parts) < 0.5 * text.notna().sum():
        return None
    first, second = (parts[0] > 12).any(), (parts[1] > 12).any()
    if first and not second:
        return "day-first"
    if second and not first:
        return "month-first"
    return "ambiguous" if not first else None


def safe_div(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    return np.where(b != 0, a / np.where(b == 0, 1, b), 0.0)
