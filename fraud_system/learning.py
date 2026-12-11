"""
Learning from reviewer decisions.

RiskLens starts without any labelled fraud: it ranks records with rules and
unsupervised detectors. Every time a reviewer confirms an alert as fraud or
marks it as a false alarm, that decision is a labelled example. Once there
are a few of each, a supervised model (Random Forest) is trained on them and
used to re-rank the records nobody has reviewed yet.

Two uses:
  simulate_learning()  proves the idea on data with known answers: a simulated
                       reviewer checks the top alerts in batches; after each
                       batch the model learns from all decisions so far.
                       Compared with reviewing in the original order.
  learn_from_reviews() the real thing in the app: re-ranks unreviewed alerts
                       using the decisions people actually saved.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

SEED = 42
MIN_EACH_CLASS = 3        # minimum confirmed AND rejected examples before learning


def _model():
    return RandomForestClassifier(n_estimators=200, class_weight="balanced", min_samples_leaf=1,
                                  random_state=SEED, n_jobs=-1)


def _pct(s):
    return pd.Series(s).rank(pct=True).to_numpy()


LIFT = 0.05   # how far reviewer learning can move a record up the list


def blended_score(X_train, y_train, X_all, base_score):
    """Original risk ranking (percentile) + a SMALL lift for records that look
    like confirmed fraud.

    Why only a small lift: when the supervised model was allowed to dominate,
    it learned the first fraud type reviewers happened to confirm and pushed
    other types down (on employee behaviour it found 29 instead of 60 real
    cases after 200 reviews). A small lift re-orders records the detectors
    already rank similarly, so reviews refine the ranking without hiding
    fraud types nobody has confirmed yet."""
    model = _model().fit(X_train, y_train)
    prob = model.predict_proba(X_all)[:, 1]
    return _pct(base_score) + LIFT * prob, model


def simulate_learning(frame, features, batch=25, max_reviews=200):
    """Simulated reviewer on one analysis level with known labels.

    Returns one row per batch: reviews so far, real cases found with and
    without learning, and how many of the NEXT batch were real cases."""
    y = frame["label"].astype(int).to_numpy()
    if y.sum() < 2:
        return pd.DataFrame()
    X = frame[features].astype(float).replace([np.inf, -np.inf], np.nan).fillna(0)
    X = X.assign(_risk=frame["rank_score"].to_numpy())
    base = frame["rank_score"].to_numpy()
    n = len(frame)
    max_reviews = min(max_reviews, n)

    baseline_order = np.argsort(-base, kind="stable")
    reviewed = np.zeros(n, dtype=bool)
    score = base.copy()
    rows, found_learn = [], 0
    for start in range(0, max_reviews, batch):
        candidates = np.where(~reviewed)[0]
        pick = candidates[np.argsort(-score[candidates], kind="stable")][:batch]
        reviewed[pick] = True
        hits_learn = int(y[pick].sum())
        found_learn += hits_learn
        base_pick = baseline_order[start:start + batch]
        rows.append({
            "reviews": int(reviewed.sum()),
            "batch_real_with_learning": hits_learn,
            "batch_real_without_learning": int(y[base_pick].sum()),
            "batch_size": len(pick),
            "found_with_learning": found_learn,
            "found_without_learning": int(y[baseline_order[:reviewed.sum()]].sum()),
            "total_real": int(y.sum()),
        })
        labels = y[reviewed]
        if labels.sum() >= MIN_EACH_CLASS and (labels == 0).sum() >= MIN_EACH_CLASS:
            score, _ = blended_score(X[reviewed], labels, X, base)
        if (~reviewed).sum() == 0:
            break
    return pd.DataFrame(rows)


def learn_from_reviews(alerts):
    """Re-rank unreviewed alerts of each level from the decisions saved so far.

    `alerts` needs: level, review_status, risk_score and a `features` JSON
    column. Returns {alert_id: learned score 0..1} and a short status per level."""
    import json
    scores, status = {}, {}
    for level, g in alerts.groupby("level"):
        feats = pd.DataFrame([json.loads(f) if isinstance(f, str) and f else {} for f in g["features"]],
                             index=g.index).fillna(0)
        if feats.empty or feats.shape[1] == 0:
            status[level] = "no stored indicators (run the analysis again)"
            continue
        feats["_risk"] = g["risk_score"].to_numpy()
        decided = g["review_status"].isin(["Confirmed fraud", "False alarm"])
        y = (g.loc[decided, "review_status"] == "Confirmed fraud").astype(int)
        n_pos, n_neg = int(y.sum()), int((y == 0).sum())
        if n_pos < MIN_EACH_CLASS or n_neg < MIN_EACH_CLASS:
            status[level] = (f"needs at least {MIN_EACH_CLASS} confirmed and {MIN_EACH_CLASS} rejected alerts "
                             f"(now {n_pos} and {n_neg})")
            continue
        score, _ = blended_score(feats[decided], y, feats, g["risk_score"].to_numpy())
        scores.update(dict(zip(g["alert_id"], score)))
        status[level] = f"learned from {n_pos} confirmed and {n_neg} rejected alerts"
    return scores, status
