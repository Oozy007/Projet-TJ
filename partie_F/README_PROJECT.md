# Project walkthrough — Parts C, E and F

This document is a standalone overview of what the project does, how its main
code is organized, and what the saved experiment and analysis results mean.
It complements the more detailed
[`README.md`](README.md) in this folder.

## What is this project?

The project studies a **hybrid genetic algorithm (GA)** for minimizing an
objective made from local delays. The traffic interpretation assigns one
decision variable (a green-light duration) to each intersection. The
algorithm combines:

- Genetic search: select, recombine and mutate candidate solutions.
- A game-theoretic controller: learn which mutation direction works better
  for each decision variable.
- A best-response step: periodically try local changes for each variable.

The repository is arranged around three relevant parts:

| Part | Purpose |
| --- | --- |
| **C** | Implements the GA, mutation strategies, game controller and best-response sweep. Its `ProblemeJouet` is for testing the algorithm, not a traffic simulation. |
| **E** | Runs repeated experiments on traffic models and mathematical benchmarks, then stores run-level results and statistical comparisons. |
| **F** | Analyzes the already saved Part E CSV files, creating additional plots, descriptive tables and documentation. It does not rerun or alter the experiments. |

## Project layout

```text
source/                         Part C algorithm and toy problem
tests/                          Part C tests
Partie_E_GitHub/Partie_E_GitHub/
  source/experiences/            Part E experiment, traffic and benchmark code
  resultats/                     Existing Part E CSV and JSON results
  tests/                         Part E tests
partie_F/                        This analysis, its generated outputs and guides
docs/                            Project documents supplied with the repository
```

## Part C — how the algorithm works

### Candidate and objective

A candidate is a vector `g = (g_1, ..., g_N)`. In the traffic interpretation,
`g_i` is an intersection's green duration. Each problem returns local delays
`D_i`; the algorithm minimizes their weighted sum:

`F(g) = sum_i poids_i * D_i(g)`.

The algorithm is written against the `Probleme` interface, so a problem
provides its number of variables, bounds, graph and a method to evaluate
delays. Part C's `ProblemeJouet` is a deterministic artificial problem used
for demonstrations and tests. The traffic implementation used in Part E is
separate.

### One generation of search

The main loop in `algorithme_genetique.py` does the following until its
simulation budget runs out:

1. **Initialize** a population of candidate vectors uniformly within bounds.
2. **Select parents** with tournaments, preferring the lower objective.
3. **Crossover** parents using one-point, two-point or uniform crossover.
4. **Mutate genes** with probability `p_mutation`. A mutated gene draws a
   strategy `s` from `{-1, 0, +1}` and adds `s * delta`, clipping to its
   allowed range.
5. **Evaluate children** and calculate local utilities.
6. **Learn mutation probabilities** using the replicator controller.
7. In the hybrid method, **perform a best-response sweep** every configured
   number of generations.
8. **Keep the best population members** using elitist replacement.

Every evaluation counts against the configured budget. The evaluator also
keeps the best solution it has seen.

### What those steps look like in the actual Part C code

The following excerpts are from the existing files, with explanations of
what each line accomplishes. They are illustrative excerpts, not replacement
implementations.

#### 1. Count evaluations and save the best candidate

In [`source/algorithme_genetique.py`](../source/algorithme_genetique.py),
`Evaluateur` is the gate through which candidate evaluations pass:

```python
def __call__(self, g):
    if self.nb >= self.budget:
        return None
    self.nb += 1
    f, d = self.probleme.evaluer(g)
    if f < self.meilleur_f:
        self.meilleur_f, self.meilleur_g = f, g.copy()
    return f, d
```

- If the budget is used up, return `None` and do not call the problem again.
- Otherwise increment the counter and calculate objective `f` and delays `d`.
- If this is the best `f` so far, save both its score and a **copy** of `g`.
  The copy matters: later population operations modify arrays, and the saved
  best solution must not change with them.
