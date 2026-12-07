"""Enregistre, pour chaque simulation, F bruité et F vrai (sans toucher au cœur de l'AG)."""
import numpy as np


class Suivi:
    """Enveloppe un problème ; même interface (n, g_min, adjacence, evaluer...)."""

    def __init__(self, probleme):
        self.__dict__["p"] = probleme
        self.bruite, self.vrai = [], []

    def __getattr__(self, nom):
        return getattr(self.__dict__["p"], nom)

    def evaluer(self, g):
        f, d = self.p.evaluer(g)
        self.bruite.append(f)
        self.vrai.append(self.p.valeur_vraie(g))
        return f, d

    def trajectoire(self):
        """F vrai de la solution que l'AG retiendrait après chaque simulation.

        L'AG garde la solution de plus petit F OBSERVÉ (bruité) ; on retourne
        la vraie valeur de cette solution, ce qui évite le biais du minimum de
        valeurs bruitées.
        """
        a, v = np.array(self.bruite), np.array(self.vrai)
        courant = np.minimum.accumulate(a)
        nouveau = np.r_[True, a[1:] < courant[:-1]]
        indice = np.maximum.accumulate(np.where(nouveau, np.arange(len(a)), 0))
        return v[indice]
