"""CEPC e+e- -> ZH -> jj γγ (signal) vs e+e- -> (Z/γ*) γγ (background) for the tutorial.

The data come from the simulation used in Fadol et al., IJMPA 39 (2024) 2450007, arXiv:2209.12788 (see data/README.md).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data" / "cepc_zh_yy.csv.gz"
FEATURES_PAPER = ["minDeltaR_y_j", "DeltaPhi_yy", "DeltaP_yy_jj", "p_yy", "e_yy", "recoM_jj"]   # the 6 used in the paper
FEATURES_ALL = FEATURES_PAPER + ["pT_y1", "pT_y2", "CosTheta_yy", "m_jj", "DeltaE_yy", "pT_yy"]

_df: pd.DataFrame | None = None


def load_frame() -> pd.DataFrame:
    """The full table (20 000 events, 12 features + label) as a DataFrame."""
    global _df
    if _df is None:
        _df = pd.read_csv(DATA)
    return _df.copy()


def load_hep(n_events: int = 2000, features: list[str] | None = None, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Balanced random sample of `n_events` events. Returns X scaled to [0, π] (min/max over the full dataset,
    so the scaling does not depend on the sample) and y ∈ {0, 1} (1 = ZH signal)."""
    features = features or FEATURES_PAPER
    df = load_frame()
    per_class = n_events // 2
    if per_class > df["label"].value_counts().min():
        raise ValueError(f"n_events={n_events} is larger than the dataset allows (max {2 * df['label'].value_counts().min()})")
    rng = np.random.default_rng(seed)
    idx = np.concatenate([rng.choice(np.flatnonzero(df["label"].values == c), per_class + (c == 1) * (n_events % 2),
                                     replace=False) for c in (0, 1)])
    rng.shuffle(idx)
    lo, hi = df[features].min().values, df[features].max().values
    X = (df[features].values[idx] - lo) / (hi - lo) * np.pi
    return X.astype(np.float64), df["label"].values[idx].astype(int)