- Return `(f, d)` so the genetic algorithm can use both the overall score and
  local delays.

#### 2. Create and score the initial population

`executer(...)` makes a seeded random number generator, determines the
per-gene mutation probability, then creates the first population:

```python
rng = np.random.default_rng(graine)
evaluer = Evaluateur(probleme, cfg.budget)
p_m = 1 / probleme.n if cfg.p_mutation is None else cfg.p_mutation

pop = rng.uniform(
    probleme.g_min, probleme.g_max,
    size=(cfg.taille_pop, probleme.n)
)
resultats = [evaluer(g) for g in pop]
fit = np.array([r[0] for r in resultats])
ret = np.array([r[1] for r in resultats])
```

`pop` has shape `(population size, number of decision variables)`. `fit`
stores one global objective per candidate; `ret` stores its vector of local
delays. Using the same seed reproduces the algorithm's random choices. In
Part E, the traffic-noise seed is set separately by the experiment runner.

#### 3. Make children: selection, crossover and mutation

Inside each generation, the code repeats this for each child:

```python
p1 = pop[tournoi(fit, cfg.taille_tournoi, rng)]
p2 = pop[tournoi(fit, cfg.taille_tournoi, rng)]
base = croiser(p1, p2, rng) if rng.random() < cfg.p_croisement else p1
enfant, strategie = muter(
    base, controleur.x, p_m, cfg.delta,
    probleme.g_min, probleme.g_max, rng
)
```

`tournoi` randomly samples candidate indices and returns the one with the
smallest `fit`. Crossover is attempted with probability `p_croisement`;
otherwise the first selected parent is copied/used as the starting solution.
`muter` then makes an independent probability test for every gene. The
controller's `x[i]` supplies that gene's probabilities for `-1`, `0` and
`+1`. The returned `strategie` records what was sampled, or marks a gene as
not mutated. The algorithm keeps these records because the game controller
needs to learn which strategy produced which rewards.

The crossover functions in
[`source/croisement.py`](../source/croisement.py) work as follows:

- `un_point`: choose a cut and copy the first section from parent 1 and the
  remaining section from parent 2.
- `deux_points`: choose two cuts and copy the segment between them from
  parent 2; short chromosomes fall back to one-point crossover.
- `uniforme`: independently choose each gene from either parent with equal
  probability.

#### 4. Evaluate children and update the game

The child vectors are passed through `Evaluateur`; then the game code sees
their decisions, local delays, and the strategy records:

```python
resultats = [evaluer(g) for g in enfants]
fit_e = np.array([r[0] for r in resultats])
ret_e = np.array([r[1] for r in resultats])

u = jeu.gains(
    enfants, ret_e, probleme.adjacence, cfg.alpha, probleme.g_max
)
pi = jeu.gains_par_strategie(
    utilise, jeu.normaliser(u, cfg.eps_norm)
)
controleur.mettre_a_jour(pi)
```

`u` contains one local utility per child and gene. `normaliser` rescales each
gene's rewards among the children of this generation. `gains_par_strategie`
groups those normalized rewards by the direction actually selected; it
returns a `pi[i, s]` average for each gene `i` and strategy `s`. Finally, the
controller adjusts the probabilities that will be used to mutate the next
generation.

#### 5. Optional best-response sweep and population replacement

For the hybrid method, the sweep runs every `cfg.periode_mr` generations. The
algorithm compares the best parent with the best child and sweeps the better
one:

```python
if meilleure_reponse and t % cfg.periode_mr == 0:
    if fit_e.min() <= fit.min():
        groupe, f_grp, d_grp = enfants, fit_e, ret_e
    else:
        groupe, f_grp, d_grp = pop, fit, ret
    b = int(np.argmin(f_grp))
    groupe[b], f_grp[b], d_grp[b] = balayage(
        groupe[b].copy(), f_grp[b], d_grp[b].copy(),
        probleme, evaluer, cfg
    )
```

