# Parts C, E and F — code, experiments and analysis guide

This folder contains a **post-analysis** of the existing Part E experiment
files. It does not change Part C's algorithm, rerun Part E's experiments, or
edit any of Part E's original CSV results. All tables and figures here are
derived from the existing result CSVs.

## 1. Quick start

From the project root, run:

```powershell
python .\partie_F\analyse_partie_F.py
```

The script reads:

- `Partie_E_GitHub/Partie_E_GitHub/resultats/runs.csv`
- `Partie_E_GitHub/Partie_E_GitHub/resultats/sensibilite.csv`
- `Partie_E_GitHub/Partie_E_GitHub/resultats/sensibilite_ag.csv`

It writes PNG figures to [`figures/`](figures/) and derived CSV tables to
[`tables/`](tables/). The environment used to generate them had NumPy, pandas,
SciPy and Matplotlib installed. This analysis script needs NumPy, pandas and
Matplotlib; it does not need to rerun the experiments or import the algorithm.

The source analysis is [`analyse_partie_F.py`](analyse_partie_F.py). Re-running
it regenerates the outputs from the original CSV data.

## 2. Part C — genetic algorithm with a game-theoretic controller

Part C implements the hybrid search method. It minimizes a weighted objective
over a vector of decision variables (the chromosome). In the traffic
interpretation, each gene is a green-light duration for one intersection.
`Probleme.evaluer(g)` returns the overall objective and the per-intersection
delays:

`F(g) = sum_i poids_i * D_i(g)`.

The base [README](../README.md) lists the modules and links the algorithm's
formulas to their implementation. The main execution path is:

1. **Initialize** a population of candidate vectors inside the allowed bounds.
2. **Select** parents using tournaments; smaller `F` is better.
3. **Crossover** parents with the configured operator.
4. **Mutate** each gene with probability `p_mutation`. A mutation samples one
   of three directional strategies, `-1`, `0`, or `+1`, and adds that
   direction times `delta`, clipping the result to the gene bounds.
5. **Score children** and calculate local game rewards.
6. **Update the strategy probabilities** with the replicator rule.
7. For the hybrid variant, periodically test directional **best responses**.
8. **Replace** the population elitistically and continue until the evaluation
   budget is used.

### Part C source files

| File | What its code does |
| --- | --- |
| [`algorithme_genetique.py`](../source/algorithme_genetique.py) | `Evaluateur` enforces the simulation budget and remembers the best measured solution. `executer` coordinates initialization, selection, crossover, mutation, evaluation, controller updates, optional best-response sweeps, elitist replacement, and history collection. |
| [`probleme.py`](../source/probleme.py) | Defines the `Probleme` interface, weighted objective, and adjacency graph. `ProblemeJouet` is a deterministic test problem; it is **not** the traffic simulator. |
| [`config.py`](../source/config.py) | Holds defaults and validates population size, budget, learning rate, mutation step, exploration floor, and other settings. |
| [`selection.py`](../source/selection.py) | Implements tournament parent selection and elitist survival. |
| [`croisement.py`](../source/croisement.py) | Implements one-point, two-point and uniform crossover. |
| [`mutation.py`](../source/mutation.py) | Applies the `-1 / 0 / +1` directional strategies and records which strategy was used for each gene. |
| [`jeu.py`](../source/jeu.py) | Calculates local utility, normalizes rewards, averages rewards by mutation strategy, completes rewards for unused strategies and updates each player's mixed strategy with the replicator rule. |
| [`meilleure_reponse.py`](../source/meilleure_reponse.py) | Tries the two non-zero directions in sequence for each gene and keeps a change only when that gene's utility strictly improves. |
| [`references.py`](../source/references.py) | Supplies comparison controllers: fixed uniform probabilities, Probability Matching, or a single fixed mutation direction. |
| [`methodes.py`](../source/methodes.py) | Assembles the seven named methods and selects whether the best-response sweep is enabled. |
| [`main.py`](../source/main.py) | Runs a small demonstration on `ProblemeJouet`; this demonstration is not the Part E experiment. |
| [`test_formules.py`](../tests/test_formules.py) | Checks formulas, operators, budgets, reproducibility and other algorithm invariants. |

### Main game formulas

For intersection/player `i` and candidate `g`, the local utility rewards low
delay and similar neighboring decisions:

