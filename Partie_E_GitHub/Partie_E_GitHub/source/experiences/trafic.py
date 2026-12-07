"""Simulateur de trafic (famille 1) : réseau d'intersections à deux phases.

Chaque intersection i a un feu vert principal g_i (cycle C fixe). Le retard
local D_i suit la formule de retard HCM (retard uniforme + retard incrémental,
valable aussi en saturation). Deux couplages avec les voisins :
  - flux entrant : une part rho du flux écoulé par les voisins arrive sur
    l'approche principale de i (un voisin bloqué envoie moins de véhicules) ;
  - progression : le retard uniforme est multiplié par un facteur PF_i qui
    augmente quand g_i s'éloigne des durées voisines (peloton mal calé).
Le simulateur est BRUITÉ : chaque D_i est multiplié par exp(sigma * N(0,1)).
"""
import numpy as np

from probleme import Probleme

S = 1800.0      # flux de saturation (véh/h)
T = 0.25        # période d'analyse (h)
K_I = 0.5       # coefficient du retard incrémental


def _retard(q, lam, cycle):
    """Retard moyen par véhicule (s) d'une approche, formule type HCM."""
    cap = np.maximum(S * lam, 1e-6)
    x = q / cap
    d1 = 0.5 * cycle * (1 - lam) ** 2 / (1 - np.minimum(1.0, x) * lam)
    d2 = 900 * T * ((x - 1) + np.sqrt((x - 1) ** 2 + 8 * K_I * x / (cap * T)))
    return d1, d2


class ProblemeTrafic(Probleme):
    def __init__(self, lignes, colonnes, graine_instance=0, bruit=0.05,
                 cycle=90.0, g_min=15.0, g_max=75.0, rho=0.3):
        n = lignes * colonnes
        aretes = []
        for r in range(lignes):
            for c in range(colonnes):
                i = r * colonnes + c
                if c + 1 < colonnes:
                    aretes.append((i, i + 1))
                if r + 1 < lignes:
                    aretes.append((i, i + colonnes))
        rng = np.random.default_rng(graine_instance)
        self.q_a = rng.uniform(400, 800, size=n)    # flux approche principale
        self.q_b = rng.uniform(200, 500, size=n)    # flux approche secondaire
        super().__init__(n, g_min, g_max, aretes, poids=self.q_a + self.q_b)
        self.cycle, self.bruit, self.rho = cycle, bruit, rho
        self.degre = np.maximum(self.adjacence.sum(axis=1), 1.0)
        self.rng = np.random.default_rng(0)

    def reinitialiser(self, graine):
        """Fixe la graine du bruit (une par exécution)."""
        self.rng = np.random.default_rng(graine)

    def retards_vrais(self, g):
        """D_i sans bruit (sert à juger la vraie qualité d'une solution)."""
        g = np.asarray(g, dtype=float)
        lam_a, lam_b = g / self.cycle, (self.cycle - g) / self.cycle
        ecoule = np.minimum(self.q_a, S * lam_a)
        q_eff = self.q_a + self.rho * (self.adjacence @ ecoule) / self.degre
        ecart = np.abs(g[:, None] - g[None, :]) * self.adjacence
        pf = 0.7 + 0.5 * ecart.sum(axis=1) / self.degre / (self.g_max - self.g_min)
        d1a, d2a = _retard(q_eff, lam_a, self.cycle)
        d1b, d2b = _retard(self.q_b, lam_b, self.cycle)
        d_a, d_b = d1a * pf + d2a, d1b + d2b
        return (q_eff * d_a + self.q_b * d_b) / (q_eff + self.q_b)

    def retards(self, g):
        d = self.retards_vrais(g)
        if self.bruit > 0:
            d = d * np.exp(self.bruit * self.rng.standard_normal(self.n))
        return d

    def valeur_vraie(self, g):
        return float(self.poids @ self.retards_vrais(g))