The sweep's new evaluations also use `Evaluateur`, so they consume the same
budget. A complete sweep tries at most two non-zero directions per gene (at
most `2*N` extra evaluations). It optimizes local utility, so it can return a
candidate whose global `F` is higher; the evaluator separately preserves
the best global `F` it has ever measured.

The next population is built using:

```python
pop, fit, ret = remplacement_elitiste(
    (pop, fit, ret), (enfants, fit_e, ret_e),
    cfg.nb_elites, cfg.taille_pop
)
```

The replacement function protects the best configured number of parents,
then fills the remaining slots with the best children. If the last
generation has fewer children because the evaluation budget is nearly
exhausted, the function fills any remaining spots with the best non-elite
parents. This is how the loop can stop exactly at the budget.

#### 6. The game functions in `jeu.py`

The implementation vectorizes calculations over all children. In
[`source/jeu.py`](../source/jeu.py), neighbor disagreement is calculated by
broadcasting the candidate vectors into pairwise differences and multiplying
by the adjacency matrix:

```python
ecarts = (population[:, :, None] - population[:, None, :]) / g_max
couplage = (ecarts ** 2 * adjacence).sum(axis=2)
return -retards - alpha * couplage
```

The first array axis is the child; the next two axes compare every pair of
genes. The adjacency matrix makes non-neighbor terms zero. Squared
differences make the penalty nonnegative; negative delay and penalty are
combined because the controller maximizes utility while the GA minimizes
`F`.

The probability update is implemented in two steps:

```python
nouveau = x * (1.0 + eta * (pi - pi_bar[:, None]))
return nouveau / nouveau.sum(axis=1, keepdims=True)
```

Each old strategy probability is multiplied by one plus its learning-rate
scaled reward advantage, then divided by the row sum so each player's
probabilities sum to one. Before this update, `completer_gains` replaces
missing rewards for unused strategies with the weighted average reward. The
controller finally applies the exploration floor:

```python
x = np.maximum(x, eps0)
return x / x.sum(axis=1, keepdims=True)
```

The floor is applied before renormalization; after renormalization an entry
can therefore be slightly below `eps0`.

#### 7. The remaining Part C components

- [`source/selection.py`](../source/selection.py): `tournoi` samples indices
  with `rng.integers` and returns the index with the lowest score.
  `remplacement_elitiste` sorts candidates by score and protects top parents.
- [`source/mutation.py`](../source/mutation.py): defines the strategy array
  `[-1, 0, 1]`; `muter` uses `rng.random(len(g)) < p_m` to select genes,
  draws a strategy from `x[i]`, and uses `np.clip` to enforce bounds. A
  sampled `0` is still recorded as an applied strategy, though it does not
  change the gene.
- [`source/config.py`](../source/config.py): the `Config` dataclass stores
  all settings and `__post_init__` raises `ValueError` for invalid
  combinations, such as a budget smaller than the initial population.
- [`source/references.py`](../source/references.py): `MelangeUniforme`
  leaves equal probabilities unchanged. `OperateurUnique` puts all
  probability on one strategy. `ProbabilityMatching` updates a quality `q`
  for strategies used and converts qualities into probabilities with a
  minimum probability.
- [`source/methodes.py`](../source/methodes.py): `METHODES` pairs each name
  with a controller factory and a boolean indicating whether to enable the
  sweep. `lancer(...)` creates that controller and calls the common
  `executer(...)` loop. Thus all comparison methods share the same GA and
  evaluation budget; the controller and sweep are the differences being
  tested.
- [`source/main.py`](../source/main.py): creates the toy problem, runs each
  method under multiple seeds, and prints mean and standard deviation. It is
  a demonstration only, not the Part E data-generation command.

### Game controller

For each candidate and each decision maker `i`, the code calculates a local
utility:

`u_i = -D_i - alpha * sum_(j neighbor of i) ((g_i - g_j) / g_max)^2`.

