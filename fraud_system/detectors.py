"""
Detection methods. Every detector has the same interface:

    det = REGISTRY["isolation_forest"]()
    det.fit(X_train, y_train=None)
    scores = det.score(X)          # higher = more suspicious

New methods are added by writing a class and registering it below; the
pipeline and the app pick it up from the domain config.
"""
import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import RobustScaler

SEED = 42


class IsolationForestDetector:
    name = "Isolation Forest"
    family = "unsupervised"

    def fit(self, X, y=None):
        self.model = IsolationForest(n_estimators=300, max_samples=256, random_state=SEED, n_jobs=-1)
        self.model.fit(X)
        return self

    def score(self, X):
        return -self.model.score_samples(X)


class RobustZDetector:
    """Statistical method: how many robust standard deviations (MAD) a record
    is above the median, on its most extreme feature."""
    name = "Robust z-score"
    family = "statistical"

    def fit(self, X, y=None):
        self.median = X.median()
        spread = 1.4826 * (X - self.median).abs().median()
        self.spread = spread.where(spread > 0, X.std()).replace(0, np.nan)
        return self

    def feature_z(self, X):
        return ((X - self.median) / self.spread).fillna(0)

    def score(self, X):
        return self.feature_z(X).abs().max(axis=1).to_numpy()


class LOFDetector:
    """Local Outlier Factor: density-based unsupervised method (for comparison)."""
    name = "Local Outlier Factor"
    family = "unsupervised"

    def fit(self, X, y=None):
        self.scaler = RobustScaler().fit(X)
        sample = X.sample(min(len(X), 20000), random_state=SEED)
        self.model = LocalOutlierFactor(n_neighbors=35, novelty=True)
        self.model.fit(self.scaler.transform(sample))
        return self

    def score(self, X):
        return -self.model.score_samples(self.scaler.transform(X))


class RandomForestDetector:
    """Supervised method: only usable when labelled examples exist. Learns
    known fraud patterns; cannot be expected to find unseen types."""
    name = "Random Forest (supervised)"
    family = "supervised"

    def fit(self, X, y=None):
        if y is None or y.sum() == 0:
            raise ValueError("Random Forest needs labelled training data.")
        self.model = RandomForestClassifier(n_estimators=300, class_weight="balanced_subsample",
                                            min_samples_leaf=2, random_state=SEED, n_jobs=-1)
        self.model.fit(X, y)
        return self

    def score(self, X):
        return self.model.predict_proba(X)[:, 1]


REGISTRY = {
    "isolation_forest": IsolationForestDetector,
    "robust_z": RobustZDetector,
    "lof": LOFDetector,
    "random_forest": RandomForestDetector,
}
