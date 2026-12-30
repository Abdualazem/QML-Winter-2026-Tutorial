# Quantum Machine Learning for High Energy Physics — hands-on tutorial

2026 Winter School on Artificial Intelligence and Quantum Computing for High Energy Physics, Hainan Normal University, Haikou.

Companion to the lecture *Quantum Machine Learning for High Energy Physics*. Every idea on the slides has a notebook here.
Everything runs on a laptop CPU with simulators. No quantum hardware, GPU or cloud account is needed.

## Install (once, ~10 minutes, before the session)

Please install before the session: the hands-on part has no time for downloads. You need [Miniforge](https://github.com/conda-forge/miniforge) or Anaconda/Miniconda.

```bash
git clone https://github.com/Abdualazem/QML-Winter-2026-Tutorial.git
cd QML-Winter-2026-Tutorial

export PYTHONNOUSERSITE=1            # Windows (cmd): set PYTHONNOUSERSITE=1
conda env create -f environment.yml  # creates the environment "qml-hep"
conda activate qml-hep
jupyter lab
```

Open `notebooks/00_setup_check.ipynb` and run all cells. If every cell prints `OK`, you are ready.

**In mainland China,** downloads are faster through the Tsinghua mirror. Add this to `~/.condarc` *before* creating the environment:

```yaml
channels:
  - conda-forge
custom_channels:
  conda-forge: https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud
```

For the one pip package (PennyLane), run `pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple` first.

## Notebooks

Slide numbers refer to the lecture deck *Quantum Machine Learning for High Energy Physics*.
All notebooks use the same notation: $d$ = number of features per event, $n$ = number of qubits, $N$ = number of events,
$S$ = number of shots.

| # | Notebook | Framework | What you do | Slides | Runtime* |
|---|---|---|---|---|---|
| 00 | `00_setup_check` | all | check the installation | none | 5 s |
| 01 | `01_simulating_a_qc` | NumPy, PennyLane | write a state-vector simulator from scratch; the 2ⁿ memory wall; shot noise; noise | 24 (the rest is a recap of the earlier quantum-computing sessions) | 5 s |
| 02 | `02_data_encoding` | PennyLane, Qiskit | basis, angle, amplitude and ZZ encodings of a CEPC event; cost of data loading; data re-uploading | 7–14 (Part 1) | 25 s |
| 03 | `03_qsvm_vs_svm` | Qiskit | QSVM on CEPC e⁺e⁻→ZH against a classical SVM; kernel bandwidth; AUC against training size with error bars | 20, 25, 33, 39 | 65 s |
| 04 | `04_variational_classifier` | PennyLane + PyTorch | train a variational quantum classifier; compare with an MLP and XGBoost over 3 seeds | 21, 34, 39 | 15 s |
| 05 | `05_barren_plateaus` | PennyLane | parameter-shift rule by hand; barren plateaus for global and local costs | 21, 26, 27 | 45 s |
| 06 | `06_kernel_concentration` | Qiskit | kernel concentration on real data, and the bandwidth fix | 25 | 10 s |
| 07 | `07_literature_stats` | Python | count QML-for-HEP papers on INSPIRE and in the HEPML Living Review; which application areas the lecture leaves out | 46 (additional slides) | 2 s |

Abbreviations: CEPC, Circular Electron Positron Collider; QSVM and SVM, (quantum) support vector machine;
AUC, area under the ROC (receiver operating characteristic) curve; MLP, multilayer perceptron; QML, quantum machine
learning. Each notebook defines the ones it uses.

Every exercise has a solution in a collapsed cell below it. The solutions were run and their expected output is written
in the comments.

\*Measured on an Apple-silicon laptop. Expect 2–3× longer on older machines.

## Plan for the session

The session is three hours: the lecture takes about 75 minutes, then questions and a break, then 75 minutes of
notebooks. Notebooks 01 and 07, and the exercises you do not reach, are for after the session; every exercise has a
solution.

| Time | What |
|---|---|
| 0:00–1:15 | lecture (slides 1–44) |
| 1:15–1:30 | questions, break |
| 1:30–1:35 | 00 setup check (the installation is done before the session) |
| 1:35–1:55 | 02 encodings |
| 1:55–2:15 | 03 QSVM against a classical SVM on CEPC events |
| 2:15–2:30 | 04 variational classifier against an MLP and XGBoost |
| 2:30–2:40 | 05 barren plateaus |
| 2:40–2:45 | 06 kernel concentration (demo) |
| 2:45–3:00 | wrap-up and questions |

## Repository layout

```
notebooks/      the tutorial
qmlhep/data.py  load_hep(): balanced CEPC sample, features scaled to [0, π]
data/           cepc_zh_yy.csv.gz (20 000 events, 12 features) + README with provenance and citation
LICENSE         MIT
lit_stats/      INSPIRE / Living Review paper counting (+ cached snapshot for offline use)
tests/          pytest: data loader, literature stats, and execution of every notebook
```

Run the tests with `INSPIRE_OFFLINE=1 pytest tests -q` (about 3 minutes).

## Troubleshooting

- **`OMP: Error #15 ... libomp.dylib already initialized`** (macOS): PyTorch was installed with pip on top of conda.
  Remove the environment and create it again from `environment.yml`. It installs PyTorch from conda-forge.
- **`ModuleNotFoundError` for a package you know is installed**, or a different version than expected: packages in `~/.local`
  are shadowing the environment. Run `export PYTHONNOUSERSITE=1`, then recreate the environment.
- **The notebook uses the wrong Python:** in Jupyter choose *Kernel → Change Kernel → Python 3 (ipykernel)* from the
  `qml-hep` environment, or start `jupyter lab` from inside the activated environment.
- **Slow downloads:** see the mirror instructions above.

## Data and credits

- CEPC samples: A. Fadol, Q. Sha, Y. Fang, Z. Li, S. Qian, Y. Xiao, *Application of quantum machine learning in a Higgs
  physics study at the CEPC*, Int. J. Mod. Phys. A 39 (2024) 2450007, [arXiv:2209.12788](https://arxiv.org/abs/2209.12788).
- Earlier version of the QSVM tutorial: [github.com/Abdualazem/Quantum-machine-learning-in-HEP](https://github.com/Abdualazem/Quantum-machine-learning-in-HEP).
- Key references for each notebook are cited in its first cell and on the slides.

## Licence

The code and notebooks are under the MIT licence (`LICENSE`). The CEPC samples in `data/` are public and free to use;
if you use them, please cite Fadol et al., Int. J. Mod. Phys. A 39 (2024) 2450007 (see `data/README.md`).
