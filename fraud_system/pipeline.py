"""
End-to-end analysis: mapping -> features -> detectors + rules -> risk
categories, confidence, explanations -> evaluation.

Risk categories (the system never calls a record "fraud" by itself):
  Normal               - nothing unusual
  Statistical anomaly  - unusual according to the models, no rule broken
  Policy violation     - breaks a configured business rule
  High risk            - a rule is broken AND the models agree, or all models agree
  Confirmed fraud / False alarm - only set by a human reviewer in the app

Confidence = how strongly independent signals agree. Each detector gives
1 point when the record is in its top 1% of normal history and 2 points when
it is in its top 0.1%; a broken rule gives 1 point (2 for a policy violation).
  3+ points -> High, 2 -> Medium, 1 -> Low.
Levels without rules can therefore still reach High when the detectors
strongly agree.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.metrics import average_precision_score, roc_auc_score

from .detectors import REGISTRY
from .learning import simulate_learning
from .domains import DOMAINS
from .rules import evaluate_rules, rule_messages
from .schema import apply_mapping, auto_map

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"


def load_config(domain):
    with open(CONFIG_DIR / f"{domain}.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def save_rules(domain, rules):
    """Replace only the `rules:` section (the last section of the file), so
    all comments and settings above it are kept."""
    path = CONFIG_DIR / f"{domain}.yaml"
    text = path.read_text(encoding="utf-8")
    start = text.find("\nrules:")
    head = text if start < 0 else text[:start + 1]
    body = yaml.safe_dump({"rules": rules}, sort_keys=False, allow_unicode=True, width=120)
    path.write_text(head + body, encoding="utf-8")


def rule_columns(domain, sample):
    """{level: column names a rule of that level can use}, found by preparing a small sample of the data.
    Optional fields that are missing from the sample are included too."""
    cfg = load_config(domain)
    canon, _ = apply_mapping(sample, auto_map(sample, cfg)[0], cfg)
    levels = DOMAINS[domain].build_levels(canon, cfg.get("settings", {}))
    extra = set(cfg["fields"]) | {"risk_score"} | {f"pct_{d}" for d in cfg.get("detectors", [])}
    return {name: set(level.frame.columns) | extra for name, level in levels.items()}


def available_domains():
    """Domains that have both a module and a config file, in registry order."""
    return {name: load_config(name)["title"] for name in DOMAINS if (CONFIG_DIR / f"{name}.yaml").exists()}


# ---------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------
def _percentile_vs_train(train_scores, scores):
    """Turn raw detector scores into 'share of normal history below this
    score' (0..1), so different detectors are comparable."""
    ref = np.sort(np.asarray(train_scores))
    return np.searchsorted(ref, np.asarray(scores), side="right") / max(1, len(ref))


def _metrics(y, score, alert_mask):
    y = y.astype(int)
    n_true = int(y.sum())
    n_alert = int(alert_mask.sum())
    tp = int((alert_mask & (y == 1)).sum())
    topk = score.nlargest(n_true).index if n_true else score.index[:0]
    two_classes = y.nunique() == 2
    return {
        "test_records": len(y), "true_anomalies": n_true, "alerts": n_alert,
        "precision": tp / n_alert if n_alert else 0.0,
        "recall": tp / n_true if n_true else 0.0,
        "precision_at_k": float(y.loc[topk].mean()) if n_true else 0.0,
        "PR_AUC": average_precision_score(y, score) if two_classes else np.nan,
        "ROC_AUC": roc_auc_score(y, score) if two_classes else np.nan,
    }


def _top_k(score, k):
    """Exactly k alerts per method, so all methods are compared with the same
    budget. Without this, a method that gives many records the SAME score
    (e.g. a probability of 1.0) would 'alert' on all of them at once.
    Ties at the cut-off are broken by record order (earlier first)."""
    return score.rank(method="first", ascending=False) <= k


def _rarity(train_values, values):
    """Share of NORMAL history (training period) below each value, 0..1.
    Comparable across indicators, unlike raw standard deviations."""
    ref = np.sort(np.asarray(train_values, dtype=float))
    return np.searchsorted(ref, np.asarray(values, dtype=float), side="left") / max(1, len(ref))


def _strength(r):
    if r >= 0.999:
        return "extremely unusual (top 0.1%)"
    if r >= 0.99:
        return "very unusual (top 1%)"
    return "unusual (top 5%)"


