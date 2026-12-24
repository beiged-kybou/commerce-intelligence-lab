"""Groups customers with K-Means, as a check on the hand-written segments."""

from itertools import combinations

import numpy as np
import pandas as pd
from pydantic import BaseModel
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

FEATURES = ["recency_days", "orders", "spend"]
CLUSTER_COUNTS = range(2, 7)
STABILITY_SEEDS = range(5)
SILHOUETTE_SAMPLE = 3000
# Fewer customers than this say little about groups.
MINIMUM_CUSTOMERS = 50


class ClusterCount(BaseModel):
    """How well the customers fall into this many groups."""

    clusters: int
    # From -1 to 1: how much closer customers are to their own group than to the next one.
    silhouette: float
    # From 0 to 1: how far runs on different halves of the customers agree.
    stability: float


class Cluster(BaseModel):
    """The typical customer of one group, as medians."""

    customers: int
    recency_days: float
    orders: float
    spend: float


class ClusterReport(BaseModel):
    """The group counts tried and the profile of the best one."""

    candidates: list[ClusterCount]
    chosen: int
    clusters: list[Cluster]


def prepare(customers: pd.DataFrame) -> np.ndarray:
    """Even out the long tails, then put all features on one scale."""
    return StandardScaler().fit_transform(np.log1p(customers[FEATURES].clip(lower=0)))


def _fit(features: np.ndarray, clusters: int, seed: int = 0) -> KMeans:
    """Run K-Means with a fixed seed."""
    return KMeans(clusters, n_init=5, random_state=seed).fit(features)


def _stability(features: np.ndarray, clusters: int) -> float:
    """Train on random halves and compare how they group everybody."""
    groupings = []
    for seed in STABILITY_SEEDS:
        half = np.random.default_rng(seed).permutation(len(features))[: len(features) // 2]
        groupings.append(_fit(features[half], clusters, seed).predict(features))
    return float(np.mean([adjusted_rand_score(a, b) for a, b in combinations(groupings, 2)]))


def _evaluate(features: np.ndarray, clusters: int) -> ClusterCount:
    """Measure one number of groups."""
    sample = min(SILHOUETTE_SAMPLE, len(features))
    labels = _fit(features, clusters).labels_
    return ClusterCount(
        clusters=clusters,
        silhouette=silhouette_score(features, labels, sample_size=sample, random_state=0),
        stability=_stability(features, clusters),
    )


def find_clusters(customers: pd.DataFrame) -> ClusterReport | None:
    """Try several group counts and profile the one that separates best."""
    if len(customers) < MINIMUM_CUSTOMERS:
        return None
    features = prepare(customers)
    candidates = [_evaluate(features, count) for count in CLUSTER_COUNTS]
    chosen = max(candidates, key=lambda candidate: candidate.silhouette).clusters
    groups = customers.groupby(_fit(features, chosen).labels_)[FEATURES]
    profiles = groups.median().assign(customers=groups.size()).sort_values("spend")
    return ClusterReport(
        candidates=candidates,
        chosen=chosen,
        clusters=[Cluster.model_validate(row) for row in profiles.to_dict("records")],
    )
