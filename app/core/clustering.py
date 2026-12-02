"""K-means clustering on the scaled R, F and M values (the required method).

Steps
1. log-transform R, F and M (they are very skewed: a few wholesalers spend
   100x the median), then scale them to mean 0 / standard deviation 1;
2. try k = 1..10 and record the inertia (elbow method) and silhouette score;
3. fit the chosen k, name each cluster from its typical customer;
4. compare the clusters with the rule-based RFM segments;
5. check stability: train on 80% of customers, assign the unseen 20%.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from .config import SEGMENT_ACTION, SEGMENTS

FEATURES = ["Recency", "Frequency", "Monetary"]
RANDOM_STATE = 42


def prepare_features(rfm: pd.DataFrame) -> tuple[np.ndarray, StandardScaler]:
    """log(1 + x) to reduce skew, then StandardScaler so each feature counts equally."""
    logged = np.log1p(rfm[FEATURES].astype(float))
    scaler = StandardScaler().fit(logged)
    return scaler.transform(logged), scaler


def elbow_table(X: np.ndarray, k_values=range(1, 11)) -> pd.DataFrame:
    """Inertia (within-cluster spread) and silhouette score for each k."""
    rows = []
    for k in k_values:
        model = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit(X)
        if k > 1:
            sil = silhouette_score(X, model.labels_, sample_size=min(4000, len(X)),
                                   random_state=RANDOM_STATE)
        else:
            sil = np.nan
        rows.append({"k": k, "Inertia": model.inertia_, "Silhouette": sil})
    return pd.DataFrame(rows)


def suggest_k(elbow: pd.DataFrame) -> int:
    """Find the 'elbow': the k whose point lies farthest from the straight line
    that joins the first and the last point of the inertia curve."""
    k = elbow["k"].to_numpy(dtype=float)
    inertia = elbow["Inertia"].to_numpy(dtype=float)
    # put both axes on a 0-1 scale so neither dominates the distance
    x = (k - k.min()) / (k.max() - k.min())
    y = (inertia - inertia.min()) / (inertia.max() - inertia.min())
    # distance of every point from the line through (x0, y0) and (x1, y1)
    x0, y0, x1, y1 = x[0], y[0], x[-1], y[-1]
    distance = np.abs((y1 - y0) * x - (x1 - x0) * y + x1 * y0 - y1 * x0) / np.hypot(y1 - y0, x1 - x0)
    return int(k[np.argmax(distance)])


def recommend_k(elbow: pd.DataFrame) -> tuple[int, int]:
    """Return (elbow k, recommended k).

    The inertia curve bends gradually, so the elbow point and the next k are
    both reasonable. Of those two we keep the one with the higher silhouette
    score (clusters that are better separated).
    """
    knee = suggest_k(elbow)
    candidates = elbow[elbow["k"].isin([knee, knee + 1])].dropna(subset=["Silhouette"])
    if candidates.empty:
        return knee, knee
    best = int(candidates.sort_values("Silhouette", ascending=False)["k"].iloc[0])
    return knee, best


def fit_kmeans(X: np.ndarray, k: int) -> KMeans:
    return KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit(X)


def order_clusters_by_value(rfm: pd.DataFrame, raw_labels: np.ndarray) -> np.ndarray:
    """K-means numbers clusters at random. Renumber them 1..k from the highest
    median spend to the lowest, so 'Cluster 1' is always the most valuable."""
    medians = pd.Series(rfm["Monetary"].to_numpy()).groupby(raw_labels).median()
    order = medians.sort_values(ascending=False).index
    mapping = {old: new for new, old in enumerate(order, start=1)}
    return np.array([mapping[label] for label in raw_labels])


def cluster_profiles(rfm: pd.DataFrame) -> pd.DataFrame:
    """Typical (median) customer of each cluster plus its size and revenue share."""
    prof = rfm.groupby("Cluster").agg(
        Customers=("Monetary", "size"),
        Recency=("Recency", "median"),
        Frequency=("Frequency", "median"),
        Monetary=("Monetary", "median"),
        Revenue=("Monetary", "sum"),
    )
    prof["CustomerShare"] = prof["Customers"] / prof["Customers"].sum()
    prof["RevenueShare"] = prof["Revenue"] / prof["Revenue"].sum()
    prof["Name"] = name_clusters(prof, rfm)
    return prof


def name_clusters(prof: pd.DataFrame, rfm: pd.DataFrame) -> list[str]:
    """Give each cluster a plain-English name from its median customer,
    compared with the median customer of the whole base."""
    r_med, m_med = rfm["Recency"].median(), rfm["Monetary"].median()
    names = []
    for _, row in prof.iterrows():
        activity = "Active" if row["Recency"] <= r_med else "Lapsed"
        if row["Monetary"] >= 4 * m_med:
            value = "VIP"
        elif row["Monetary"] >= m_med:
            value = "high-value"
        else:
            value = "low-value"
        names.append(f"{activity} {value}")
    # make duplicates unique: "Active low-value", "Active low-value (2)"
    seen: dict[str, int] = {}
    unique = []
    for name in names:
        seen[name] = seen.get(name, 0) + 1
        unique.append(name if seen[name] == 1 else f"{name} ({seen[name]})")
    return unique


def compare_with_segments(rfm: pd.DataFrame, prof: pd.DataFrame) -> dict:
    """How well do the K-means clusters agree with the rule-based segments?

    - crosstab: customers in every (cluster, segment) cell
    - each cluster is labelled with the action (Reward / Nurture / Win back /
      Let go) that most of its members get under the rules
    - agreement: share of customers whose own rule-based action equals their
      cluster's action
    - ARI (adjusted Rand index): 0 = no better than chance, 1 = identical groupings
    """
    crosstab = pd.crosstab(rfm["Cluster"], rfm["Segment"]).reindex(columns=SEGMENTS, fill_value=0)
    action_counts = pd.crosstab(rfm["Cluster"], rfm["Action"])
    cluster_action = action_counts.idxmax(axis=1)
    rfm_action_of_cluster = rfm["Cluster"].map(cluster_action)
    agree = (rfm_action_of_cluster == rfm["Action"])
    ari = adjusted_rand_score(rfm["Segment"].astype(str), rfm["Cluster"])

    # Segments split across clusters with a different action = disagreements
    disagreements = (
        rfm.assign(ClusterAction=rfm_action_of_cluster, Agree=agree)
        .loc[lambda d: ~d["Agree"]]
        .groupby(["Segment", "Cluster"], observed=True)
        .size()
        .sort_values(ascending=False)
        .rename("Customers")
        .reset_index()
    )
    disagreements["ClusterName"] = disagreements["Cluster"].map(prof["Name"])
    disagreements["ClusterAction"] = disagreements["Cluster"].map(cluster_action)
    disagreements["SegmentAction"] = disagreements["Segment"].map(SEGMENT_ACTION)
    return {
        "crosstab": crosstab,
        "cluster_action": cluster_action,
        "agreement": float(agree.mean()),
        "ari": float(ari),
        "disagreements": disagreements,
    }


def stability_check(X: np.ndarray, k: int, test_size: float = 0.2) -> dict:
    """Train/test check for an unsupervised model.

    Fit K-means on 80% of customers, assign the other 20% to the nearest
    centre, and compare with the clusters a model trained on everyone gives the
    same 20%. Cluster numbers are arbitrary, so they are matched first
    (Hungarian algorithm) before counting how many customers agree.
    """
    idx = np.arange(len(X))
    train_idx, test_idx = train_test_split(idx, test_size=test_size, random_state=RANDOM_STATE)
    model_train = fit_kmeans(X[train_idx], k)
    model_full = fit_kmeans(X, k)
    pred = model_train.predict(X[test_idx])
    ref = model_full.predict(X[test_idx])
    confusion = pd.crosstab(pred, ref).to_numpy()
    rows, cols = linear_sum_assignment(-confusion)          # best one-to-one match
    same = confusion[rows, cols].sum() / len(test_idx)
    return {
        "test_customers": int(len(test_idx)),
        "same_cluster_share": float(same),
        "ari": float(adjusted_rand_score(ref, pred)),
    }


def cluster_customers(rfm: pd.DataFrame, k: int) -> dict:
    """Fit K-means with k clusters and compare the result with the segments."""
    X, _ = prepare_features(rfm)
    model = fit_kmeans(X, k)
    out = rfm.copy()
    out["Cluster"] = order_clusters_by_value(out, model.labels_)
    prof = cluster_profiles(out)
    comparison = compare_with_segments(out, prof)
    prof["Action"] = comparison["cluster_action"].reindex(prof.index)
    return {
        "k": k,
        "rfm": out,
        "profiles": prof,
        "comparison": comparison,
        "stability": stability_check(X, k),
        "silhouette": float(silhouette_score(X, out["Cluster"], sample_size=min(4000, len(X)),
                                             random_state=RANDOM_STATE)),
    }


def run_clustering(rfm: pd.DataFrame, k: int | None = None) -> dict:
    """Full pipeline (used by tests and the notebook). k=None uses the recommended k."""
    X, _ = prepare_features(rfm)
    elbow = elbow_table(X, range(1, min(10, len(rfm) - 1) + 1))
    knee, k_recommended = recommend_k(elbow)
    result = cluster_customers(rfm, k or k_recommended)
    result.update({"elbow": elbow, "k_elbow": knee, "k_recommended": k_recommended})
    return result
