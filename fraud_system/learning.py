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
                       using the decisions people actually saved, in this
                       analysis and in earlier ones of the same business area.
"""
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

SEED = 42
DECISIONS = ["Confirmed fraud", "False alarm"]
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


def _indicators(alerts, names=None):
    """Stored indicator values of the alerts as a table (one row per alert)."""
    feats = pd.DataFrame([json.loads(f) if isinstance(f, str) and f else {} for f in alerts["features"]],
                         index=alerts.index)
    if names is not None:
        feats = feats.reindex(columns=names)
    return feats.fillna(0)


def learn_from_reviews(alerts, past=None):
    """Re-order the alerts of one analysis from the decisions people saved.

    `alerts` are the alerts of this analysis. `past` (optional) are reviewed
    alerts of earlier analyses of the same business area, see
    storage.past_decisions(). The result only changes the ORDER: no alert is
    added or removed. Returns {alert_id: learned score} and a status per level."""
    scores, status = {}, {}
    for level, g in alerts.groupby("level"):
        feats = _indicators(g)
        if feats.empty or feats.shape[1] == 0 or g["rank_pct"].isna().any():
            status[level] = "made with an older version (run the analysis again)"
            continue
        names = list(feats.columns)
        reviewed = g[g["review_status"].isin(DECISIONS)]
        n_past = 0
        if past is not None and len(past):
            earlier = past[past["level"] == level]
            # a record that was reviewed again in this analysis counts once
            earlier = earlier[~earlier["record_id"].isin(reviewed["record_id"])]
            n_past = len(earlier)
            reviewed = pd.concat([reviewed, earlier], ignore_index=True) if n_past else reviewed
        y = (reviewed["review_status"] == "Confirmed fraud").astype(int).to_numpy()
        n_pos, n_neg = int(y.sum()), int((y == 0).sum())
        if n_pos < MIN_EACH_CLASS or n_neg < MIN_EACH_CLASS:
            status[level] = (f"needs at least {MIN_EACH_CLASS} confirmed and {MIN_EACH_CLASS} rejected alerts "
                             f"(now {n_pos} and {n_neg})")
            continue
        X_train = _indicators(reviewed, names).assign(_risk=reviewed["rank_score"].to_numpy())
        X_all = feats.assign(_risk=g["rank_score"].to_numpy())
        model = _model().fit(X_train, y)
        score = g["rank_pct"].to_numpy() + LIFT * model.predict_proba(X_all)[:, 1]
        scores.update(dict(zip(g["alert_id"], score)))
        status[level] = f"learned from {n_pos} confirmed and {n_neg} rejected alerts"
        if n_past:
            status[level] += f" ({n_past} from earlier analyses)"
    return scores, status