def _explain(frame, alerts_idx, features, X_train, cfg, rules_by_id, max_items=3):
    """Plain-language reasons for each alert: the rules it broke, then the
    indicators that are RAREST compared with normal history."""
    templates = cfg.get("explanations", {})
    labels = cfg.get("labels", {})
    context = cfg.get("settings", {})
    medians = X_train.median()
    rar = pd.DataFrame({f: _rarity(X_train[f], frame.loc[alerts_idx, f].astype(float).fillna(0))
                        for f in features}, index=alerts_idx)
    texts, indicators = {}, {}
    for idx in alerts_idx:
        row = frame.loc[idx]
        lines = rule_messages(row, rules_by_id, context)
        covered = {f for rid in row["rules_fired"] for f in rules_by_id[rid].get("covers", [])}
        above = [f for f in features if float(row[f] or 0) > medians[f] and rar.at[idx, f] >= 0.95]
        ranked = sorted(above, key=lambda f: rar.at[idx, f], reverse=True)
        for feat in [f for f in ranked if f not in covered and rar.at[idx, f] >= 0.99][:max_items]:
            values = {**context, **row.to_dict(), "label": labels.get(feat, feat), "val": row[feat]}
            try:
                text = templates.get(feat, "{label} is high ({val:.2f}).").format(**values)
            except Exception:
                text = f"{labels.get(feat, feat)}: {row[feat]}"
            lines.append(f"[Indicator] {text}")
        if not lines:
            lines.append("[Indicator] Several indicators are moderately high at the same time, "
                         "an unusual combination for this kind of record.")
        texts[idx] = "\n".join(lines)
        indicators[idx] = "; ".join(f"{labels.get(f, f)}: {_strength(rar.at[idx, f])}" for f in ranked[:max_items])
    return texts, indicators


