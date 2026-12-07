"""Étude de sensibilité (B.9) : un paramètre varie, les autres restent par défaut.

    python -m experiences.sensibilite         (depuis le dossier source/)
"""
import json
import os
import sys

import pandas as pd

from experiences.lancer_E import DOSSIER
from experiences.runner import une_execution

# B.9 ; alpha 10 et 50 ajoutés car c_ij <= 1 alors que D_i se mesure en secondes
GRILLES = {
    "alpha": [0.0, 0.5, 1.0, 2.0, 10.0, 50.0],
    "eta": [0.1, 0.3, 0.5],
    "eps0": [0.01, 0.02, 0.05],
    "periode_mr": [5, 10, 20],
}
# delta dépend de l'échelle du problème
DELTAS = {"trafic_grille_4x5": [2.0, 5.0, 10.0], "rastrigin_10": [0.05, 0.1, 0.5, 1.0]}
INSTANCES_SENS = ["trafic_grille_4x5", "rastrigin_10"]


def main(nb_graines=30):
    refs = json.load(open(os.path.join(DOSSIER, "references.json")))
    lignes = []
    for nom in INSTANCES_SENS:
        grilles = dict(GRILLES, delta=DELTAS[nom])
        for param, valeurs in grilles.items():
            for v in valeurs:
                for graine in range(nb_graines):
                    ligne, _, _ = une_execution(nom, "hybride", graine,
                                                refs[nom]["seuil"], **{param: v})
                    ligne.update(parametre=param, valeur=v)
                    lignes.append(ligne)
                print(nom, param, v, "ok", flush=True)
        pd.DataFrame(lignes).to_csv(os.path.join(DOSSIER, "sensibilite.csv"), index=False)


def main_ag(nb_graines=30):
    """Paramètres de l'AG (B.9 : p_m et M, "à régler comme l'AG de référence").

    On les fait varier pour l'hybride ET pour l'AG uniforme, afin de voir si
    l'écart entre les deux dépend de ces réglages.
    """
    from experiences.instances import construire
    refs = json.load(open(os.path.join(DOSSIER, "references.json")))
    lignes = []
    for nom in INSTANCES_SENS:
        n = construire(nom)[0].n
        grilles = {"p_mutation": [0.5 / n, 1.0 / n, 2.0 / n], "taille_pop": [10, 30, 60]}
        for param, valeurs in grilles.items():
            for v in valeurs:
                for methode in ("hybride", "uniforme"):
                    for graine in range(nb_graines):
                        ligne, _, _ = une_execution(nom, methode, graine,
                                                    refs[nom]["seuil"], **{param: v})
                        ligne.update(parametre=param, valeur=v)
                        lignes.append(ligne)
                print(nom, param, v, "ok", flush=True)
        pd.DataFrame(lignes).to_csv(os.path.join(DOSSIER, "sensibilite_ag.csv"), index=False)


if __name__ == "__main__":
    nb = 3 if "--rapide" in sys.argv else 30
    if "--ag" in sys.argv:
        main_ag(nb)
    else:
        main(nb)
