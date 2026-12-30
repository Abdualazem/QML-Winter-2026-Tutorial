"""Tag an INSPIRE record with the HEP application areas named in its title and abstract.

Each area is a list of word-boundary regular expressions; a record can get several areas, or none.
`covered` says whether the lecture discusses the area (Part 3, slides 30-38). The tags are a first sort for
reading, not a classification: check a sample by hand before quoting a number.
"""
from __future__ import annotations

import re

# (name, covered in the lecture, patterns)
AREAS: list[tuple[str, bool, list[str]]] = [
    ("event classification", True, [r"event classification", r"signal.{0,30}background", r"background (rejection|suppression)",
                                    r"Higgs boson", r"ttH", r"supersymmetr\w*", r"SUSY", r"continuum suppression",
                                    r"new physics search\w*", r"top quark pair"]),
    ("flavour and jet tagging", True, [r"b-jets?", r"flavou?r tagging", r"quark.gluon", r"jet tagging", r"top tagging",
                                       r"jet classification"]),
    ("tracking", True, [r"track reconstruction", r"particle tracking", r"track finding", r"tracking", r"TrackML",
                        r"pattern recognition", r"vertex\w*", r"track segments?"]),
    ("jet clustering", True, [r"jet clustering", r"thrust", r"jet reconstruction"]),
    ("anomaly detection", True, [r"anomal\w*"]),
    ("detector simulation (generative)", True, [r"calorimeter (shower|simulation|images?|outputs?)", r"fast simulation",
                                                r"generative", r"GANs?", r"qGANs?", r"Born machines?",
                                                r"detector simulation"]),
    ("jet images and transformers", True, [r"jet images?", r"vision transformers?", r"transformers?", r"self-attention"]),
    ("lattice gauge theory and QFT dynamics", False, [r"lattice gauge", r"gauge theor\w*", r"Schwinger model", r"lattice QCD",
                                                     r"string breaking", r"quantum field theor\w*", r"real-time dynamics",
                                                     r"Hamiltonian simulation", r"confinement"]),
    ("scattering, parton showers and event generators", False, [r"parton showers?", r"scattering amplitudes?", r"scattering",
                                                               r"event generators?", r"Monte Carlo integration",
                                                               r"phase.space", r"matrix elements?", r"Feynman"]),
    ("parton distributions", False, [r"parton distribution\w*", r"PDF fits?"]),
    ("neutrino physics", False, [r"neutrinos?"]),
    ("dark matter and axions", False, [r"dark matter", r"axions?", r"WIMPs?"]),
    ("astroparticle, cosmology, gravitational waves", False, [r"gravitational.waves?", r"cosmolog\w*", r"cosmic.rays?",
                                                             r"gamma.rays?", r"astrophysic\w*", r"IceCube", r"telescopes?",
                                                             r"inflation"]),
    ("nuclear physics", False, [r"nuclear (structure|physics|many-body)", r"nuclei", r"nucleons?", r"deuteron"]),
    ("accelerators and beams", False, [r"accelerators?", r"beam dynamics", r"beam control", r"storage ring"]),
    ("trigger, calibration and reconstruction", False, [r"trigger\w*", r"calibration", r"data acquisition",
                                                        r"energy regression", r"calorimeter (clustering|reconstruction)",
                                                        r"particle identification", r"clustering of"]),
    ("quantum data and learning quantum systems", False, [r"quantum data", r"learning quantum states?", r"phase classification",
                                                          r"quantum phases?", r"quantum state tomography",
                                                          r"quantum many-body"]),
    ("reviews and roadmaps", False, [r"review", r"overview", r"roadmap", r"white paper", r"Snowmass", r"perspective"]),
]

_RES = [(name, covered, re.compile(r"\b(" + "|".join(pats) + r")\b", re.I)) for name, covered, pats in AREAS]
COVERED = {name for name, covered, _ in AREAS if covered}


def record_text(rec: dict) -> str:
    """Title and abstract of an INSPIRE record, joined."""
    text = " ".join(t.get("title", "") for t in rec.get("titles", []))
    return text + " " + " ".join(a.get("value", "") for a in rec.get("abstracts", []))


def tag(rec: dict) -> list[str]:
    """Names of the areas whose patterns appear in the record's title or abstract."""
    text = record_text(rec)
    return [name for name, _, rx in _RES if rx.search(text)]
