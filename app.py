"""
RiskLens - Operational fraud & anomaly detection (Streamlit application).

Pages:
  Overview       what needs attention in the selected analysis
  New analysis   choose a domain, load a file, check the column matching, run
  Alerts         flagged records, why they were flagged, reviewer decisions
  Evaluation     how well each method performed on data it had not seen
  Rules          the business rules, editable without changing code
  How it works   the system explained in plain words

Start with:
    python -m streamlit run app.py
"""
import hashlib
import io
import json
import os
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st
import yaml

import ui
from fraud_system.pipeline import available_domains, load_config, rule_columns, run_analysis, save_rules
from fraud_system.rules import validate_rules
from fraud_system.schema import _norm, auto_map, combine_excel_sheets
from fraud_system.learning import MIN_EACH_CLASS, learn_from_reviews
from fraud_system import storage
from fraud_system.storage import (REVIEW_STATUSES, delete_run, is_demo_dataset, load_saved_analyses, past_decisions,
                                  query, save_learned_scores, save_run, update_review)

PROJECT_DIR = Path(__file__).resolve().parent


def _demo_stem(name):
    """The full demo data in data/processed (built by the 0*_*.py scripts) or, in a fresh
    copy of the project without it (e.g. the online demo), the small copy in demo_data/."""
    full = PROJECT_DIR / "data" / "processed" / name
    if Path(f"{full}.parquet").exists() or Path(f"{full}.csv.gz").exists():
        return full
    return PROJECT_DIR / "demo_data" / name


DEMO_DATA = {
    "sales": _demo_stem("transactions_final"),
    "procurement": _demo_stem("procurement_lines"),
    "inventory": _demo_stem("stock_counts"),
    "bank": _demo_stem("paysim_sample"),
}
# Demo mode = the online demo: no full data in data/processed, so the small demo_data/ copy is used
# (or RISKLENS_DEMO=1). On a normal installation nothing below changes.
DEMO_MODE = (os.environ.get("RISKLENS_DEMO") == "1"
             or all(stem.parent.name == "demo_data" for stem in DEMO_DATA.values()))
SAMPLE_NAME = "Sample analysis (demo data)"
SAVED_ANALYSES = PROJECT_DIR / "demo_data" / "reviewed_analyses.db.gz"   # one reviewed analysis per area
if DEMO_MODE:   # the demo keeps its own database, apart from the one of a normal installation
    # The name follows the content of the ready analyses, so a new version of them starts a new database.
    _version = "_" + hashlib.sha1(SAVED_ANALYSES.read_bytes()).hexdigest()[:8] if SAVED_ANALYSES.exists() else ""
    storage.DB_PATH = PROJECT_DIR / "data" / f"online_demo{_version}.db"
NOT_MAPPED = "— not mapped —"
PROFILES = PROJECT_DIR / "data" / "mapping_profiles.json"
CATEGORY_ORDER = ["High risk", "Policy violation", "Statistical anomaly"]
LEVEL_NAMES = {
    "transaction": "Sales transactions", "employee_day": "Employee behaviour (per day)",
    "purchase_line": "Purchase lines & invoices", "purchase_order": "Purchase orders & approvals",
    "supplier_month": "Monthly spending per category", "stock_count": "Stock counts",
    "clerk_week": "Stock counters (per count date)", "payment": "Bank payments & transfers",
}

st.set_page_config(page_title="RiskLens", page_icon=str(PROJECT_DIR / "assets" / "risklens_icon.svg"),
                   layout="wide")
ui.apply_style()
st.logo(str(PROJECT_DIR / "assets" / "risklens_logo.svg"), size="large",
        icon_image=str(PROJECT_DIR / "assets" / "risklens_icon.svg"))


# =====================================================================
# Data helpers
# =====================================================================
@st.cache_data(show_spinner=False)
def read_excel_sheets(content: bytes):
    """Every sheet of an Excel file: {sheet name: DataFrame}."""
    return pd.read_excel(io.BytesIO(content), sheet_name=None)