Lower delay improves utility; the second term penalizes differences from
neighbors. Rewards are normalized for each player, averaged by the mutation
strategy used, and fed to the replicator update. Each player keeps a
probability distribution over `-1`, `0` and `+1`. The update raises the
probability of strategies with above-average rewards and lowers the
probability of below-average ones. An exploration floor prevents strategies
from being removed too easily.

The best-response sweep tries a positive and negative step for each gene and
keeps a trial only if that gene's utility strictly improves. Because this
criterion is local utility rather than the global objective, the sweep is not
guaranteed to improve global `F` on every problem.

### Part C code map

| File | Responsibility |
| --- | --- |
| [`source/algorithme_genetique.py`](../source/algorithme_genetique.py) | Evaluation-budget counter and full GA loop. |
| [`source/probleme.py`](../source/probleme.py) | Problem interface, weighted objective and toy problem. |
| [`source/config.py`](../source/config.py) | Defaults and validation for population, budget, learning and mutation parameters. |
| [`source/selection.py`](../source/selection.py) | Tournament selection and elitist replacement. |
| [`source/croisement.py`](../source/croisement.py) | Three crossover operators. |
| [`source/mutation.py`](../source/mutation.py) | Directional mutation and records of which strategy was used. |
| [`source/jeu.py`](../source/jeu.py) | Local utility, reward normalization and replicator probabilities. |
| [`source/meilleure_reponse.py`](../source/meilleure_reponse.py) | Sequential local best-response search. |
| [`source/references.py`](../source/references.py) | Uniform, Probability Matching and fixed-direction controllers. |
| [`source/methodes.py`](../source/methodes.py) | Names and assembly of the seven tested methods. |
| [`source/main.py`](../source/main.py) | Small demonstration on the toy problem. |
| [`tests/test_formules.py`](../tests/test_formules.py) | Formula, budget, reproducibility and operator tests. |

The default configuration includes a population of 30, evaluation budget
3000, tournament size 3, 2 elites, crossover probability 0.9, mutation step
5, `alpha=0.5`, `eta=0.3`, exploration floor `eps0=0.02` and best-response
period 10. If no mutation probability is supplied, the algorithm uses `1/N`.

The seven methods are:

- `hybride`: replicator controller and best-response sweeps.
- `replicateur_seul`: replicator controller without the sweep, an ablation.
- `uniforme`: fixed equal probabilities for the three strategies.
- `probability_matching`: adaptive strategy quality estimates.
- `unique_moins`, `unique_zero`, `unique_plus`: always use one direction;
  `unique_zero` is the no-mutation control.

## Part E — experiments, code and saved data

Part E builds on the common Part C loop by wrapping it with experiment
instances, multiple seeds, and result tracking.

### Part E code, step by step

[`experiences/lancer_E.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/lancer_E.py)
first calculates reference values and success thresholds, then runs the
Cartesian product of instances, methods and seeds. Its core loop is:

```python
for nom in INSTANCES:
    f_et, f_al = references(nom)
    refs[nom] = {
        "f_etoile": f_et,
        "f_alea": f_al,
        "seuil": seuil_succes(nom, f_et, f_al),
    }
json.dump(refs, open(os.path.join(DOSSIER, "references.json"), "w"), indent=2)

for nom in INSTANCES:
    for methode in METHODES:
        for graine in range(nb_graines):
            ligne, _, _ = une_execution(
                nom, methode, graine, refs[nom]["seuil"]
            )
            lignes.append(ligne)
        pd.DataFrame(lignes).to_csv(
            os.path.join(DOSSIER, "runs.csv"), index=False
        )
```

The usual run count is 30 seeds per method and instance; `--rapide` uses
three. It writes one row per run to `runs.csv`, and stores reference scores
and thresholds in `references.json`. The source writes the current collected
rows after each method finishes, so an interrupted experiment can leave a
partial CSV; the supplied saved CSV has been checked to contain 30 seeds in
every main experiment group.

### What happens during one Part E run

[`experiences/runner.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/runner.py)
constructs the selected problem and configuration, resets the traffic-noise
generator, wraps the problem with `Suivi`, and invokes the chosen Part C
method:

