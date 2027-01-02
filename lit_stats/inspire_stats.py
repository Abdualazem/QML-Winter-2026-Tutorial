"""How big is quantum machine learning for HEP? Count papers per year.

    python -m lit_stats.inspire_stats                     # refresh (needs internet), write cache + plot
    INSPIRE_OFFLINE=1 python -m lit_stats.inspire_stats   # use the cached snapshot only

Two independent sources:
1. INSPIRE-HEP: every record with a QML phrase ("quantum machine learning", "quantum kernel", ...) in the title or
   abstract, kept only if the title/abstract also has a HEP context term ("LHC", "collider", "jet", "Higgs", ...).
   The HEP filter runs locally (word-boundary regex), so it can be inspected and tested.
   INSPIRE matches a phrase word for word, so plural forms are listed as separate phrases.
   A second query (`SIM_QUERY`) collects quantum computing for HEP beyond ML (quantum simulation, quantum algorithms),
   with the same HEP filter; it is reported separately, not added to the QML count.
2. HEPML Living Review (community-curated list of ML-in-HEP papers): the "Quantum Machine Learning" section vs all
   entries, which gives the quantum share of HEP ML.
"""
from __future__ import annotations

import json
import os
import re
import time
from collections import Counter
from datetime import date
from pathlib import Path

import requests

from . import areas

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache" / "inspire_records.json"
SIM_CACHE = HERE / "cache" / "inspire_sim_records.json"
LR_CACHE = HERE / "cache" / "living_review_counts.json"
API = "https://inspirehep.net/api/literature"
FIELDS = "control_number,titles,earliest_date,arxiv_eprints,citation_count,abstracts"
LR_URL = "https://raw.githubusercontent.com/iml-wg/HEPML-LivingReview/master/"

QML_PHRASES = [
    "quantum machine learning", "quantum kernel", "quantum support vector", "variational quantum classifier",
    "quantum neural network", "quantum annealing", "quantum generative", "quantum graph neural",
    "quantum convolutional", "quantum autoencoder", "quantum transformer", "hybrid quantum-classical",
    "quantum classifier", "quantum vision transformer", "quantum self-attention", "quantum adversarial",
    "quantum gan", "quantum reservoir", "quantum clustering",
    # plural forms (INSPIRE does not match "network" to "networks")
    "quantum kernels", "variational quantum classifiers", "quantum neural networks", "quantum autoencoders",
    "quantum transformers", "quantum classifiers", "quantum vision transformers", "quantum gans",
    # more QML methods
    "parameterized quantum circuit", "parameterized quantum circuits", "parametrized quantum circuit",
    "parametrized quantum circuits", "variational quantum circuit", "variational quantum circuits",
    "quantum boltzmann machine", "quantum boltzmann machines", "quantum circuit born machine", "born machine",
    "quantum reinforcement learning", "quantum federated learning", "quantum-enhanced machine learning",
    "quantum recurrent", "quantum long short-term memory", "quantum perceptron", "quantum extreme learning",
    "quantum annealer", "quantum annealers", "qsvm", "qgan",
]
SIM_PHRASES = [
    "quantum simulation", "quantum simulations", "quantum simulator", "quantum simulators", "quantum computer",
    "quantum computers", "quantum algorithm", "quantum algorithms", "variational quantum eigensolver",
]
HEP_CONTEXT = [
    "high energy physics", "high-energy physics", "particle physics", "collider", "colliders",
    "calorimeter", "calorimeters", "jet", "jets", "track reconstruction", "particle tracking",
    "charged particle", "charged particles", "proton collision",
    "proton collisions", "top quark", "B meson", "LUXE", "parton shower", "muon collider", "event classification",
    "hadronic", "particle physics experiments",
    # areas the first version missed
    "neutrino", "neutrinos", "dark matter", "axion", "axions", "lattice gauge", "gauge theory", "gauge theories",
    "lattice QCD", "quantum chromodynamics", "Schwinger model", "parton distribution", "parton distributions",
    "scattering amplitude", "scattering amplitudes", "gluon", "gluons", "hadron",
    "hadrons", "particle accelerator", "particle accelerators", "accelerator physics", "beam dynamics",
    "gravitational wave", "gravitational waves", "cosmic ray", "cosmic rays", "nuclear physics",
    "IceCube", "event generator", "event generators",
]
# matched with their case: "Atlas", "QUARK" (a benchmark framework) and "standard model" (in statistics) are not HEP
HEP_CONTEXT_CASE = ["LHC", "HL-LHC", "ATLAS", "CMS", "LHCb", "CEPC", "Belle", "TrackML", "LArTPC", "DUNE", "QCD",
                    "Standard Model", "quark", "quarks", "Higgs"]
