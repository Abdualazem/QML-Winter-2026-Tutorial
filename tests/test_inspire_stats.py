import json
import pytest
from lit_stats import inspire_stats as st


def _rec(cn, date):
    return {"control_number": cn, "earliest_date": date, "titles": [{"title": "t"}]}


def test_yearly_counts():
    recs = [_rec(1, "2018-01-02"), _rec(2, "2018-05"), _rec(3, "2020")]
    assert st.yearly_counts(recs) == {2018: 2, 2020: 1}


def test_dedup():
    recs = [_rec(1, "2018-01-02"), _rec(1, "2018-01-02")]
    assert st.yearly_counts(recs) == {2018: 1}


def test_offline_uses_cache(tmp_path, monkeypatch):
    cache = tmp_path / "c.json"
    cache.write_text(json.dumps({"query": "q", "records": [_rec(1, "2019")]}))
    monkeypatch.setenv("INSPIRE_OFFLINE", "1")
    def boom(*a, **k):
        raise RuntimeError("network used")
    monkeypatch.setattr(st.requests, "get", boom)
    assert st.fetch_records("q", cache=cache) == [_rec(1, "2019")]


def test_quantum_share():
    assert st.quantum_share({2020: 5}, {2020: 50, 2021: 10}) == {2020: 0.1}


def test_plot_returns_figure():
    import matplotlib.figure
    fig = st.plot_counts({2018: 2, 2019: 5}, share={2018: 0.01, 2019: 0.02})
    assert isinstance(fig, matplotlib.figure.Figure)


def test_is_hep():
    hep = {"titles": [{"title": "Quantum kernels for jet tagging"}], "abstracts": [{"value": "at the LHC"}]}
    qbe = {"titles": [{"title": "Quantum Boltzmann equations"}], "abstracts": [{"value": "leptogenesis in the early universe"}]}
    jetson = {"titles": [{"title": "Quantum neural networks on Jetson boards"}], "abstracts": [{"value": "aircraft engines"}]}
    assert st.is_hep(hep) and not st.is_hep(qbe) and not st.is_hep(jetson)


def test_living_review_counts():
    tex = r"\item \textbf{Jets}~\cite{A,B} \item \textbf{Quantum Machine Learning}~\cite{B,C}"
    bib = "@article{A,\n year = \"2019\"}\n@article{B,\n year = {2020}}\n@article{C,\n year = \"2020\"}\n"
    total, quantum = st.living_review_counts(tex, bib)
    assert total == {2019: 1, 2020: 2} and quantum == {2020: 2}


def test_plot_fills_empty_years():
    fig = st.plot_counts({2017: 1, 2019: 3})
    assert len(fig.axes[0].patches) == 3


def test_plot_marks_snapshot_year():
    from datetime import date
    fig = st.plot_counts({2025: 3, 2026: 4}, as_of=date(2026, 11, 26))
    bars = fig.axes[0].patches
    assert bars[0].get_facecolor() != bars[1].get_facecolor()          # 2026 is drawn lighter: incomplete year
    assert any(t.get_text() == "to\nNov" for t in fig.axes[0].texts)


def test_is_hep_new_areas():
    nu = {"titles": [{"title": "Quantum neural networks for neutrino event reconstruction"}], "abstracts": []}
    qkd = {"titles": [{"title": "Quantum kernels for key distribution between Alice and Bob"}], "abstracts": []}
    assert st.is_hep(nu) and not st.is_hep(qkd)


def test_plural_phrases_listed():
    assert "quantum neural networks" in st.QML_PHRASES and "quantum kernels" in st.QML_PHRASES
    assert st.phrase_query("quantum kernels") in st.QUERY
    assert not set(st.SIM_PHRASES) & set(st.QML_PHRASES)


def test_area_tags():
    from lit_stats import areas
    rec = {"titles": [{"title": "Quantum kernel anomaly detection for neutrino oscillations"}], "abstracts": []}
    tags = areas.tag(rec)
    assert "anomaly detection" in tags and "neutrino physics" in tags
    assert "anomaly detection" in areas.COVERED and "neutrino physics" not in areas.COVERED
    assert areas.tag({"titles": [{"title": "Nothing to see"}]}) == []


def test_jet_engine_is_not_hep():
    rec = {"titles": [{"title": "A quantum neural network for jet-engine lifetime forecasting"}], "abstracts": []}
    assert not st.is_hep(rec)
    rec = {"titles": [{"title": "A quantum neural network for jet tagging"}], "abstracts": []}
    assert st.is_hep(rec)


def test_exclude_list_is_applied(tmp_path):
    rec = {"control_number": next(iter(st.EXCLUDE)), "titles": [{"title": "quantum kernel at the LHC"}],
           "earliest_date": "2020-01-01"}
    assert st.select([rec]) == []
    cache = tmp_path / "c.json"
    cache.write_text(json.dumps({"records": [rec]}))
    assert st.fetch_records(cache=cache, offline=True) == []