`u_i = -D_i - alpha * sum_(j neighbor of i) ((g_i - g_j) / g_max)^2`.

The utility is normalized per player over the children of a generation.
Observed rewards are averaged by the strategy used (`-1`, `0`, `+1`); strategies
not used in that generation are completed using the weighted average reward.
The controller then applies:

`x_i(s) <- x_i(s) * (1 + eta * (pi_i(s) - pi_bar_i)) / Z_i`,

followed by the configured exploration floor and renormalization. Initially
each strategy has probability `1/3`.

The best-response sweep optimizes **local utility**, not necessarily global
`F`. Its effect on `F` is therefore not guaranteed for every problem. In
Part C's toy problem, each delay depends only on its own gene; the traffic
problem in Part E has interactions and simulation noise.

### Part C configurations and comparisons

The defaults in [`config.py`](../source/config.py) include population size 30,
budget 3000, tournament size 3, 2 elites, crossover probability 0.9,
`delta=5`, `alpha=0.5`, `eta=0.3`, exploration floor `eps0=0.02`, and a
best-response period of 10 generations. When no mutation rate is specified,
the code uses `1 / N`.

[`methodes.py`](../source/methodes.py) defines these Part E comparison
variants:

- `hybride`: replicator controller plus best-response sweeps.
- `replicateur_seul`: replicator controller without best-response sweeps.
- `uniforme`: fixed equal probabilities for the three mutation directions.
- `probability_matching`: adaptive strategy quality estimates.
- `unique_moins`, `unique_zero`, `unique_plus`: always use one direction.
  `unique_zero` is the no-mutation control.

## 3. Part E — existing experiments and results

Part E evaluates the methods on three traffic instances and four standard
continuous optimization benchmarks. Its experiment code is under
[`Partie_E_GitHub/Partie_E_GitHub/source/experiences/`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/);
the original results remain in
[`Partie_E_GitHub/Partie_E_GitHub/resultats/`](../Partie_E_GitHub/Partie_E_GitHub/resultats/).

### Part E experiment code

| File | Role |
| --- | --- |
| [`lancer_E.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/lancer_E.py) | Builds per-instance reference values and runs each method for each seed; writes `runs.csv`. The normal configuration uses 30 seeds. |
| [`instances.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/instances.py) | Defines the 7 instances, their budgets and step sizes, and the reference/threshold calculation. |
| [`runner.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/runner.py) | Executes one run and measures final true objective, threshold success, evaluations to threshold, CPU time, and generation count. |
| [`trafic.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/trafic.py) | Implements the noisy traffic-delay model, graph interactions, and noiseless score used to judge candidate solutions. |
| [`benchmarks.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/benchmarks.py) | Implements Rastrigin and Rosenbrock benchmark functions. |
| [`sensibilite.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/sensibilite.py) | Runs one-factor-at-a-time parameter tests and the paired hybrid-versus-uniform AG-parameter tests. |
| [`statistiques.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/statistiques.py) | Creates Part E's summary tables and paired Wilcoxon tests with Holm correction. |
| [`suivi.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/suivi.py) | Tracks noisy evaluations and the true score of the currently retained solution during a run. |

Traffic runs use stochastic delays; a run's seed controls both the algorithm
and traffic noise. The traffic score is evaluated without noise when the
retained solution is reported. Rastrigin and Rosenbrock are deterministic
benchmarks. Their implementation scales the usual benchmark values by the
dimension as noted in `benchmarks.py`.

### Existing experiment coverage and metrics

The supplied main results contain **1,470 rows**: 7 instances × 7 methods ×
30 seeds. The two sensitivity files contain 1,110 and 720 rows respectively;
their settings also have 30 seeds per group. The analysis script checks these
group counts before making figures.

`runs.csv` stores, for each run:

- `f_final`: the true objective of the solution selected by the run, where
  lower is better.
- `succes`: whether the run reached its instance-specific threshold.
- `evals_seuil`: the number of evaluations when the threshold was first
  reached; missing for a run that did not succeed.
- `temps_cpu`, `nb_evals`, `generations`: runtime and work counters.

The traffic thresholds are close to the estimated best value (1% of the gap
from the random-solution reference); benchmark thresholds use 5% of that gap.
This means success rates are not directly comparable as a measure of absolute
difficulty across different instances: each instance has its own threshold.

