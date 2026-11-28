"""Démonstration rapide sur le problème JOUET (pas l'expérimentation de la partie E)."""
import numpy as np

from config import Config
from methodes import METHODES, lancer
from probleme import ProblemeJouet


def main(nb_graines=5):
    cfg = Config()
    probleme = ProblemeJouet(n=10)
    print(f"Problème jouet, budget = {cfg.budget}, {nb_graines} graines")
    print(f"{'méthode':<24}{'F moyen':>10}{'écart-type':>12}")
    for nom in METHODES:
        f = [lancer(nom, probleme, cfg, graine=k)["meilleur_f"]
             for k in range(nb_graines)]
        print(f"{nom:<24}{np.mean(f):>10.4f}{np.std(f, ddof=1):>12.4f}")


if __name__ == "__main__":
    main()