_HEP_RE = re.compile(r"\b(" + "|".join(re.escape(t) for t in HEP_CONTEXT) + r")\b", re.I)
# "jet" also names aircraft engines ("jet-engine forecasting"); those mentions are removed before matching
_NOT_HEP_RE = re.compile(r"\bjet[- ]engines?\b", re.I)

# Records that pass the word filters but were found, by reading the abstract, not to be QML (or quantum computing)
# applied to HEP: the HEP word has another meaning, or HEP appears only in a list of possible uses. Checked by hand on
# the 2026-12-30 snapshot (all records without a HEP arXiv category, and the precision sample of notebook 07).
EXCLUDE = {
    1668149: "Dvali 2018: black-hole-like states described 'in the language of a quantum neural network'",
    2945036: "'Entangled Threats': ATLAS is MITRE ATLAS, a catalogue of attacks on AI systems",
    3079486: "start-up profile (Qilimanjaro); HEP only in the name of IFAE",
    3096859: "'Qubits and Vacuum Amplitudes': a physics simulation that passes on an ML word",
    2706471: "topological quantum neural networks; lattice gauge theories only as a possible application",
    2000304: "3-XORSAT annealing; 'gauge theories' only as an analogy",
    3205476: "banking IT root-cause analysis that reuses an IceCube network",
    2738805: "'QCD' here means quantum circuit design",
    2672696: "learning theory; high energy physics only as an example field",
    2797013: "trapped-ion QML platform: the 'charged particles' are ions",
    2098676: "quantum Monte Carlo algorithm; high energy physics only in a list of applications",
    2832625: "state preparation; high-energy physics only in a list of applications",
    2735940: "circuit derivatives; gauge theory only as a mathematical analogy",
}
_HEP_CASE_RE = re.compile(r"\b(" + "|".join(re.escape(t) for t in HEP_CONTEXT_CASE) + r")\b")

# A QML phrase alone is not enough when the paper simulates physics on a quantum computer (lattice gauge theory with
# a "variational quantum circuit", neutrino oscillations with a "hybrid quantum-classical" algorithm, ...).
# Such records count as QML only if they also use machine-learning words; otherwise they belong to the SIM count.
SIM_TOPICS = ["lattice gauge", "gauge theory", "gauge theories", "Schwinger model", "lattice QCD", "string breaking",
              "real-time dynamics", "Hamiltonian simulation", "neutrino oscillations", "collective neutrino",
              "ground state", "ground states", "eigensolver", "VQE", "nuclear structure", "quantum field theory",
              "quantum field theories", "time evolution", "spectrum", "amplitudes",
              "scattering processes"]
ML_WORDS = ["machine learning", "learning", "learned", "learn", "classification", "classifier", "classifiers",
            "classify", "neural", "training", "trained", "generative", "kernel", "kernels", "regression", "surrogate",
            "autoencoder", "reinforcement", "supervised", "unsupervised", "clustering", "anomaly", "tagging"]
_SIM_RE = re.compile(r"\b(" + "|".join(re.escape(t) for t in SIM_TOPICS) + r")\b", re.I)
# The SIM query also needs words about quantum hardware or circuits: "quantum simulation" also names classical
# calculations of quantum systems (nuclear pasta, many-body codes), which are not quantum computing.
QC_WORDS = ["quantum computer", "quantum computers", "quantum computing", "quantum computation", "quantum processor",
            "quantum processors", "qubit", "qubits", "qudit", "qudits", "quantum circuit", "quantum circuits",
            "quantum device", "quantum devices", "quantum hardware", "quantum algorithm", "quantum algorithms",
            "trapped ion", "trapped ions", "trapped-ion", "Rydberg", "superconducting quantum", "quantum annealer",
            "variational quantum", "NISQ", "fault-tolerant", "digital quantum", "analog quantum", "quantum simulator",
            "quantum simulators"]
_QC_RE = re.compile(r"\b(" + "|".join(re.escape(t) for t in QC_WORDS) + r")\b", re.I)
_ML_RE = re.compile(r"\b(" + "|".join(re.escape(t) for t in ML_WORDS) + r")\b", re.I)

def phrase_query(p: str) -> str:
    """INSPIRE query for a phrase in the title or the abstract."""
    return f't "{p}" or abstracts.value:"{p}"'


