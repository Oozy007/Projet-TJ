"""Références de comparaison. Même interface que ControleurReplicateur :
un attribut x de taille (N, 3) et une méthode mettre_a_jour(pi).
"""
import numpy as np


class MelangeUniforme:
    """AG de référence de B.6 : x reste égal à (1/3, 1/3, 1/3)."""

    def __init__(self, n, cfg=None):
        self.x = np.full((n, 3), 1 / 3)

    def mettre_a_jour(self, pi):
        pass


class OperateurUnique:
    """Toujours la même stratégie s dans {-1, 0, +1}.

    s = 0 ne modifie jamais un gène : c'est un AG sans mutation (témoin).
    """

    def __init__(self, n, s):
        if s not in (-1, 0, 1):
            raise ValueError("s doit valoir -1, 0 ou +1")
        self.x = np.zeros((n, 3))
        self.x[:, s + 1] = 1.0

    def mettre_a_jour(self, pi):
        pass


class ProbabilityMatching:
    """Probability Matching, appliqué séparément à chaque joueur.

        Q(s) <- (1 - beta) * Q(s) + beta * pi(s)     (stratégies utilisées)
        x(s)  = p_min + (1 - 3*p_min) * Q(s) / somme Q

    p_min = eps0 et récompense = même pi(s) que le réplicateur.
    """

    def __init__(self, n, cfg):
        self.x = np.full((n, 3), 1 / 3)
        self.q = np.ones((n, 3))        # qualités initiales égales
        self.beta = cfg.pm_beta
        self.p_min = cfg.eps0

    def mettre_a_jour(self, pi):
        utilisees = ~np.isnan(pi)
        self.q = np.where(utilisees,
                          (1 - self.beta) * self.q + self.beta * np.nan_to_num(pi),
                          self.q)
        total = self.q.sum(axis=1, keepdims=True)
        parts = np.divide(self.q, total, out=np.full(self.q.shape, 1 / 3),
                          where=total > 0)
        self.x = self.p_min + (1 - 3 * self.p_min) * parts
