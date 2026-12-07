"""Instances de l'expérimentation : 3 réseaux de trafic + 4 benchmarks."""
import numpy as np
from scipy.optimize import minimize

from experiences.benchmarks import Rastrigin, Rosenbrock
from config import Config
from experiences.trafic import ProblemeTrafic

# nom : (fabrique, paramètres de Config propres à l'instance)
INSTANCES = {
    "trafic_ligne_10": (lambda: ProblemeTrafic(1, 10, graine_instance=1),
                        dict(budget=3000, delta=5.0)),
    "trafic_grille_4x5": (lambda: ProblemeTrafic(4, 5, graine_instance=2),
                          dict(budget=3000, delta=5.0)),
    "trafic_grille_5x6": (lambda: ProblemeTrafic(5, 6, graine_instance=3),
                          dict(budget=3000, delta=5.0)),
    "rastrigin_10": (lambda: Rastrigin(10), dict(budget=5000, delta=0.1)),
    "rastrigin_30": (lambda: Rastrigin(30), dict(budget=5000, delta=0.1)),
    "rosenbrock_10": (lambda: Rosenbrock(10), dict(budget=5000, delta=0.05)),
    "rosenbrock_30": (lambda: Rosenbrock(30), dict(budget=5000, delta=0.05)),
}


def construire(nom, **surcharge):
    """Retourne (problème, config) pour une instance."""
    fabrique, params = INSTANCES[nom]
    return fabrique(), Config(**{**params, **surcharge})


def references(nom, nb_alea=2000, nb_departs=30, graine=12345):
    """Retourne (f_etoile, f_alea) servant à définir le seuil de succès.

    f_etoile : optimum connu (benchmarks : 0) ou meilleure valeur trouvée par
    L-BFGS-B multi-départ sur F sans bruit (trafic).
    f_alea   : F moyen de solutions tirées au hasard.
    """
    probleme, _ = construire(nom)
    rng = np.random.default_rng(graine)
    alea = rng.uniform(probleme.g_min, probleme.g_max, (nb_alea, probleme.n))
    f_alea = float(np.mean([probleme.valeur_vraie(g) for g in alea]))
    if nom.startswith("trafic"):
        bornes = [(probleme.g_min, probleme.g_max)] * probleme.n
        f_etoile = min(minimize(probleme.valeur_vraie, alea[k], bounds=bornes,
                                method="L-BFGS-B").fun
                       for k in range(nb_departs))
    else:
        f_etoile = 0.0
    return float(f_etoile), f_alea


def seuil_succes(nom, f_etoile, f_alea):
    """Seuil de succès : on garde `part` de l'écart entre le hasard et f_etoile.

    1 % pour le trafic (l'optimum se trouve facilement), 5 % pour les
    benchmarks (Rastrigin et Rosenbrock sont bien plus difficiles).
    """
    part = 0.01 if nom.startswith("trafic") else 0.05
    return f_etoile + part * (f_alea - f_etoile)