QUERY = [phrase_query(p) for p in QML_PHRASES]
SIM_QUERY = [phrase_query(p) for p in SIM_PHRASES]


def _offline(flag: bool | None) -> bool:
    return flag if flag is not None else os.environ.get("INSPIRE_OFFLINE", "") not in ("", "0")


def _get(params: dict, tries: int = 6) -> dict:
    for k in range(tries):
        r = requests.get(API, params=params, timeout=180)
        if r.status_code >= 500 or r.status_code == 429:
            time.sleep(5 * (k + 1)); continue
        r.raise_for_status()
        return r.json()
    r.raise_for_status()


def _fetch_one(query: str) -> list[dict]:
    out, page = [], 1
    while True:
        d = _get({"q": query, "size": 250, "page": page, "fields": FIELDS, "sort": "mostrecent"})
        out += [h["metadata"] for h in d["hits"]["hits"]]
        if page * 250 >= min(d["hits"]["total"], 10000):
            return out
        page += 1
        time.sleep(1)


def is_hep(rec: dict) -> bool:
    """True if the title or abstract contains a HEP context term (word boundaries; `HEP_CONTEXT_CASE` with its case)."""
    text = _NOT_HEP_RE.sub(" ", areas.record_text(rec))
    return bool(_HEP_RE.search(text) or _HEP_CASE_RE.search(text))


def is_ml(rec: dict) -> bool:
    """False for a physics simulation on a quantum computer that uses no machine-learning words."""
    text = areas.record_text(rec)
    return bool(_ML_RE.search(text)) or not _SIM_RE.search(text)


def is_qc(rec: dict) -> bool:
    """True if the title or abstract talks about quantum hardware, qubits or quantum circuits."""
    return bool(_QC_RE.search(areas.record_text(rec)))


def select(records: list[dict], keep=None) -> list[dict]:
    """Keep HEP records (`is_hep`), not in `EXCLUDE`, for which `keep(record)` is also true (no extra test if `keep`
    is None)."""
    return [r for r in records if r["control_number"] not in EXCLUDE and is_hep(r) and (keep is None or keep(r))]


def fetch_records(query: str | list[str] = QUERY, cache: Path = CACHE, offline: bool | None = None,
                  full_out: Path | None = None, keep="default") -> list[dict]:
    """INSPIRE records for `query` (string or list; merged by control_number), HEP-filtered with `is_hep` and tagged
    with application areas (`areas.tag`). `keep` is an extra test (see `select`); by default it is `is_ml` for the QML
    query `QUERY`, which drops physics simulations without machine learning, and None for any other query. The cache keeps no abstracts; `full_out`, if given, gets the
    kept records with their abstracts. Offline: read `cache` only."""
    if _offline(offline):
        return [r for r in json.loads(Path(cache).read_text())["records"] if r["control_number"] not in EXCLUDE]
    queries = [query] if isinstance(query, str) else query
    merged: dict[int, dict] = {}
    for q in queries:
        for rec in _fetch_one(q):
            merged.setdefault(rec["control_number"], rec)
    if keep == "default":
        keep = is_ml if queries == QUERY else None
    kept = select(list(merged.values()), keep)
    if full_out is not None:
        Path(full_out).write_text(json.dumps(kept, indent=0))
    out = [{**{k: v for k, v in rec.items() if k != "abstracts"}, "areas": areas.tag(rec)} for rec in kept]
    Path(cache).parent.mkdir(parents=True, exist_ok=True)
    Path(cache).write_text(json.dumps({"query": queries, "hep_context": HEP_CONTEXT, "date": date.today().isoformat(),
                                       "n_raw": len(merged), "records": out}, indent=0))
    return out


def fetch_sim_records(offline: bool | None = None, full_out: Path | None = None) -> list[dict]:
    """Quantum computing for HEP beyond ML: records of `SIM_QUERY` that pass `is_hep` and `is_qc` (cache: `SIM_CACHE`).
    Records also in the QML count are kept here; remove them with their control numbers to avoid counting twice."""
    return fetch_records(SIM_QUERY, cache=SIM_CACHE, offline=offline, full_out=full_out, keep=is_qc)


def yearly_counts(records: list[dict]) -> dict[int, int]:
    seen, c = set(), Counter()
    for r in records:
        if r["control_number"] in seen or not r.get("earliest_date"):
            continue
        seen.add(r["control_number"])
        c[int(r["earliest_date"][:4])] += 1
    return dict(sorted(c.items()))