@st.cache_data(show_spinner=False)
def read_uploaded(content: bytes, name: str):
    """CSV (any delimiter, UTF-8 or Windows-Arabic encoding) or Excel (first sheet;
    the upload page uses read_excel_sheets to offer all sheets)."""
    if name.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(content))
    for encoding in ("utf-8-sig", "cp1256", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(content), sep=None, engine="python", encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("Could not read the file. Save it as CSV (UTF-8) or Excel and try again.")


@st.cache_data(show_spinner=False)
def read_demo(stem: str):
    parquet = Path(f"{stem}.parquet")
    return pd.read_parquet(parquet) if parquet.exists() else pd.read_csv(f"{stem}.csv.gz")


LABEL_FIELDS = ("label", "label_type")


def demo_exists(domain):
    stem = DEMO_DATA.get(domain)
    return bool(stem) and (Path(f"{stem}.parquet").exists() or Path(f"{stem}.csv.gz").exists())


@st.cache_data(show_spinner=False)
def sample_file(domain: str) -> bytes:
    """A small example file in the format RiskLens expects for this area, so a
    user can compare it with their own export before uploading. Known-fraud
    label columns are removed: a real company file does not have them."""
    fields = load_config(domain)["fields"]
    label_names = {_norm(a) for f in LABEL_FIELDS for a in [f] + fields.get(f, {}).get("aliases", [])}
    if demo_exists(domain):
        df = read_demo(str(DEMO_DATA[domain]))
        df = df[[c for c in df.columns if _norm(c) not in label_names]].head(300)
    else:  # no demo data installed: an empty template with the field names
        df = pd.DataFrame(columns=[f for f in fields if f not in LABEL_FIELDS])
    return df.to_csv(index=False).encode("utf-8-sig")


@st.cache_data(show_spinner=False)
def cached_rule_columns(domain):
    """Names a rule can use, per level (None without demo data: then only the form of a rule is checked)."""
    return rule_columns(domain, read_demo(str(DEMO_DATA[domain])).head(300)) if demo_exists(domain) else None


def column_guide(domain):
    """Which columns the area needs, and the other names RiskLens recognises."""
    rows = []
    for field, spec in load_config(domain)["fields"].items():
        if field in LABEL_FIELDS:
            continue
        if spec.get("required"):
            need = "Required" + (f" (or: {', '.join(spec['or'])})" if spec.get("or") else "")
        else:
            need = "Optional"
        names = [a for a in spec.get("aliases", []) if a != field][:5]
        rows.append({"Field": field.replace("_", " "), "Needed": need, "Also recognised as": ", ".join(names)})
    return pd.DataFrame(rows).sort_values("Needed", key=lambda c: c.str.startswith("Optional"), kind="stable")


def profile_key(domain, columns):
    return domain + "|" + hashlib.sha1("|".join(sorted(map(str, columns))).encode("utf-8")).hexdigest()


def load_profile(domain, columns):
    try:
        return json.loads(PROFILES.read_text(encoding="utf-8")).get(profile_key(domain, columns))
    except Exception:
        return None


def save_profile(domain, columns, mapping):
    try:
        data = json.loads(PROFILES.read_text(encoding="utf-8")) if PROFILES.exists() else {}
    except Exception:
        data = {}
    data[profile_key(domain, columns)] = mapping
    PROFILES.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


@st.cache_data(show_spinner="Matching your columns...")
def cached_auto_map(domain, sample: pd.DataFrame):
    return auto_map(sample, load_config(domain))


def pct(x, digits=0):
    return "–" if pd.isna(x) else f"{x:.{digits}%}"


def level_name(level):
    return LEVEL_NAMES.get(level, level.replace("_", " ").capitalize())


# =====================================================================
# Sidebar: brand, analysis selector (navigation is added by st.navigation)
# =====================================================================
def ensure_sample_run():
    """Online demo only: when nobody has run an analysis yet (the hosted database starts empty and
    is reset when the app sleeps), load the ready analyses with simulated reviews, one per area.
    Without that file, run the sales demo once so visitors still see a labelled example."""
    if not DEMO_MODE or st.session_state.get("sample_checked"):
        return
    st.session_state["sample_checked"] = True
    if int(query("SELECT COUNT(*) AS n FROM runs")["n"].iloc[0]) > 0:
        return
    if SAVED_ANALYSES.exists():
        load_saved_analyses(SAVED_ANALYSES)
        return
    if not demo_exists("sales"):
        return
    with st.spinner("Preparing a sample analysis..."):
        df = read_demo(str(DEMO_DATA["sales"]))
        mapping, _ = cached_auto_map("sales", df.head(20000))
        results, _ = run_analysis("sales", df, mapping)
        if results is None or int(query("SELECT COUNT(*) AS n FROM runs")["n"].iloc[0]) > 0:
            return
        rates = load_config("sales").get("alert_rate", {})
        run_id = save_run("sales", SAMPLE_NAME, results,
                          json.dumps({"mapping": mapping, "alert_rates": rates, "train_fraction": 0.5}))
    st.session_state["last_run"] = run_id


ensure_sample_run()
runs = query("SELECT * FROM runs ORDER BY run_id DESC")
domain_titles = available_domains()
selected_run = None
if len(runs):
    run_ids = runs["run_id"].tolist()
    default = run_ids.index(st.session_state["last_run"]) if st.session_state.get("last_run") in run_ids else 0
    labels = {r.run_id: (f"#{r.run_id} · Sample analysis · {domain_titles.get(r.domain, r.domain)}"
                         if r.dataset == SAMPLE_NAME else
                         f"#{r.run_id} · {domain_titles.get(r.domain, r.domain)} · {str(r.created_at)[:16]}")
              for r in runs.itertuples()}
    with st.sidebar:
        st.caption("ANALYSIS SHOWN")
        selected_run = int(st.selectbox("Analysis", run_ids, index=default, format_func=labels.get,
                                        label_visibility="collapsed"))
with st.sidebar:
    st.caption("RiskLens highlights records worth reviewing. An alert is not proof of fraud: "
               "a person always makes the final decision.")


def learn(run_id, use_past=True):
    """Re-order the alerts of one analysis from saved decisions (this analysis and earlier ones)."""
    run = query("SELECT * FROM runs WHERE run_id=?", (int(run_id),)).iloc[0]
    # The online demo is shared by all visitors, so nothing is remembered between analyses there.
    past = (past_decisions(run["domain"], run_id, is_demo_dataset(run["dataset"]))
            if use_past and not DEMO_MODE else None)
    scores, status = learn_from_reviews(query("SELECT * FROM alerts WHERE run_id=?", (int(run_id),)), past)
    if scores:
        save_learned_scores(scores)
    return scores, status


def need_run():
    if selected_run is None:
        ui.card("No analysis yet",
                "Start with <b>New analysis</b>: choose a business area, load a file and run the analysis.",
                accent=True)
        if st.button("Start a new analysis", type="primary"):
            st.switch_page(PAGES["new"])
        st.stop()


def current_run():
    return runs[runs["run_id"] == selected_run].iloc[0]


def run_eyebrow():
    """'Sample analysis' for the automatic demo run, otherwise the analysis number."""
    is_sample = selected_run is not None and current_run()["dataset"] == SAMPLE_NAME
    return f"Sample analysis · #{selected_run}" if is_sample else f"Analysis #{selected_run}"


# =====================================================================
# PAGE: Overview
# =====================================================================
def page_overview():
    need_run()
    run = current_run()
    alerts = query("SELECT * FROM alerts WHERE run_id=?", (selected_run,))
    summary = query("SELECT * FROM level_summary WHERE run_id=?", (selected_run,))
    ui.header("Overview", f"{escape(domain_titles.get(run['domain'], run['domain']))} · "
              f"{escape(str(run['dataset']))} · analysed {str(run['created_at'])[:16].replace('T', ' ')}",
              eyebrow=run_eyebrow())
    if DEMO_MODE:
        b = st.columns([3, 1], vertical_alignment="center")
        with b[0]:
            if run["dataset"] == SAMPLE_NAME:
                st.caption("This is a sample analysis of demo data, to show what RiskLens does. Its reviews are "
                           "simulated from the known answers; choose another area under 'Analysis shown'.")
        with b[1]:
            if st.button("Analyse your own file  →", type="primary", use_container_width=True):
                st.switch_page(PAGES["new"])

    records = int(summary["records"].sum())
    reviewed = alerts["review_status"].isin(["Confirmed fraud", "False alarm"]).sum()
    c = st.columns(4)
    with c[0]:
        ui.kpi("Records checked", f"{records:,}", "everything in the file")
    with c[1]:
        ui.kpi("Alerts", f"{len(alerts):,}", f"{len(alerts) / max(records, 1):.2%} of records need a look", accent=True)
    with c[2]:
        top = int((alerts["category"] == "High risk").sum()) + int((alerts["category"] == "Policy violation").sum())
        ui.kpi("Start with these", f"{top:,}", "high risk + policy violations")
    with c[3]:
        ui.kpi("Reviewed", f"{reviewed:,}",
               f"{int((alerts['review_status'] == 'Confirmed fraud').sum())} confirmed · "
               f"{int((alerts['review_status'] == 'False alarm').sum())} false alarms")

    if alerts.empty:
        ui.card("Nothing to review", "No record in this file stood out.")
        return

    st.write("")
    left, right = st.columns([3, 2])
    with left:
        st.markdown("### What was checked")
        for lvl, g in alerts.groupby("level"):
            n_rec = int(summary.loc[summary["level"] == lvl, "records"].sum())
            counts = g["category"].value_counts()
            badges = "".join(f"{ui.badge(cat)} <span style='margin-right:.6rem'>{int(counts.get(cat, 0))}</span>"
                             for cat in CATEGORY_ORDER if counts.get(cat, 0))
            ui.card(level_name(lvl), f"<b>{len(g):,}</b> alerts out of {n_rec:,} records<br>"
                                     f"<div style='margin-top:.5rem'>{badges}</div>")
    with right:
        st.markdown("### Where to look first")
        loc = summary.groupby("location")[["records", "alerts"]].sum()
        loc["rate"] = loc["alerts"] / loc["records"].clip(lower=1)
        loc = loc.sort_values("rate", ascending=False).head(5)
        top_rate = loc["rate"].max() or 1
        ui.card("Locations by alert rate", ui.list_rows(
            [(escape(str(i)), f"{r.rate:.2%}", r.rate / top_rate) for i, r in loc.iterrows()]))
        emp = alerts[alerts["employee_id"].notna() & ~alerts["employee_id"].isin(["", "nan", "None"])]
        if len(emp):
            e = (emp.groupby("employee_id")
                 .agg(alerts=("alert_id", "count"), high=("category", lambda s: (s == "High risk").sum()))
                 .sort_values(["high", "alerts"], ascending=False).head(5))
            top_n = e["alerts"].max() or 1
            ui.card("People with most alerts", ui.list_rows(
                [(escape(str(i)), f"{r.alerts} alerts · {r.high} high risk", r.alerts / top_n)
                 for i, r in e.iterrows()]))
        rules = alerts["rules_fired"].fillna("").str.split(", ").explode()
        rules = rules[rules != ""].value_counts().head(5)
        if len(rules):
            ui.card("Rules broken most often",
                    "".join(f'<span class="rl-chip"><b>{escape(k)}</b> · {v}</span>' for k, v in rules.items()))

    st.write("")
    if st.button("Review the alerts  →", type="primary"):
        st.switch_page(PAGES["alerts"])


# =====================================================================
# PAGE: New analysis
# =====================================================================
def page_new_analysis():
    ui.header("New analysis", "Load a file from your business system. RiskLens recognises the columns, "
                              "learns what is normal and highlights what is not.", eyebrow="Analyse data")

    ui.step(1, "Choose the business area")
    cols = st.columns(len(domain_titles))
    if "domain" not in st.session_state:
        st.session_state["domain"] = list(domain_titles)[0]
    for col, (key, title) in zip(cols, domain_titles.items()):
        with col:
            chosen = st.session_state["domain"] == key
            ui.card(("✓ " if chosen else "") + escape(title), escape(load_config(key).get("description", "")),
                    accent=chosen)
            if st.button("Selected" if chosen else "Choose", key=f"dom_{key}", use_container_width=True,
                         type="primary" if chosen else "secondary", disabled=chosen):
                st.session_state["domain"] = key
                st.session_state.pop("just_ran", None)
                st.rerun()
    domain = st.session_state["domain"]
    cfg = load_config(domain)

    ui.step(2, "Load the data")
    sources = ["Upload a file (CSV or Excel)"]
    if demo_exists(domain):
        sources.insert(0, "Use the demo dataset")
    source = st.radio("Data source", sources, horizontal=True, label_visibility="collapsed")
    if source.startswith("Use the demo"):
        df, dataset_name = read_demo(str(DEMO_DATA[domain])), f"{domain} demo dataset"
    else:
        left, right = st.columns([3, 1], vertical_alignment="center")
        with left:
            ui.card("Not sure what your file should look like?",
                    "Your column names do not need to match: RiskLens recognises them. Download an example "
                    "file for this area, or open the column guide to see what is required.")
        with right:
            st.download_button("Download a sample file", sample_file(domain), file_name=f"risklens_sample_{domain}.csv",
                               mime="text/csv", use_container_width=True, icon=":material/download:")
        with st.expander("Column guide"):
            st.dataframe(column_guide(domain), hide_index=True, use_container_width=True)
            st.caption("A column with known fraud cases (for example isFraud) is optional. "
                       "It is used only to measure accuracy, never to make the decisions.")
        up = st.file_uploader("CSV or Excel file", type=["csv", "xlsx", "xls"])
        if up is None:
            st.stop()
        # A damaged, empty or old-format file must give a clear message, not a Python error page.
        is_excel = up.name.lower().endswith((".xlsx", ".xls"))
        try:
            loaded = read_excel_sheets(up.getvalue()) if is_excel else read_uploaded(up.getvalue(), up.name)
        except Exception:
            st.error(f"Could not read '{up.name}'. The file may be empty or damaged, or in the old .xls format. "
                     "Open it in Excel, save it as .xlsx or CSV (UTF-8), and upload it again.")
            st.stop()
        if is_excel:
            # Never drop sheets silently: combine sheets with the same columns, else let the user pick one.
            sheets = loaded
            df, sheet_note = combine_excel_sheets(sheets)
            if df is None:
                st.info(sheet_note + " Choose the sheet to analyse.")
                pick = st.selectbox("Sheet", list(sheets))
                df = sheets[pick]
            elif sheet_note:
                st.info(sheet_note)
        else:
            df = loaded
        if df.empty:
            st.error(f"'{up.name}' has no data rows. Choose a file with at least one record.")
            st.stop()
        dataset_name = up.name
    ui.card("", f"<b>{escape(dataset_name)}</b> · {len(df):,} rows · {df.shape[1]} columns")
    with st.expander("Preview the first rows"):
        st.dataframe(df.head(20))

    ui.step(3, "Check the column matching")
    saved = load_profile(domain, df.columns)
    if saved:
        suggested = {f: c for f, c in saved.items() if c in df.columns}
        confidence = {f: "Saved" for f in suggested}
        st.success("Using the matching you confirmed before for files with these columns.")
    else:
        suggested, details = cached_auto_map(domain, df.head(20000))
        confidence = {f: d[2] for f, d in details.items()}
    required = [f for f, sp in cfg["fields"].items() if sp.get("required")]
    missing_required = [f for f in required if f not in suggested
                        and not all(a in suggested for a in cfg["fields"][f].get("or", ["_"]))]
    needs_check = bool(missing_required) or any(c == "Low" for c in confidence.values())
    conf_style = {**ui.CONFIDENCE_STYLE, "Saved": ("#3D6A87", "#DDE9F1")}

    rows = "".join(
        f'<div class="rl-row"><div style="flex:1"><span class="rl-row-main">{escape(str(suggested[f]))}</span>'
        f'<span class="rl-row-side"> → {escape(f)}{" ★" if f in required else ""}</span></div>'
        f'{ui.badge(confidence[f], conf_style)}</div>' for f in suggested)
    unused = [str(c) for c in df.columns if c not in suggested.values()]
    ui.card(f"{len(suggested)} columns recognised automatically",
            rows + f'<div class="rl-note">Not used: {escape(", ".join(unused)) if unused else "none"} · '
                   f'★ required · Low = please check</div>')
    if missing_required:
        st.warning("Could not find: " + ", ".join(missing_required) + ". Please choose them below.")

    options = [NOT_MAPPED] + list(df.columns)
    mapping = {}
    with st.expander("Change the matching", expanded=needs_check):
        st.caption("★ = required. Label fields are optional and only used to measure accuracy.")
        cols = st.columns(3)
        for i, (field, spec) in enumerate(cfg["fields"].items()):
            star = " ★" if spec.get("required") else ""
            default = options.index(suggested[field]) if field in suggested else 0
            with cols[i % 3]:
                sel = st.selectbox(f"{field}{star}", options, index=default,
                                   key=f"map_{profile_key(domain, df.columns)}_{field}",
                                   help=spec.get("help") or f"Type: {spec.get('type', 'text')}")
            if sel != NOT_MAPPED:
                mapping[field] = sel

    ui.step(4, "Run")
    rates = {lvl: r for lvl, r in cfg.get("alert_rate", {}).items()}
    train_fraction, compare = 0.5, False
    with st.expander("Advanced settings"):
        st.caption("Alert budget = the share of records shown as alerts. Lower means fewer alerts that are "
                   "more often right, but more missed cases.")
        rate_cols = st.columns(max(1, len(rates)))
        for i, (lvl, rate) in enumerate(list(rates.items())):
            with rate_cols[i]:
                rates[lvl] = st.slider(f"{level_name(lvl)} (%)", 0.1, 5.0, rate * 100, 0.1) / 100
        train_fraction = st.slider("Share of the timeline used to learn normal behaviour", 0.3, 0.8, 0.5, 0.05,
                                   help="RiskLens learns from the earlier period and is tested on the later, "
                                        "unseen period.")
        compare = st.checkbox("Also compare Local Outlier Factor and Random Forest (for the evaluation page)")
        run_settings = {}
        biz = cfg.get("settings", {})
        if "open_hour" in biz:
            always_open = st.checkbox(
                "Online shop / open 24 hours (no opening-hours check)", value=bool(biz.get("always_open")),
                help=f"Off: sales outside {biz['open_hour']}:00-{biz['close_hour']}:59 break rule SAL-01. "
                     "Turn on for a business without opening hours, e.g. an online shop.")
            run_settings["always_open"] = always_open
        use_past = False
        if not DEMO_MODE:
            use_past = st.checkbox(
                "Use my decisions from earlier analyses", value=True,
                help="Alerts similar to the ones you confirmed before move up the list. "
                     "This only changes the order: no alert is added or removed.")

    if st.button("Run analysis", type="primary", use_container_width=True):
        with st.spinner("Analysing your data..."):
            results, report = run_analysis(domain, df, mapping, rates, train_fraction,
                                           compare=["lof", "random_forest"] if compare else [],
                                           settings=run_settings)
        problems = [(s, m) for s, m in report if s != "info"]
        for severity, msg in problems:
            (st.error if severity == "error" else st.warning)(msg)
        if results is None:
            st.error("The analysis stopped. Fix the problem above (usually a column that is not matched).")
            st.stop()
        settings = json.dumps({"mapping": mapping, "alert_rates": rates, "train_fraction": train_fraction,
                               "use_past_decisions": use_past, **run_settings})
        run_id = save_run(domain, dataset_name, results, settings)
        save_profile(domain, df.columns, mapping)
        st.session_state["last_run"] = run_id
        remembered = {}
        if use_past:
            scores, status = learn(run_id)
            remembered = {lvl: msg for lvl, msg in status.items() if msg.startswith("learned")}
        st.session_state["remembered"] = remembered
        st.session_state["just_ran"] = {name: {"records": len(r["frame"]),
                                               **r["frame"].loc[r["frame"]["is_alert"], "risk_category"]
                                               .value_counts().to_dict()} for name, r in results.items()}
        # Kept for the next page load: st.rerun() clears everything shown so far.
        st.session_state["run_warnings"] = [msg for _, msg in problems]
        st.rerun()

    if st.session_state.get("just_ran") and st.session_state.get("last_run"):
        st.success(f"Analysis #{st.session_state['last_run']} is ready.")
        for msg in st.session_state.get("run_warnings", []):
            st.warning(msg)
        for lvl, msg in st.session_state.get("remembered", {}).items():
            st.info(f"{level_name(lvl)}: the order of the alerts was {msg}.")
        cols = st.columns(len(st.session_state["just_ran"]))
        for col, (lvl, res) in zip(cols, st.session_state["just_ran"].items()):
            with col:
                n_alerts = sum(v for k, v in res.items() if k != "records")
                badges = "".join(f"{ui.badge(c)} {int(res.get(c, 0))}<br>" for c in CATEGORY_ORDER if res.get(c))
                ui.card(level_name(lvl), f"<b>{n_alerts:,}</b> alerts in {res['records']:,} records"
                                         f"<div style='margin-top:.5rem;line-height:2'>{badges}</div>", accent=True)
        if st.button("Open the overview  →", type="primary"):
            st.session_state.pop("just_ran", None)
            st.switch_page(PAGES["overview"])


# =====================================================================
# PAGE: Alerts
# =====================================================================
def page_alerts():
    need_run()
    alerts = query("SELECT * FROM alerts WHERE run_id=?", (selected_run,))
    ui.header("Alerts", "Start at the top: the list is sorted from the most to the least urgent. Open an alert "
                        "to see why it was flagged, then record your decision.", eyebrow=run_eyebrow())
    if alerts.empty:
        ui.card("No alerts", "Nothing in this analysis stood out.")
        return

    search = st.text_input("Search", placeholder="Search by employee, account, record or location, e.g. EMP014",
                           label_visibility="collapsed")
    f = st.columns(4)
    level = f[0].multiselect("Area", sorted(alerts["level"].unique()), format_func=level_name)
    cats = f[1].multiselect("Category", CATEGORY_ORDER)
    conf = f[2].multiselect("Confidence", ["High", "Medium", "Low"])
    status = f[3].multiselect("Review status", REVIEW_STATUSES)
    view = alerts
    if search.strip():
        q = search.strip().lower()
        hay = (view["record_id"].astype(str) + " " + view["employee_id"].astype(str) + " "
               + view["location"].astype(str)).str.lower()
        view = view[hay.str.contains(q, regex=False)]
    for col, chosen in (("level", level), ("category", cats), ("confidence", conf), ("review_status", status)):
        if chosen:
            view = view[view[col].isin(chosen)]

    # --- learning from the reviewer's own decisions -----------------------
    n_conf = int((alerts["review_status"] == "Confirmed fraud").sum())
    n_false = int((alerts["review_status"] == "False alarm").sum())
    learned = alerts["learned_score"].notna().any() if "learned_score" in alerts else False
    lc = st.columns([3, 2])
    with lc[0]:
        ui.card("Learn from your decisions",
                f"You have confirmed <b>{n_conf}</b> and rejected <b>{n_false}</b> alerts. RiskLens can use these "
                f"decisions, and those from earlier analyses, to move similar alerts up the list (at least {MIN_EACH_CLASS} of each per area).")
    with lc[1]:
        st.write("")
        if st.button("Learn from my reviews", use_container_width=True, type="primary"):
            run_settings = json.loads(current_run()["settings"] or "{}")
            _, status = learn(selected_run, run_settings.get("use_past_decisions", True))
            st.session_state["learn_status"] = status
            st.rerun()
        order = st.radio("Order", ["Risk order", "Learned from my reviews"], horizontal=True,
                         label_visibility="collapsed", index=1 if learned else 0, disabled=not learned)
    for lvl, msg in st.session_state.pop("learn_status", {}).items():
        (st.success if msg.startswith("learned") else st.info)(f"{level_name(lvl)}: {msg}")
    if order.startswith("Learned") and learned:
        view = view.assign(_learn=view["learned_score"].fillna(view["rank_pct"]).fillna(0))
        view = view.sort_values(["_learn", "rank_score"], ascending=False).drop(columns="_learn")
    elif view["rank_score"].notna().any():
        view = view.sort_values(["rank_score", "risk_score"], ascending=False)
    else:   # analysis saved by an older version, without the rank score
        view = (view.assign(_cat=view["category"].map({c: i for i, c in enumerate(CATEGORY_ORDER)}))
                .sort_values(["_cat", "risk_score"], ascending=[True, False]).drop(columns="_cat"))

    table = view.assign(area=view["level"].map(level_name))[
        ["alert_id", "category", "confidence", "risk_score", "record_id", "employee_id", "location",
         "timestamp", "area", "review_status"]]
    st.caption(f"{len(view):,} alerts")
    st.dataframe(
        table, hide_index=True, height=330, use_container_width=True,
        column_config={
            "alert_id": st.column_config.NumberColumn("#", width="small"),
            "category": st.column_config.TextColumn("Category"),
            "confidence": st.column_config.TextColumn("Confidence", width="small"),
            "risk_score": st.column_config.ProgressColumn("Risk", min_value=0, max_value=1, format="%.2f"),
            "record_id": "Record", "employee_id": "Person / account", "location": "Location",
            "timestamp": "Date", "area": "Area", "review_status": "Review",
        })
    st.download_button("Download this list (CSV)", view.drop(columns=["features"], errors="ignore")
                       .to_csv(index=False)
                       .encode("utf-8-sig"), file_name=f"risklens_alerts_{selected_run}.csv", mime="text/csv")
    if view.empty:
        return

    st.write("")
    indexed = view.set_index("alert_id")
    alert_id = st.selectbox("Open an alert", view["alert_id"],
                            format_func=lambda a: f"#{a} · {indexed.loc[a, 'category']} · {indexed.loc[a, 'record_id']}")
    a = indexed.loc[alert_id]

    left, right = st.columns([3, 2], gap="large")
    with left:
        ui.html(f"""<div class="rl-card"><div style="margin-bottom:.4rem">{ui.badge(a['category'])}
            {ui.badge(a['review_status'], ui.STATUS_STYLE)}</div>
            <div class="rl-title" style="font-size:1.55rem">{escape(str(a['record_id']))}</div>
            <div>{''.join(f'<span class="rl-chip">{escape(str(v))}</span>' for v in
                          (level_name(a['level']), a['location'], a['employee_id'], a['timestamp'])
                          if str(v) not in ('', 'nan', 'None'))}</div></div>""")
        st.markdown("#### Why it was flagged")
        ui.reasons(a["explanation"])
        if a["top_indicators"]:
            st.caption("Main factors compared with normal history: " + str(a["top_indicators"]))
        st.caption("These reasons show why the record is unusual. They do not prove fraud.")
    with right:
        ui.html(f"""<div class="rl-card rl-card-accent">
            <div class="rl-kpi-label">Risk score</div>
            <div class="rl-kpi-value">{a['risk_score']:.0%}</div>
            <div class="rl-kpi-note">more unusual than {a['risk_score']:.1%} of normal records</div>
            <div class="rl-meter"><div style="width:{a['risk_score'] * 100:.0f}%"></div></div>
            <div style="margin-top:1rem" class="rl-kpi-label">Confidence</div>
            <div style="margin-top:.35rem">{ui.badge(a['confidence'], ui.CONFIDENCE_STYLE)}</div>
            <div class="rl-kpi-note">How strongly the independent checks agree (models and rules).</div>
            </div>""")
        st.write("")
        st.markdown("#### Your decision")
        note = st.text_area("Note", value=a["review_note"] or "", placeholder="What did you check? (optional)",
                            label_visibility="collapsed", key=f"note_{alert_id}")
        b = [st.container() for _ in range(3)]   # one below the other, so the full text always fits
        decision = None
        if b[0].button("Confirm fraud", key=f"cf_{alert_id}", use_container_width=True):
            decision = "Confirmed fraud"
        if b[1].button("False alarm", key=f"fa_{alert_id}", use_container_width=True):
            decision = "False alarm"
        if b[2].button("Investigate", key=f"in_{alert_id}", use_container_width=True):
            decision = "Under investigation"
        if decision:
            update_review(alert_id, decision, note)
            st.toast(f"Saved: {decision}")
            st.rerun()
        with st.expander("Record details"):
            try:
                details = json.loads(a["details"])
                st.dataframe(pd.DataFrame(details.items(), columns=["Field", "Value"]), hide_index=True,
                             use_container_width=True)
            except Exception:
                st.write(a["details"])


# =====================================================================
# PAGE: Evaluation
# =====================================================================
def page_evaluation():
    need_run()
    ev = query("SELECT * FROM evaluation WHERE run_id=?", (selected_run,))
    by_type = query("SELECT * FROM evaluation_by_type WHERE run_id=?", (selected_run,))
    alerts = query("SELECT review_status FROM alerts WHERE run_id=?", (selected_run,))
    ui.header("Evaluation", "Each method is tested separately on the later part of the data, which it did not "
                            "see while learning what is normal.", eyebrow=run_eyebrow())

    with st.expander("What do these numbers mean?"):
        st.markdown(
            "- **Found** (recall): of the real cases, how many the method caught.\n"
            "- **Correct alerts** (precision): of the method's alerts, how many were real cases.\n"
            "- **Top-k correct** (precision@k): if you only check as many alerts as there are real cases, "
            "how many of them are real. The fairest number when fraud is rare.\n"
            "- **Ranking quality** (PR-AUC, 0 to 1): how well the method puts real cases above normal ones.")

    if ev.empty:
        ui.card("No automatic evaluation for this file",
                "The file has no known answers (labels), just like real business data. Accuracy can only be "
                "measured from your review decisions below.", accent=True)
    else:
        for lvl, g in ev.groupby("level"):
            st.markdown(f"### {level_name(lvl)}")
            n_true = int(g["true_anomalies"].iloc[0])
            n_test = int(g["test_records"].iloc[0])
            st.caption(f"{n_true} known cases among {n_test:,} unseen records")
            best = g.loc[g["PR_AUC"].fillna(-1).idxmax(), "method"]
            g = pd.concat([g[g["method"].str.startswith("FINAL")], g[~g["method"].str.startswith("FINAL")]])
            cols = st.columns(len(g))
            for col, r in zip(cols, g.itertuples()):
                name = "RiskLens (combined)" if r.method.startswith("FINAL") else r.method
                star = " ★ best ranking" if r.method == best else ""
                with col:
                    ui.html(f"""<div class="rl-card {'rl-card-accent' if r.method.startswith('FINAL') else ''}
                        {'rl-best' if r.method == best else ''}">
                        <div class="rl-card-title">{escape(name)}<span style="color:#6E2639;font-size:.78rem">{star}</span></div>
                        <div class="rl-metric-row">
                          <div class="rl-metric"><div class="rl-metric-v">{pct(r.recall)}</div><div class="rl-metric-l">Found</div></div>
                          <div class="rl-metric"><div class="rl-metric-v">{pct(r.precision)}</div><div class="rl-metric-l">Correct alerts</div></div>
                        </div>
                        <div class="rl-metric-row">
                          <div class="rl-metric"><div class="rl-metric-v">{pct(r.precision_at_k)}</div><div class="rl-metric-l">Top-k correct</div></div>
                          <div class="rl-metric"><div class="rl-metric-v">{'–' if pd.isna(r.PR_AUC) else f'{r.PR_AUC:.2f}'}</div><div class="rl-metric-l">Ranking</div></div>
                        </div>
                        <div class="rl-note">{int(r.alerts)} alerts · {escape(r.role)}</div></div>""")
            types = by_type[by_type["level"] == lvl]
            if len(types):
                chips = "".join(f'<span class="rl-chip"><b>{escape(str(t.label_type))}</b> · '
                                f'{int(t.detected)}/{int(t.cases)} found</span>' for t in types.itertuples())
                st.write("")
                ui.card("Known case types found by RiskLens", chips)
            with st.expander("Show as a table"):
                st.dataframe(g.drop(columns=["run_id", "level"]), hide_index=True, use_container_width=True)
            st.write("")

    curve = query("SELECT * FROM learning_curve WHERE run_id=?", (selected_run,))
    if len(curve):
        st.markdown("### How RiskLens improves with reviews")
        st.caption("A simulated reviewer checks the top alerts 25 at a time. After each batch, RiskLens learns "
                   "from all decisions so far and re-orders the rest. Compared with reviewing in the original "
                   "order, how many real cases are found after the same number of reviews?")
        levels = list(curve["level"].unique())
        cols = st.columns(min(3, len(levels)))
        for i, lvl in enumerate(levels):
            g = curve[curve["level"] == lvl].set_index("reviews")
            total = int(g["total_real"].iloc[0])
            points = [n for n in (50, 100, 200, 300) if n in g.index]
            rows = []
            for n in points:
                w, wo = int(g.at[n, "found_with_learning"]), int(g.at[n, "found_without_learning"])
                diff = w - wo
                tag = (f"<b style='color:#4A6136'>+{diff}</b>" if diff > 0 else
                       f"<b style='color:#A33A2C'>{diff}</b>" if diff < 0 else "same")
                rows.append((f"After {n} reviews", f"{w} vs {wo} · {tag}", w / max(total, 1)))
            with cols[i % len(cols)]:
                ui.card(level_name(lvl), ui.list_rows(rows) +
                        f'<div class="rl-note">{total} real cases · with learning vs without</div>')
        st.write("")

    st.markdown("### From your reviews")
    reviewed = alerts[alerts["review_status"].isin(["Confirmed fraud", "False alarm"])]
    if reviewed.empty:
        ui.card("", "No alerts reviewed yet. Confirm or reject alerts on the <b>Alerts</b> page and the "
                    "real-world accuracy appears here.")
    else:
        c = st.columns(3)
        with c[0]:
            ui.kpi("Reviewed alerts", len(reviewed))
        with c[1]:
            ui.kpi("Confirmed fraud", int((reviewed["review_status"] == "Confirmed fraud").sum()))
        with c[2]:
            ui.kpi("Correct alerts (by reviewers)", pct((reviewed["review_status"] == "Confirmed fraud").mean()),
                   accent=True)


# =====================================================================
# PAGE: Rules
# =====================================================================
def page_rules():
    ui.header("Rules", "Business rules catch clear policy breaches. Change them here without touching any "
                       "code; changes apply to the next analysis.", eyebrow="Configuration")
    domain = st.selectbox("Business area", list(domain_titles), format_func=domain_titles.get)
    cfg = load_config(domain)
    rules = cfg.get("rules", [])
    cols = st.columns(2)
    for i, r in enumerate(rules):
        kind = "Policy violation" if r.get("category") == "policy_violation" else "Risk indicator"
        style = ("#B5651D", "#F8E8D5") if kind == "Policy violation" else ("#8A7419", "#F3EDCF")
        off = "" if r.get("enabled", True) else ui.badge("Disabled", {"Disabled": ("#7A6E5E", "#EDE5D6")})
        with cols[i % 2]:
            ui.card(f"{escape(r.get('id', ''))} · {escape(r.get('name', ''))}",
                    f"{ui.badge(kind, {kind: style})}{ui.badge(str(r.get('severity', '')).capitalize(), {'High': ('#9E3D0B', '#FFD3B3'), 'Medium': ('#8A7419', '#F3EDCF'), 'Low': ('#7A6E5E', '#EDE5D6')})}{off}"
                    f"<div style='margin-top:.55rem'>Applies to: {escape(level_name(r.get('level', '')))}</div>"
                    f"<div style='margin-top:.35rem'><code>{escape(str(r.get('when', '')))}</code></div>")
            st.write("")

    with st.expander("Edit the rules"):
        st.caption("Each rule: id, name, level, when (a condition on column names, for example "
                   "discount_rate > 0.50 and total_qty >= 3; no functions), category (policy_violation or "
                   "risk_indicator), severity (low / medium / high), explain (the sentence shown to the user). "
                   "Add enabled: false to switch a rule off.")
        text = st.text_area("Rules (YAML)", yaml.safe_dump(rules, sort_keys=False, allow_unicode=True),
                            height=420, key=f"rules_{domain}", label_visibility="collapsed")
        if st.button("Check and save", type="primary"):
            try:
                new_rules = yaml.safe_load(text) or []
                if not isinstance(new_rules, list):
                    raise ValueError("The rules must be a list (each rule starts with '- id:').")
                problems = validate_rules(new_rules, cached_rule_columns(domain))
            except Exception as exc:
                problems = [f"YAML error: {exc}"]
            if problems:
                for p in problems:
                    st.error(p)
            else:
                save_rules(domain, new_rules)
                st.success(f"Saved {len(new_rules)} rules. Run the analysis again to apply them.")

    if selected_run is not None:
        with st.expander("Manage saved analyses"):
            st.caption(f"Delete analysis #{selected_run} and all its alerts and reviews.")
            if st.button(f"Delete analysis #{selected_run}"):
                delete_run(selected_run)
                st.session_state.pop("last_run", None)
                st.rerun()


# =====================================================================
# PAGE: How it works
# =====================================================================
def page_how():
    ui.header("How RiskLens works", "From a raw file to a short, explained list of records worth checking.",
              eyebrow="About")
    steps = [
        ("Read any file", "RiskLens recognises the columns from their names and their values, so files from "
                          "different systems work, in English or Arabic, as CSV or Excel."),
        ("Learn what is normal", "It compares every record with its context: the same store, the same day, the "
                                 "same employee, the same supplier. Only what is higher than normal counts."),
        ("Check three ways", "Business rules find clear policy breaches. A statistical method finds extreme "
                             "values. Isolation Forest, a machine-learning method, finds unusual combinations "
                             "and patterns that break no rule."),
        ("Explain and let people decide", "Each alert says why it was flagged. A reviewer confirms or rejects it; "
                                          "RiskLens never calls anything fraud on its own."),
    ]
    cols = st.columns(4)
    for i, (col, (title, text)) in enumerate(zip(cols, steps), start=1):
        with col:
            ui.card(f'<span class="rl-step-num" style="display:inline-flex;margin-bottom:.6rem">{i}</span><br>'
                    f"{title}", text)
    st.write("")
    st.markdown("### What the alert categories mean")
    c = st.columns(3)
    texts = {
        "High risk": "A rule is broken and the models agree, or all models strongly agree. Check these first.",
        "Policy violation": "A written business rule is broken, for example an order above the approval limit "
                            "without approval.",
        "Statistical anomaly": "Unusual compared with normal history, but no rule is broken. Often harmless, "
                               "sometimes a hidden pattern.",
    }
    for col, (cat, text) in zip(c, texts.items()):
        with col:
            ui.card(ui.badge(cat), text)
    st.write("")
    st.markdown("### Confidence")
    ui.card("", "Each check that finds the record unusual adds evidence: a model that ranks it in the top 1% of "
                "normal history adds one point, in the top 0.1% two points; a broken rule adds one point, a "
                "policy violation two. <b>3 or more points = High · 2 = Medium · 1 = Low.</b>")


# =====================================================================
# Navigation
# =====================================================================
PAGES = {
    "overview": st.Page(page_overview, title="Overview", icon=":material/space_dashboard:", default=True),
    "new": st.Page(page_new_analysis, title="New analysis", icon=":material/upload_file:", url_path="new"),
    "alerts": st.Page(page_alerts, title="Alerts", icon=":material/notifications_active:", url_path="alerts"),
    "evaluation": st.Page(page_evaluation, title="Evaluation", icon=":material/fact_check:", url_path="evaluation"),
    "rules": st.Page(page_rules, title="Rules", icon=":material/rule:", url_path="rules"),
    "how": st.Page(page_how, title="How it works", icon=":material/help:", url_path="how"),
}
if DEMO_MODE:
    ui.demo_notice("<b>Demo only:</b> this online version is shared by all visitors. "
                   "Do not upload real company data.")
st.navigation({"Work": [PAGES["overview"], PAGES["new"], PAGES["alerts"]],
               "Insight": [PAGES["evaluation"], PAGES["rules"], PAGES["how"]]}).run()
