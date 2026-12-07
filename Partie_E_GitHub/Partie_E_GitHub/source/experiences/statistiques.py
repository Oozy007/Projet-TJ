"""Tableaux récapitulatifs et tests de Wilcoxon (avec correction de Holm).

    python -m experiences.statistiques        (depuis le dossier source/)
"""
import json
import os

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

from experiences.lancer_E import DOSSIER

ORDRE = ["hybride", "replicateur_seul", "uniforme", "probability_matching",
         "unique_moins", "unique_zero", "unique_plus"]
# (méthode testée, référence) ; hybride contre toutes, puis replicateur_seul contre uniforme
PAIRES = [("hybride", m) for m in ORDRE[1:]] + [("replicateur_seul", "uniforme")]


def resume(runs, refs):
    """Une ligne par (instance, méthode) : mesures demandées par le sujet."""
    lignes = []
    for (inst, met), g in runs.groupby(["instance", "methode"]):
        ok = g["evals_seuil"].dropna()
        # ERT : simulations totales / nombre de succès (budget compté pour les échecs)
        budget = g["nb_evals"].iloc[0]
        ert = (ok.sum() + (len(g) - len(ok)) * budget) / len(ok) if len(ok) else np.nan
        lignes.append({
            "instance": inst, "methode": met,
            "meilleur": g["f_final"].min(), "moyenne": g["f_final"].mean(),
            "ecart_type": g["f_final"].std(ddof=1),
            "taux_succes_%": 100 * g["succes"].mean(),
            "evals_seuil_med": ok.median() if len(ok) else np.nan,
            "ERT": ert, "temps_cpu_s": g["temps_cpu"].mean(),
        })
    t = pd.DataFrame(lignes)
    t["methode"] = pd.Categorical(t["methode"], ORDRE)
    return t.sort_values(["instance", "methode"]).reset_index(drop=True)


def holm(p):
    """Correction de Holm (contrôle du risque global sur une famille de tests)."""
    p = np.asarray(p, dtype=float)
    ordre = np.argsort(p)
    corr = np.empty_like(p)
    maxi = 0.0
    for rang, k in enumerate(ordre):
        maxi = max(maxi, (len(p) - rang) * p[k])
        corr[k] = min(1.0, maxi)
    return corr


def tests_wilcoxon(runs):
    """Wilcoxon apparié (même graine = même population initiale), bilatéral."""
    lignes = []
    for inst, g in runs.groupby("instance"):
        piv = g.pivot(index="graine", columns="methode", values="f_final")
        brut = []
        for a, b in PAIRES:
            d = piv[a] - piv[b]
            try:
                p = wilcoxon(piv[a], piv[b]).pvalue if (d != 0).any() else 1.0
            except ValueError:
                p = 1.0
            brut.append(p)
            lignes.append({"instance": inst, "test": f"{a} vs {b}",
                           "moyenne_A": piv[a].mean(), "moyenne_B": piv[b].mean(),
                           "A_meilleur": int((d < 0).sum()), "B_meilleur": int((d > 0).sum()),
                           "p": p})
        ajustees = holm(brut)
        for k in range(len(PAIRES)):
            lignes[len(lignes) - len(PAIRES) + k]["p_holm"] = ajustees[k]
    t = pd.DataFrame(lignes)
    t["verdict"] = np.where(t["p_holm"] >= 0.05, "pas de différence",
                            np.where(t["A_meilleur"] > t["B_meilleur"], "A meilleur", "B meilleur"))
    return t


def sensibilite(sens):
    return (sens.groupby(["instance", "parametre", "valeur"])["f_final"]
            .agg(moyenne="mean", ecart_type="std").reset_index())


def sensibilite_ag(d):
    """p_m et M : hybride contre AG uniforme au même réglage (Wilcoxon + Holm)."""
    lignes = []
    for (inst, param, val), g in d.groupby(["instance", "parametre", "valeur"]):
        h = g[g.methode == "hybride"].set_index("graine").f_final
        u = g[g.methode == "uniforme"].set_index("graine").f_final
        p = wilcoxon(h, u).pvalue if (h - u != 0).any() else 1.0
        lignes.append({"instance": inst, "parametre": param, "valeur": round(val, 4),
                       "hyb": h.mean(), "hyb_sd": h.std(), "uni": u.mean(),
                       "uni_sd": u.std(), "h_gagne": int((h < u).sum()), "p": p})
    t = pd.DataFrame(lignes)
    t["p_holm"] = holm(t["p"])
    return t.round(4)


def main():
    runs = pd.read_csv(os.path.join(DOSSIER, "runs.csv"))
    refs = json.load(open(os.path.join(DOSSIER, "references.json")))
    resume(runs, refs).to_csv(os.path.join(DOSSIER, "resume.csv"), index=False)
    tests_wilcoxon(runs).to_csv(os.path.join(DOSSIER, "wilcoxon.csv"), index=False)
    chemin_ag = os.path.join(DOSSIER, "sensibilite_ag.csv")
    if os.path.exists(chemin_ag):
        sensibilite_ag(pd.read_csv(chemin_ag)).to_csv(
            os.path.join(DOSSIER, "sensibilite_ag_resume.csv"), index=False)
    chemin = os.path.join(DOSSIER, "sensibilite.csv")
    if os.path.exists(chemin):
        sensibilite(pd.read_csv(chemin)).to_csv(
            os.path.join(DOSSIER, "sensibilite_resume.csv"), index=False)


if __name__ == "__main__":
    main()