```python
probleme, cfg = construire(nom_instance, **surcharge)
probleme.reinitialiser(10_000 + graine)
suivi = Suivi(probleme)
res = lancer(methode, suivi, cfg, graine=graine)
traj = suivi.trajectoire()
atteint = np.flatnonzero(traj <= seuil)
```

`Suivi` keeps the original problem interface but records both the measured
score and the noise-free score on every evaluation. Its `trajectoire()`
identifies which candidate would be retained by the algorithm (minimum
**observed** score so far), then reports that candidate's true score. This
avoids reporting the lowest random noisy measurement as though it were a
true improvement.

The runner constructs a result row with `f_final = traj[-1]`, a success flag,
first evaluation count at or under the threshold, CPU time, evaluation count
and generation count. It also returns `traj` sampled every 50 evaluations
and the controller's strategy-history array. The launcher currently discards
those two returned objects (`ligne, _, _`) instead of saving them. That is
why the provided run-level CSVs cannot support a full convergence plot.

### Part E problem definitions and statistics

- `instances.py` sets budgets and mutation steps: traffic instances use 3000
  evaluations; the benchmarks use 5000. It estimates the traffic reference
  with bounded multi-start L-BFGS-B and defines benchmark optimum as zero.
- `trafic.py` builds a line/grid adjacency graph, calculates traffic delays
  using cycle and flow parameters, and adds multiplicative log-normal noise
  for measured evaluations. A fixed run seed makes that noise reproducible.
- `benchmarks.py` implements Rastrigin and Rosenbrock. The per-variable
  delay vector is multiplied by `n`, then the problem's equal weights average
  the entries; the resulting `F` corresponds to the standard aggregate
  benchmark function.
- `sensibilite.py` runs the hybrid method with one parameter varied at a time
  (`alpha`, `eta`, exploration floor, best-response period and step size).
  Its AG sensitivity experiment varies mutation probability and population
  size for both hybrid and uniform methods using the same seeds.
- `statistiques.py` calculates mean, sample standard deviation, success
  rates, median evaluations to success and ERT. It uses paired Wilcoxon
  signed-rank tests by seed, then Holm adjustment to control family-wise
  error across the tested comparisons. These statistical calculations are
  separate from Part F's descriptive post-analysis.

### Part E experiments and saved data

Part E tests three traffic networks and four mathematical benchmarks:

- Traffic: a 10-intersection line and 4×5 and 5×6 grids.
- Benchmarks: Rastrigin and Rosenbrock with 10 and 30 variables each.

The traffic code models local delays and interactions between neighboring
intersections. Its measured delays include random noise; a separate
noise-free score is used when reporting the retained solution. Rastrigin and
Rosenbrock are deterministic optimization benchmarks.

### Experiment code map

