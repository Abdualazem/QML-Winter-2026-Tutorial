# Tutorial dataset: `cepc_zh_yy.csv.gz`

- **Signal:** e⁺e⁻ → ZH → qq̄γγ at the CEPC (√s = 240 GeV).
- **Background:** e⁺e⁻ → (Z/γ*)γγ → qq̄γγ.
- Source: the `BDTtree1` trees of the samples used in A. Fadol et al., *Application of quantum machine learning in a Higgs
  physics study at the CEPC*, IJMPA 39 (2024) 2450007, arXiv:2209.12788 (also in github.com/Abdualazem/Quantum-machine-learning-in-HEP).
- 10 000 random events per class (seed 2026), 12 kinematic features plus `label` (1 = signal).
- The first 6 columns are the variables used in the paper: `minDeltaR_y_j, DeltaPhi_yy, DeltaP_yy_jj, p_yy, e_yy, recoM_jj`.

Load it with `from qmlhep.data import load_hep`.
