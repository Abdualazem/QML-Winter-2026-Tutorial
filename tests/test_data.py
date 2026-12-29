import numpy as np
import pytest
from qmlhep.data import load_hep, FEATURES_PAPER


def test_load_hep_shapes():
    X, y = load_hep(500)
    assert X.shape == (500, len(FEATURES_PAPER))
    assert 0.45 <= y.mean() <= 0.55


def test_load_hep_range():
    X, _ = load_hep(1000, features=["p_yy", "e_yy"])
    assert X.min() >= 0 and X.max() <= np.pi + 1e-9 and X.shape[1] == 2


def test_load_hep_reproducible():
    a, _ = load_hep(100, seed=3); b, _ = load_hep(100, seed=3); c, _ = load_hep(100, seed=4)
    assert np.allclose(a, b) and not np.allclose(a, c)


def test_load_hep_too_many():
    with pytest.raises(ValueError):
        load_hep(10**6)