# ---------------------------------------------------------------------
# main analysis of one level
# ---------------------------------------------------------------------
def analyse_level(level, cfg, alert_rate, detector_names, train_fraction=0.5, compare=()):
    frame = level.frame.copy().reset_index(drop=True)
    feats = level.features
    X = frame[feats].astype(float).replace([np.inf, -np.inf], np.nan).fillna(0)
    y = frame["label"].astype(int)

    # Independent test data: learn "normal" from the earlier period only.
    cutoff = frame["timestamp"].quantile(train_fraction)
    train = frame["timestamp"] <= cutoff
    test = ~train

    # --- detectors -------------------------------------------------------
    pct_cols, raw_cols = [], {}
    for name in list(detector_names) + [c for c in compare if c not in detector_names]:
        det = REGISTRY[name]()
        try:
            det.fit(X[train], y[train])
        except ValueError:
            continue  # e.g. supervised method without labels
        raw = pd.Series(det.score(X), index=frame.index)
        frame[f"pct_{name}"] = _percentile_vs_train(raw[train], raw)
        raw_cols[name] = (det.name, raw)
        if name in detector_names:
            pct_cols.append(f"pct_{name}")
    frame["risk_score"] = frame[pct_cols].mean(axis=1)

    # --- rules -----------------------------------------------------------
    rules = cfg.get("rules", [])
    rules_by_id = {r["id"]: r for r in rules}
    rule_df, rule_errors = evaluate_rules(frame, rules, level.name)
    frame = pd.concat([frame, rule_df], axis=1)
    frame["rank_score"] = frame["risk_score"] + frame["rule_points"]
    # Position of the record among ALL records of this level (1 = top of the list).
    # Learning from reviews starts from this value.
    frame["rank_pct"] = frame["rank_score"].rank(pct=True)

    # --- alerts, categories, confidence ---------------------------------
    n_alerts = max(1, int(round(len(frame) * alert_rate)))
    thr = frame["rank_score"].nlargest(n_alerts).min()
    frame["is_alert"] = (frame["rank_score"] >= thr) | frame["policy_hit"]
    # A detector "agrees" when the record is in its top 1% compared with normal
    # history. This is fixed (not tied to the alert budget), so changing the
    # budget changes HOW MANY alerts you get, not how a case is categorised.
    agree = cfg.get("detector_agreement_percentile", 0.99)
    strong = cfg.get("detector_strong_percentile", 0.999)
    det_alert = pd.DataFrame({c: frame[c] >= agree for c in pct_cols})
    det_strong = pd.DataFrame({c: frame[c] >= strong for c in pct_cols})
    any_det, all_det = det_alert.any(axis=1), det_alert.all(axis=1)
    any_rule = frame["rules_fired"].str.len() > 0
    frame["n_signals"] = (det_alert.sum(axis=1) + det_strong.sum(axis=1)
                          + any_rule.astype(int) + frame["policy_hit"].astype(int))
    frame["confidence"] = np.select([frame["n_signals"] >= 3, frame["n_signals"] == 2],
                                    ["High", "Medium"], "Low")
    frame["risk_category"] = np.select(
        [~frame["is_alert"],
         (frame["policy_hit"] & any_det) | all_det,
         frame["policy_hit"]],
        ["Normal", "High risk", "Policy violation"], "Statistical anomaly")

    # --- explanations (alerts only) --------------------------------------
    alert_idx = frame.index[frame["is_alert"]]
    texts, indicators = _explain(frame, alert_idx, feats, X[train], cfg, rules_by_id)
    frame["explanation"] = pd.Series(texts)
    frame["top_indicators"] = pd.Series(indicators)
    frame["rules_fired"] = frame["rules_fired"].map(lambda r: ", ".join(r))

    # --- evaluation on the independent test period ----------------------
    evaluation, per_type = pd.DataFrame(), pd.DataFrame()
    # Records with a known anomaly of ANOTHER level are left out of this level's scoring.
    if "exclude_eval" in frame:
        test = test & ~frame["exclude_eval"].fillna(False).astype(bool)
    if y[test].sum() > 0:
        yt = y[test]
        k = max(1, int(round(test.sum() * alert_rate)))
        rows = []
        for name, (title, raw) in raw_cols.items():
            s = raw[test]
            rows.append({"method": title, "role": "in final score" if name in detector_names else "comparison",
                         **_metrics(yt, s, _top_k(s, k))})
        rp = frame.loc[test, "rule_points"]
        rows.append({"method": "Rules only", "role": "in final score", **_metrics(yt, rp, rp > 0)})
        # The system's alerts in the test period: its top-k (same budget as every
        # other method) plus every policy violation, which is always reported.
        fs = frame.loc[test, "rank_score"]
        final_alert = _top_k(fs, k) | frame.loc[test, "policy_hit"]
        rows.append({"method": "FINAL (combined)", "role": "system output", **_metrics(yt, fs, final_alert)})
        evaluation = pd.DataFrame(rows)
        evaluation.insert(0, "level", level.name)
        frame["test_alert"] = False
        frame.loc[final_alert.index, "test_alert"] = final_alert
        pos = frame[test & (y == 1)]
        if len(pos):
            per_type = (pos.groupby("label_type")["test_alert"].agg(cases="size", detected="sum")
                        .assign(recall=lambda d: d["detected"] / d["cases"]).reset_index())
            per_type.insert(0, "level", level.name)

    # --- learning from reviewers (simulated on known labels) -------------
    learning = pd.DataFrame()
    if y.sum() >= 2:
        sim_frame = frame[~frame["exclude_eval"].fillna(False).astype(bool)] if "exclude_eval" in frame else frame
        learning = simulate_learning(sim_frame, feats, batch=25, max_reviews=300)
        if len(learning):
            learning.insert(0, "level", level.name)

    frame["period"] = np.where(train, "train", "test")
    return {"frame": frame, "evaluation": evaluation, "per_type": per_type, "learning": learning,
            "rule_errors": rule_errors, "level": level}


def run_analysis(domain, raw_df, mapping, alert_rates=None, train_fraction=0.5, compare=(), settings=None):
    cfg = load_config(domain)
    if settings:   # per-run business settings chosen in the app (e.g. always_open)
        cfg["settings"] = {**cfg.get("settings", {}), **settings}
    canon, report = apply_mapping(raw_df, mapping, cfg)
    if canon is None:
        return None, report
    try:
        levels = DOMAINS[domain].build_levels(canon, cfg.get("settings", {}))
    except Exception as exc:  # unexpected data shape: report it instead of crashing the app
        report.append(("error", f"The data could not be analysed as '{cfg['title']}': {exc}. "
                                "Check that the mapped columns contain the right kind of values."))
        return None, report
    if not levels:
        report.append(("error", "No records to analyse (for example, no rows were recognised as sales)."))
        return None, report
    rates = {**cfg.get("alert_rate", {}), **(alert_rates or {})}
    results = {}
    for name, level in levels.items():
        results[name] = analyse_level(level, cfg, rates.get(name, 0.01), cfg.get("detectors", ["isolation_forest"]),
                                      train_fraction, compare)
        for err in results[name]["rule_errors"]:
            report.append(("warning", f"Rule could not run: {err}"))
    return results, report
