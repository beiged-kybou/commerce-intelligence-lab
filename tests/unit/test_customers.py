"""Scores, segments and clusters."""

import numpy as np
import pandas as pd

from intel_lab.analysis.clusters import find_clusters
from intel_lab.analysis.rfm import assign_segments, score


def _two_groups() -> pd.DataFrame:
    """Fifty regulars and fifty people who bought once, long ago."""
    random = np.random.default_rng(1)
    return pd.DataFrame(
        {
            "recency_days": np.r_[random.integers(1, 20, 50), random.integers(300, 400, 50)],
            "orders": np.r_[random.integers(10, 20, 50), np.ones(50)],
            "spend": np.r_[random.uniform(900, 1100, 50), random.uniform(10, 20, 50)],
        }
    )


def test_equal_values_get_equal_scores() -> None:
    assert score(pd.Series([1, 1, 1, 1, 9])).tolist() == [3, 3, 3, 3, 5]


def test_segments_separate_regulars_from_lost_customers() -> None:
    names = assign_segments(_two_groups())
    assert "Long gone" not in set(names[:50])
    assert "Best customers" not in set(names[50:])


def test_one_order_is_never_frequent() -> None:
    customers = pd.DataFrame({"recency_days": [1, 2, 3, 4], "orders": [1, 1, 1, 1]})
    assert not {"Best customers", "Steady buyers"} & set(assign_segments(customers))


def test_clustering_finds_the_two_groups_every_time() -> None:
    report = find_clusters(_two_groups())
    assert report is not None and report.chosen == 2
    assert [cluster.customers for cluster in report.clusters] == [50, 50]
    assert report == find_clusters(_two_groups())


def test_few_customers_are_not_clustered() -> None:
    assert find_clusters(_two_groups().head(10)) is None