The existing Part E summaries additionally report the median evaluations to
success and ERT (expected running time, counting a failed run as consuming its
full budget). `wilcoxon.csv` contains paired comparisons by seed with Holm
multiple-test correction. These original files are left untouched.

The CSV results store run-level final measurements, not every intermediate
objective value. Although the code calculates a within-run trajectory,
`lancer_E.py` does not persist that trajectory in `runs.csv`. Consequently,
Part F does **not** draw a convergence-over-evaluations curve.

### Part E observations in the supplied results

These are descriptive observations from the 30-run samples, not claims that a
method is statistically superior:

- On each of the three traffic instances, the hybrid and replicator-only
  variants reached the threshold in all 30 runs. The uniform baseline did so
  in 30/30, 30/30 and 25/30 runs, respectively.
- On Rastrigin-10 and Rastrigin-30, none of the seven methods reached the
  defined success threshold in the supplied 30 runs.
- On Rosenbrock-10, the hybrid and replicator-only variants reached the
  threshold in all 30 runs; the uniform baseline did so in all 30 as well.
- On Rosenbrock-30, the hybrid, replicator-only and Probability Matching
  variants reached the threshold in all 30 runs; the uniform baseline did so
  in 26/30.

Use the per-instance plots and the original Wilcoxon/Holm table for further
comparison. Do not rank methods by pooling raw `F` values across instances:
the objective scales differ substantially.

## 4. Part F — this post-analysis

Part F reads the existing Part E CSVs and produces descriptive plots and
summary tables. It does not call `lancer_E.py` or `sensibilite.py`, change
algorithm settings, or manufacture additional run data.

### Generated figures

1. [`final_objective_by_method.png`](figures/final_objective_by_method.png) —
   seven small-multiple boxplots, one per instance, showing the distribution
   of final `F` for the seven methods. The orange line is the median, the green
   triangle is the mean, the box is the interquartile range, and circles mark
   boxplot outliers. Each instance has its own vertical scale because their
   objective magnitudes differ.
2. [`success_rate_heatmap.png`](figures/success_rate_heatmap.png) — methods
   against instances; each cell shows the percentage of runs that attained
   that instance's threshold. Darker green means a higher success rate.
3. [`sensitivity_parameters.png`](figures/sensitivity_parameters.png) —
   hybrid final objective mean ± one sample standard deviation while varying
   `alpha`, `eta`, `eps0`, best-response period, or `delta`, separately for
   the traffic 4×5 and Rastrigin-10 instances. These are one-factor-at-a-time
   experiments; the other settings remain at their defaults.
4. [`ag_parameter_comparison.png`](figures/ag_parameter_comparison.png) —
   hybrid versus uniform AG while varying mutation probability or population
   size, for the same two instances. Error bars show one sample standard
   deviation. The original seeds are paired between methods.

Error bars and boxplots visualize sample variation; they are not confidence
intervals or significance tests. For inferential claims, use the existing
Wilcoxon/Holm results and consider the experiment design and sample size.

### Generated tables

| Table | Contents |
| --- | --- |
| [`run_summary.csv`](tables/run_summary.csv) | Per instance and method: run count, best/mean/standard deviation of final objective, success percentage, median successful evaluation count, ERT, and mean CPU time. |
| [`success_rates.csv`](tables/success_rates.csv) | Compact per-instance success-rate table used by the heatmap. |
| [`sensitivity_summary.csv`](tables/sensitivity_summary.csv) | Per instance, parameter and value: run count, mean final objective and sample standard deviation. |
| [`ag_sensitivity_comparison.csv`](tables/ag_sensitivity_comparison.csv) | Paired hybrid/uniform means, standard deviations, and counts of which method had lower `F` for each AG setting. This is descriptive and is not a replacement for a significance test. |
| [`input_inventory.csv`](tables/input_inventory.csv) | Row counts and coverage of the three source CSVs. |

The derived main-run mean, standard deviation, best score and success rate
were cross-checked against the existing Part E `resume.csv`; their values
match (up to floating-point rounding). Files in `tables/` and `figures/` can
be regenerated using the Quick start command above.

## 5. Scope and remaining limitation

No original Part C or Part E source code, experiment result, or existing
README was modified. The new deliverable is confined to `partie_F/`.
Per-evaluation convergence data is not present in the supplied saved CSVs, so
that particular visualization would require a separately approved change to
the Part E logging/output—not an estimate or reconstructed curve.
