"""Partie E : 30 exécutions par méthode et par instance.

    python -m experiences.lancer_E            (depuis le dossier source/)
    python -m experiences.lancer_E --rapide   (3 graines, test)
"""
import json
import os
import sys

import pandas as pd

from experiences.instances import INSTANCES, references, seuil_succes
from experiences.runner import une_execution
from methodes import METHODES

DOSSIER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "..", "resultats")


def main(nb_graines=30):
    os.makedirs(DOSSIER, exist_ok=True)
    refs = {}
    for nom in INSTANCES:
        f_et, f_al = references(nom)
        refs[nom] = {"f_etoile": f_et, "f_alea": f_al,
                     "seuil": seuil_succes(nom, f_et, f_al)}
    json.dump(refs, open(os.path.join(DOSSIER, "references.json"), "w"), indent=2)

    lignes = []
    for nom in INSTANCES:
        for methode in METHODES:
            for graine in range(nb_graines):
                ligne, _, _ = une_execution(nom, methode, graine, refs[nom]["seuil"])
                lignes.append(ligne)
            print(nom, methode, "ok", flush=True)
        pd.DataFrame(lignes).to_csv(os.path.join(DOSSIER, "runs.csv"), index=False)


if __name__ == "__main__":
    main(3 if "--rapide" in sys.argv else 30)
