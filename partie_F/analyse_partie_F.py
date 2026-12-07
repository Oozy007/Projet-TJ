"""Analyse des resultats existants de la partie E, sans relancer les experiences."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
RESULTS = (
    ROOT
    / "Partie_E_GitHub"
    / "Partie_E_GitHub"
    / "resultats"
)
OUTPUT = Path(__file__).resolve().parent
FIGURES = OUTPUT / "figures"
TABLES = OUTPUT / "tables"

METHOD_ORDER = [
    "hybride",
    "replicateur_seul",
    "uniforme",
    "probability_matching",
    "unique_moins",
    "unique_zero",
    "unique_plus",
]


def read_csv(name, required_columns):
    path = RESULTS / name
    if not path.is_file():
        raise FileNotFoundError(f"Fichier de resultats manquant : {path}")
    data = pd.read_csv(path)
    missing = set(required_columns) - set(data.columns)
    if missing:
        raise ValueError(f"{name} ne contient pas les colonnes : {sorted(missing)}")
    return data


def check_main_data(runs):
    instances = list(dict.fromkeys(runs["instance"]))
    methods = list(dict.fromkeys(runs["methode"]))
    if methods != METHOD_ORDER:
        raise ValueError(
            "Les methodes ou leur ordre ne correspondent pas aux resultats attendus : "
            f"{methods}"
        )
    counts = runs.groupby(["instance", "methode"])["graine"].nunique()
    if counts.empty or not (counts == 30).all():
        raise ValueError(
            "Le jeu principal doit avoir exactement 30 graines distinctes "
            "par couple instance/methode."
        )
    return instances


def check_sensitivity_data(sensitivity, ag_sensitivity):
    sensitivity_counts = sensitivity.groupby(
        ["instance", "parametre", "valeur"]
    )["graine"].nunique()
    if sensitivity_counts.empty or not (sensitivity_counts == 30).all():
        raise ValueError(
            "La sensibilite standard doit contenir 30 graines par reglage."
        )

    ag_counts = ag_sensitivity.groupby(
        ["instance", "parametre", "valeur", "methode"]
    )["graine"].nunique()
    if ag_counts.empty or not (ag_counts == 30).all():
        raise ValueError(
            "La sensibilite AG doit contenir 30 graines par reglage et methode."
        )
    methods = set(ag_sensitivity["methode"])
    if methods != {"hybride", "uniforme"}:
        raise ValueError(
            "La sensibilite AG doit comparer exactement hybride et uniforme."
        )


def summarize_runs(runs):
    rows = []
    for (instance, method), group in runs.groupby(
        ["instance", "methode"], sort=False
    ):
        successful = group["evals_seuil"].dropna()
        budget = int(group["nb_evals"].max())
        ert = (
            (successful.sum() + (len(group) - len(successful)) * budget)
            / len(successful)
            if len(successful)
            else np.nan
        )
        rows.append(
            {
                "instance": instance,
                "methode": method,
                "n_runs": len(group),
                "meilleur_f_final": group["f_final"].min(),
                "moyenne_f_final": group["f_final"].mean(),
                "ecart_type_f_final": group["f_final"].std(ddof=1),
                "taux_succes_pct": 100 * group["succes"].mean(),
                "mediane_evaluations_au_seuil": successful.median(),
                "ERT_evaluations": ert,
                "temps_cpu_moyen_s": group["temps_cpu"].mean(),
            }
        )
    return pd.DataFrame(rows)


def summarize_sensitivity(data):
    return (
        data.groupby(
            ["instance", "parametre", "valeur"], sort=False, as_index=False
        )["f_final"]
        .agg(n_runs="count", moyenne_f_final="mean", ecart_type_f_final="std")
        .sort_values(["instance", "parametre", "valeur"])
    )


def summarize_ag_sensitivity(data):
    rows = []
    for (instance, parameter, value), group in data.groupby(
        ["instance", "parametre", "valeur"], sort=False
    ):
        pivot = group.pivot(index="graine", columns="methode", values="f_final")
        rows.append(
            {
                "instance": instance,
                "parametre": parameter,
                "valeur": value,
                "n_graines_appariees": len(pivot.dropna()),
                "hybride_moyenne": pivot["hybride"].mean(),
                "hybride_ecart_type": pivot["hybride"].std(ddof=1),
                "uniforme_moyenne": pivot["uniforme"].mean(),
                "uniforme_ecart_type": pivot["uniforme"].std(ddof=1),
                "hybride_meilleur_n": int(
                    (pivot["hybride"] < pivot["uniforme"]).sum()
                ),
                "egalite_n": int(
                    (pivot["hybride"] == pivot["uniforme"]).sum()
                ),
                "uniforme_meilleur_n": int(
                    (pivot["hybride"] > pivot["uniforme"]).sum()
                ),
            }
        )
    return pd.DataFrame(rows).sort_values(["instance", "parametre", "valeur"])


def write_inventory(runs, sensitivity, ag_sensitivity):
    rows = [
        {
            "fichier_source": "runs.csv",
            "lignes": len(runs),
            "instances": runs["instance"].nunique(),
            "methodes": runs["methode"].nunique(),
            "graines_distinctes_max": int(runs["graine"].nunique()),
        },
        {
            "fichier_source": "sensibilite.csv",
            "lignes": len(sensitivity),
            "instances": sensitivity["instance"].nunique(),
            "methodes": sensitivity["methode"].nunique(),
            "graines_distinctes_max": int(sensitivity["graine"].nunique()),
        },
        {
            "fichier_source": "sensibilite_ag.csv",
            "lignes": len(ag_sensitivity),
            "instances": ag_sensitivity["instance"].nunique(),
            "methodes": ag_sensitivity["methode"].nunique(),
            "graines_distinctes_max": int(ag_sensitivity["graine"].nunique()),
        },
    ]
    return pd.DataFrame(rows)


def plot_final_objectives(runs, instances):
    fig, axes = plt.subplots(4, 2, figsize=(18, 19))
    axes = axes.flatten()
    for ax, instance in zip(axes, instances):
        subset = runs[runs["instance"] == instance]
        values = [
            subset.loc[subset["methode"] == method, "f_final"].dropna().to_numpy()
            for method in METHOD_ORDER
        ]
        box = ax.boxplot(values, patch_artist=True, showmeans=True)
        for patch in box["boxes"]:
            patch.set_facecolor("#8db7d7")
        ax.set_title(instance.replace("_", " "))
        ax.set_ylabel("Final objective F (lower is better)")
        ax.set_xticks(range(1, len(METHOD_ORDER) + 1))
        ax.set_xticklabels(METHOD_ORDER, rotation=35, ha="right", fontsize=8)
        ax.grid(axis="y", alpha=0.25)
    for ax in axes[len(instances) :]:
        ax.set_visible(False)
    fig.suptitle("Part E — final objective by method (30 runs per group)", fontsize=16)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(FIGURES / "final_objective_by_method.png", dpi=180)
    plt.close(fig)


def plot_success_heatmap(summary, instances):
    matrix = (
        summary.pivot(index="methode", columns="instance", values="taux_succes_pct")
        .reindex(index=METHOD_ORDER, columns=instances)
    )
    fig, ax = plt.subplots(figsize=(13, 6))
    image = ax.imshow(matrix.to_numpy(), cmap="YlGn", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(instances)))
    ax.set_xticklabels(instances, rotation=30, ha="right")
    ax.set_yticks(range(len(METHOD_ORDER)))
    ax.set_yticklabels(METHOD_ORDER)
    for row in range(matrix.shape[0]):
        for col in range(matrix.shape[1]):
            value = matrix.iloc[row, col]
            ax.text(col, row, f"{value:.0f}%", ha="center", va="center", fontsize=8)
    ax.set_title("Part E — success rate at the instance-specific threshold")
    fig.colorbar(image, ax=ax, label="Successful runs (%)")
    fig.tight_layout()
    fig.savefig(FIGURES / "success_rate_heatmap.png", dpi=180)
    plt.close(fig)


def plot_sensitivity(data, instances):
    parameters = list(dict.fromkeys(data["parametre"]))
    fig, axes = plt.subplots(
        len(instances),
        len(parameters),
        figsize=(4.3 * len(parameters), 4.2 * len(instances)),
        squeeze=False,
    )
    for row, instance in enumerate(instances):
        for col, parameter in enumerate(parameters):
            ax = axes[row, col]
            group = data[
                (data["instance"] == instance) & (data["parametre"] == parameter)
            ]
            stats = (
                group.groupby("valeur")["f_final"]
                .agg(["mean", "std"])
                .sort_index()
            )
            ax.errorbar(
                stats.index,
                stats["mean"],
                yerr=stats["std"],
                marker="o",
                capsize=3,
                color="#236b8e",
            )
            ax.set_title(f"{instance.replace('_', ' ')}\n{parameter}")
            ax.set_xlabel(parameter)
            ax.set_ylabel("Final objective F")
            ax.grid(alpha=0.25)
    fig.suptitle(
        "Part E — one-factor-at-a-time sensitivity (mean ± 1 SD, hybrid method)",
        fontsize=15,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(FIGURES / "sensitivity_parameters.png", dpi=180)
    plt.close(fig)


def plot_ag_sensitivity(data, instances):
    parameters = list(dict.fromkeys(data["parametre"]))
    fig, axes = plt.subplots(
        len(instances),
        len(parameters),
        figsize=(5.5 * len(parameters), 4.4 * len(instances)),
        squeeze=False,
    )
    colors = {"hybride": "#236b8e", "uniforme": "#d97941"}
    for row, instance in enumerate(instances):
        for col, parameter in enumerate(parameters):
            ax = axes[row, col]
            group = data[
                (data["instance"] == instance) & (data["parametre"] == parameter)
            ]
            for method in ("hybride", "uniforme"):
                method_data = group[group["methode"] == method]
                stats = (
                    method_data.groupby("valeur")["f_final"]
                    .agg(["mean", "std"])
                    .sort_index()
                )
                ax.errorbar(
                    stats.index,
                    stats["mean"],
                    yerr=stats["std"],
                    marker="o",
                    capsize=3,
                    label=method,
                    color=colors[method],
                )
            ax.set_title(f"{instance.replace('_', ' ')}\n{parameter}")
            ax.set_xlabel(parameter)
            ax.set_ylabel("Final objective F")
            ax.grid(alpha=0.25)
            ax.legend()
    fig.suptitle(
        "Part E — hybrid versus uniform AG under varied AG settings (mean ± 1 SD)",
        fontsize=15,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(FIGURES / "ag_parameter_comparison.png", dpi=180)
    plt.close(fig)


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)

    runs = read_csv(
        "runs.csv",
        [
            "instance",
            "methode",
            "graine",
            "f_final",
            "succes",
            "evals_seuil",
            "temps_cpu",
            "nb_evals",
        ],
    )
    sensitivity = read_csv(
        "sensibilite.csv",
        ["instance", "methode", "graine", "f_final", "parametre", "valeur"],
    )
    ag_sensitivity = read_csv(
        "sensibilite_ag.csv",
        ["instance", "methode", "graine", "f_final", "parametre", "valeur"],
    )
    instances = check_main_data(runs)
    check_sensitivity_data(sensitivity, ag_sensitivity)

    summary = summarize_runs(runs)
    sensitivity_summary = summarize_sensitivity(sensitivity)
    ag_summary = summarize_ag_sensitivity(ag_sensitivity)
    summary.to_csv(TABLES / "run_summary.csv", index=False)
    summary[["instance", "methode", "n_runs", "taux_succes_pct"]].to_csv(
        TABLES / "success_rates.csv", index=False
    )
    sensitivity_summary.to_csv(TABLES / "sensitivity_summary.csv", index=False)
    ag_summary.to_csv(TABLES / "ag_sensitivity_comparison.csv", index=False)
    write_inventory(runs, sensitivity, ag_sensitivity).to_csv(
        TABLES / "input_inventory.csv", index=False
    )

    plot_final_objectives(runs, instances)
    plot_success_heatmap(summary, instances)
    plot_sensitivity(sensitivity, list(dict.fromkeys(sensitivity["instance"])))
    plot_ag_sensitivity(
        ag_sensitivity, list(dict.fromkeys(ag_sensitivity["instance"]))
    )

    print(f"Analyse terminee. Tableaux : {TABLES}")
    print(f"Graphiques : {FIGURES}")
    print(f"Donnees principales : {len(runs)} lignes, {len(instances)} instances, "
          f"{runs['methode'].nunique()} methodes.")


if __name__ == "__main__":
    main()