def living_review_counts(tex: str, bib: str) -> tuple[dict[int, int], dict[int, int]]:
    """(all entries per year, 'Quantum Machine Learning' section entries per year) from HEPML.tex/.bib text."""
    years = {}
    for m in re.finditer(r"@\w+\{([^,\s]+),(.*?)(?=\n@|\Z)", bib, re.S):
        y = re.search(r"\byear\s*=\s*[{\"]?(\d{4})", m.group(2))
        if y:
            years[m.group(1)] = int(y.group(1))
    all_keys, q_keys = set(), set()
    for m in re.finditer(r"\\textbf\{([^}]*)\}~\\cite\{([^}]*)\}", tex):
        keys = {k.strip() for k in m.group(2).split(",") if k.strip()}
        all_keys |= keys
        if m.group(1).strip().lower() == "quantum machine learning":
            q_keys |= keys
    total = Counter(years[k] for k in all_keys if k in years)
    quantum = Counter(years[k] for k in q_keys if k in years)
    return dict(sorted(total.items())), dict(sorted(quantum.items()))


def fetch_living_review(cache: Path = LR_CACHE, offline: bool | None = None) -> tuple[dict[int, int], dict[int, int]]:
    if _offline(offline):
        d = json.loads(Path(cache).read_text())
        return ({int(k): v for k, v in d["total"].items()}, {int(k): v for k, v in d["quantum"].items()})
    tex = requests.get(LR_URL + "HEPML.tex", timeout=120).text
    bib = requests.get(LR_URL + "HEPML.bib", timeout=120).text
    total, quantum = living_review_counts(tex, bib)
    Path(cache).write_text(json.dumps({"date": date.today().isoformat(), "total": total, "quantum": quantum}))
    return total, quantum


def quantum_share(counts: dict[int, int], ml_counts: dict[int, int]) -> dict[int, float]:
    return {y: counts[y] / ml_counts[y] for y in counts if ml_counts.get(y)}


def cache_date(cache: Path = CACHE) -> date:
    """Date on which the INSPIRE snapshot in `cache` was taken."""
    return date.fromisoformat(json.loads(Path(cache).read_text())["date"])


def plot_counts(counts: dict[int, int], share: dict[int, float] | None = None, out: Path | None = None,
                first_year: int = 2015, as_of: date | None = None):
    """Bar chart of papers per year. The year of `as_of` (the snapshot date; default today) is drawn lighter and
    labelled with the month the count stops, because that year is not complete."""
    import matplotlib
    if out is not None:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    start = max(first_year, min(counts)) if counts else first_year
    years = list(range(start, max(counts) + 1)) if counts else []
    vals = [counts.get(y, 0) for y in years]
    as_of = as_of or date.today()
    this_year = as_of.year
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(years, vals, color=["#9DB4CC" if y == this_year else "#1F3A5F" for y in years])
    for y, v in zip(years, vals):
        ax.text(y, v, str(v), ha="center", va="bottom", fontsize=10)
    ax.set_xlabel("year of first appearance")
    ax.set_ylabel("QML-for-HEP papers (INSPIRE)")
    ax.set_xticks(years)
    ax.spines[["top"]].set_visible(False)
    if this_year in years:
        ax.text(this_year, counts.get(this_year, 0) * 0.5, "to\n" + as_of.strftime("%b"), ha="center",
                fontsize=9, color="white")
    if share:
        ax2 = ax.twinx()
        sy = [y for y in years if y in share]
        ax2.plot(sy, [100 * share[y] for y in sy], color="#E67E22", marker="o", lw=2)
        ax2.set_ylabel("quantum share of HEP-ML papers [%]\n(HEPML Living Review)", color="#E67E22")
        ax2.tick_params(axis="y", colors="#E67E22")
        ax2.set_ylim(0, max(100 * share[y] for y in sy) * 1.4)
        ax2.spines[["top"]].set_visible(False)
    ax.set_title("Quantum machine learning for HEP: a young field")
    fig.tight_layout()
    if out is not None:
        fig.savefig(out, dpi=200)
    return fig


if __name__ == "__main__":
    recs = fetch_records()
    qc = yearly_counts(recs)
    total, quantum = fetch_living_review()
    print("INSPIRE QML-HEP per year:", qc, " total:", sum(qc.values()))
    print("Living Review all per year:", total)
    print("Living Review quantum per year:", quantum, " total:", sum(quantum.values()))
    plot_counts(qc, quantum_share(quantum, total), out=HERE / "qml_hep_papers_per_year.png")
