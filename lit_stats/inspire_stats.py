"""How big is quantum machine learning for HEP? Count papers per year.

    python -m lit_stats.inspire_stats                     # refresh (needs internet), write cache + plot
    INSPIRE_OFFLINE=1 python -m lit_stats.inspire_stats   # use the cached snapshot only

Two independent sources:
1. INSPIRE-HEP: every record with a QML phrase ("quantum machine learning", "quantum kernel", ...) in the title or
   abstract, kept only if the title/abstract also has a HEP context term ("LHC", "collider", "jet", "Higgs", ...).
   The HEP filter runs locally (word-boundary regex), so it can be inspected and tested.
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

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache" / "inspire_records.json"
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
]
HEP_CONTEXT = [
    "high energy physics", "high-energy physics", "particle physics", "collider", "colliders", "LHC", "HL-LHC",
    "Higgs", "calorimeter", "calorimeters", "jet", "jets", "track reconstruction", "particle tracking",
    "charged particle", "charged particles", "CEPC", "Belle", "LHCb", "ATLAS", "CMS", "TrackML", "proton collision",
    "proton collisions", "top quark", "B meson", "LUXE", "parton shower", "muon collider", "event classification",
    "hadronic", "LArTPC", "particle physics experiments",
]
_HEP_RE = re.compile(r"\b(" + "|".join(re.escape(t) for t in HEP_CONTEXT) + r")\b", re.I)

QUERY = [f't "{p}" or abstracts.value:"{p}"' for p in QML_PHRASES]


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
    """True if the title or abstract contains a HEP context term (word boundaries, case-insensitive)."""
    text = " ".join(t.get("title", "") for t in rec.get("titles", []))
    text += " " + " ".join(a.get("value", "") for a in rec.get("abstracts", []))
    return bool(_HEP_RE.search(text))


def fetch_records(query: str | list[str] = QUERY, cache: Path = CACHE, offline: bool | None = None) -> list[dict]:
    """INSPIRE records for `query` (string or list; merged by control_number), HEP-filtered with `is_hep`.
    Offline: read `cache` only."""
    if _offline(offline):
        return json.loads(Path(cache).read_text())["records"]
    queries = [query] if isinstance(query, str) else query
    merged: dict[int, dict] = {}
    for q in queries:
        for rec in _fetch_one(q):
            merged.setdefault(rec["control_number"], rec)
    out = [{k: v for k, v in rec.items() if k != "abstracts"} for rec in merged.values() if is_hep(rec)]
    Path(cache).parent.mkdir(parents=True, exist_ok=True)
    Path(cache).write_text(json.dumps({"query": queries, "hep_context": HEP_CONTEXT, "date": date.today().isoformat(),
                                       "n_raw": len(merged), "records": out}, indent=0))
    return out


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
