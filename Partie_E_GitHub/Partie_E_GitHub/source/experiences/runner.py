"""Exécute les 30 runs indépendants et enregistre les mesures de la partie E."""
import time

import numpy as np

from experiences.instances import construire
from experiences.suivi import Suivi
from methodes import lancer

PAS_COURBE = 50          # pas (en simulations) des courbes de convergence


def une_execution(nom_instance, methode, graine, seuil, **surcharge):
    """Une exécution : retourne (ligne de mesures, courbe, historique des x)."""
    probleme, cfg = construire(nom_instance, **surcharge)
    probleme.reinitialiser(10_000 + graine)           # graine du bruit
    suivi = Suivi(probleme)
    t0 = time.process_time()
    res = lancer(methode, suivi, cfg, graine=graine)
    temps = time.process_time() - t0

    traj = suivi.trajectoire()                        # F vrai après chaque simulation
    atteint = np.flatnonzero(traj <= seuil)
    grille = np.arange(PAS_COURBE, cfg.budget + 1, PAS_COURBE)
    ligne = {
        "instance": nom_instance, "methode": methode, "graine": graine,
        "f_final": float(traj[-1]),
        "succes": int(len(atteint) > 0),
        "evals_seuil": int(atteint[0] + 1) if len(atteint) else np.nan,
        "temps_cpu": temps,
        "nb_evals": res["nb_evaluations"], "generations": res["generations"],
    }
    return ligne, traj[grille - 1], res["historique_x"]