| File | Responsibility |
| --- | --- |
| [`experiences/lancer_E.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/lancer_E.py) | Runs each method and seed on each instance and writes the main run results. |
| [`experiences/instances.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/instances.py) | Instance definitions, budgets, reference scores and success thresholds. |
| [`experiences/runner.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/runner.py) | Executes one run and collects objective, success, evaluation count and CPU-time metrics. |
| [`experiences/trafic.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/trafic.py) | Traffic graph and noisy/noise-free delay model. |
| [`experiences/benchmarks.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/benchmarks.py) | Rastrigin and Rosenbrock definitions. |
| [`experiences/sensibilite.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/sensibilite.py) | Tests selected algorithm parameters, including a hybrid/uniform comparison. |
| [`experiences/statistiques.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/statistiques.py) | Summary statistics and paired Wilcoxon tests with Holm correction. |
| [`experiences/suivi.py`](../Partie_E_GitHub/Partie_E_GitHub/source/experiences/suivi.py) | Tracks noisy evaluations and the corresponding true score of the retained solution. |

### What the result columns mean

The existing `runs.csv` contains **1,470 rows**: 7 instances × 7 methods × 30
seeds. Each row represents one independent run.

- `f_final`: final noise-free objective of the solution retained by that run;
  smaller is better.
- `succes`: whether the run reached that instance's threshold.
- `evals_seuil`: evaluations taken to first reach the threshold; blank on
  unsuccessful runs.
- `temps_cpu`: measured CPU time.
- `nb_evals`: number of objective evaluations.
- `generations`: completed GA generations.

The traffic success threshold is defined using 1% of the gap between the
estimated best score and a random-solution reference. For the benchmarks the
gap fraction is 5%. Because each instance has its own threshold and objective
scale, compare results within an instance rather than pooling raw objective
values across all instances.

The original result folder also contains:

- `resume.csv`: per-instance/method descriptive summaries.
- `wilcoxon.csv`: paired method comparisons, with Holm-adjusted p-values.
- `sensibilite.csv` and `sensibilite_ag.csv`: run-level sensitivity results.
- `sensibilite_resume.csv` and `sensibilite_ag_resume.csv`: their summaries.
- `references.json`: reference scores and success thresholds.

In the supplied runs, all methods reached the success threshold in none of
the 30 Rastrigin-10 or Rastrigin-30 runs. The hybrid and replicator-only
methods reached the threshold in all 30 runs on each traffic instance.
These are descriptive outcomes; use the original statistical tests before
making claims about significance.

## Part F — analysis made from the saved results

Part F is deliberately a separate analysis layer. The script
[`analyse_partie_F.py`](analyse_partie_F.py) reads the three run-level CSVs
for the main experiment and sensitivity experiments. It verifies that the
main data has 30 distinct seeds per instance/method and that sensitivity
groups have their expected seed counts. It then writes the following.

### What the Part F script actually does

The script is organized as a small data pipeline. It first derives paths from
the script location, so it can be launched from the project root without
hard-coded machine-specific absolute paths:

```python
ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "Partie_E_GitHub" / "Partie_E_GitHub" / "resultats"
OUTPUT = Path(__file__).resolve().parent
FIGURES = OUTPUT / "figures"
TABLES = OUTPUT / "tables"
```

Its helper functions have these concrete jobs:

| Function | What it reads or calculates |
| --- | --- |
| `read_csv(name, required_columns)` | Opens one original result CSV and raises a clear error if the file or a required column is missing. |
| `check_main_data(runs)` | Checks the expected seven methods and verifies 30 distinct seeds for every instance/method pair. |
| `check_sensitivity_data(...)` | Checks 30 seeds per sensitivity setting; verifies the AG sensitivity data contains exactly `hybride` and `uniforme`. |
| `summarize_runs(runs)` | Groups runs by instance and method and calculates best, mean, sample standard deviation, success percentage, median evaluations to success, ERT and average CPU time. |
| `summarize_sensitivity(data)` | Groups one-factor-at-a-time results by instance, parameter and value and calculates run count, mean and standard deviation. |
| `summarize_ag_sensitivity(data)` | Pairs hybrid and uniform results by seed and reports both means/spreads and the number of seeds on which each had lower `F`. |
| `plot_final_objectives(...)` | Draws a boxplot panel for each instance, keeping instances separate because their objective scales differ. |
| `plot_success_heatmap(...)` | Pivots success percentages into method-by-instance cells and labels each cell with its percentage. |
| `plot_sensitivity(...)` | Draws mean final objective against each tested value, with one-standard-deviation error bars. |
| `plot_ag_sensitivity(...)` | Draws the same parameter comparisons for both hybrid and uniform methods. |

For example, the ERT calculation in `summarize_runs` uses the observed
evaluation count for successful runs and charges a failed run its full
evaluation budget:

```python
successful = group["evals_seuil"].dropna()
ert = (
    (successful.sum() + (len(group) - len(successful)) * budget)
    / len(successful)
    if len(successful)
    else np.nan
)
```

If a group has no successful runs, ERT is undefined and is stored as `NaN`;
it is not replaced with a made-up value. The script's `main()` makes the
output folders, reads and validates the three inputs, writes five derived
CSV tables, and calls the four plotting functions. It does not import the
Part C algorithm, run a simulation, or write into the Part E results folder.

    The plotting functions calculate descriptive means and standard deviations
    from the raw runs. For example, in the sensitivity chart:

    ```python
    stats = group.groupby("valeur")["f_final"].agg(["mean", "std"]).sort_index()
    ax.errorbar(
        stats.index,
        stats["mean"],
        yerr=stats["std"],
        marker="o",
        capsize=3,
    )
    ```

    Each plotted point is the average final objective at one tested parameter
    value; the vertical bar is plus/minus one sample standard deviation. This is
    descriptive spread, not a confidence interval. The heatmap uses a different
    calculation: it pivots the `taux_succes_pct` column into a method-by-instance
    matrix and labels every cell with its percentage. The boxplot uses the
    individual `f_final` values, so it displays distribution and outliers rather
    than only the mean.

### Figures

- [`final_objective_by_method.png`](figures/final_objective_by_method.png):
  boxplots show the spread of final objective values per method and instance.
  The center line is the median, the triangle is the mean, the box is the
  middle 50% of values, and circles identify outliers.
- [`success_rate_heatmap.png`](figures/success_rate_heatmap.png): shows the
  percentage of runs that attained the instance-specific threshold.
- [`sensitivity_parameters.png`](figures/sensitivity_parameters.png): shows
  the hybrid method's mean final score while changing one parameter at a time
  (`alpha`, `eta`, `eps0`, best-response period or `delta`). Error bars are
  one sample standard deviation.
- [`ag_parameter_comparison.png`](figures/ag_parameter_comparison.png):
  compares hybrid and uniform AG as mutation probability and population size
  vary, using matched seeds. Error bars are one sample standard deviation.

The plots use independent instance scales where needed; objective magnitudes
vary substantially between traffic and benchmark problems. Error bars are
descriptive sample variation, not confidence intervals.

### Tables

- [`run_summary.csv`](tables/run_summary.csv): per-method final-score
  summaries, success rates, evaluations-to-threshold, ERT and CPU time.
- [`success_rates.csv`](tables/success_rates.csv): compact success-rate data
  for the heatmap.
- [`sensitivity_summary.csv`](tables/sensitivity_summary.csv): mean and
  standard deviation at each sensitivity setting.
- [`ag_sensitivity_comparison.csv`](tables/ag_sensitivity_comparison.csv):
  paired descriptive hybrid/uniform comparisons for each AG setting.
- [`input_inventory.csv`](tables/input_inventory.csv): source CSV row counts
  and coverage.

The main-run summary was checked against Part E's original `resume.csv`.
No original Part C or Part E source code, experiment result or README was
changed to create Part F.

The saved CSVs do not contain the full per-evaluation trajectory for every
run. Part E's code computes trajectory data during execution, but its main
launcher does not save that data in `runs.csv`. Therefore this analysis does
not invent or plot a convergence curve.

## How to run

### Regenerate the Part F analysis

From the project root:

```powershell
python .\partie_F\analyse_partie_F.py
```

This reads the existing results and recreates the Part F figures and tables.
It does not launch new experiments.

### Run the tests

From the project root, Part C tests can be run with the source folder on
Python's import path:

```powershell
$env:PYTHONPATH = "$PWD\source"
python -m unittest discover tests -v
```

For Part E tests:

```powershell
$env:PYTHONPATH = "$PWD\source"
Push-Location .\Partie_E_GitHub\Partie_E_GitHub\source
python -m unittest discover ..\tests -v
Pop-Location
```

Part E experiment commands are documented in
[`README_section_partie_E.md`](../Partie_E_GitHub/Partie_E_GitHub/README_section_partie_E.md).
Those commands rerun experiments and can take several minutes; they are not
needed to regenerate Part F.
