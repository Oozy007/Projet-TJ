"""Composant théorie des jeux : gains (B.4) et réplicateur (B.5).

Notations : N joueurs, m enfants, 3 stratégies.
"""
import numpy as np


def gains(population, retards, adjacence, alpha, g_max):
    """B.4 : u_i = -D_i - alpha * somme_{j voisin de i} ((g_i - g_j)/g_max)^2

    population, retards : tableaux (m, N). Retourne u de taille (m, N).
    """
    ecarts = (population[:, :, None] - population[:, None, :]) / g_max
    couplage = (ecarts ** 2 * adjacence).sum(axis=2)
    return -retards - alpha * couplage


def normaliser(u, eps=1e-9):
    """B.4 : min-max par joueur (colonne), sur les enfants de la génération."""
    u_min = u.min(axis=0)
    u_max = u.max(axis=0)
    return (u - u_min) / (u_max - u_min + eps)


def gains_par_strategie(utilise, u_norm):
    """B.4 : moyenne des gains normalisés des enfants ayant utilisé s sur i.

    utilise : (m, N), indices 0..2, ou -1 si le gène n'est pas muté.
    Retourne pi de taille (N, 3), avec NaN pour les stratégies non utilisées.
    """
    masques = utilise[:, :, None] == np.arange(3)          # (m, N, 3)
    nombre = masques.sum(axis=0)
    somme = (masques * u_norm[:, :, None]).sum(axis=0)
    return np.divide(somme, nombre, out=np.full(somme.shape, np.nan),
                     where=nombre > 0)


def completer_gains(x, pi):
    """Calcule pi_barre et remplace chaque NaN par pi_barre.

    B.5 définit pi_barre = somme_s x(s) pi(s), et B.4 pose pi(s) = pi_barre
    pour une stratégie non utilisée. La seule valeur qui vérifie les deux est
    la moyenne pondérée sur les stratégies UTILISÉES :
        pi_barre = somme_utilisées x(s) pi(s) / somme_utilisées x(s)
    Si x vaut 0 sur toutes les stratégies utilisées (possible si eps0 = 0),
    ou si aucune n'est utilisée, le joueur ne change pas (pi_barre = 0, pi = 0).
    """
    utilisees = ~np.isnan(pi)
    masse = (x * utilisees).sum(axis=1)
    somme = np.where(utilisees, x * np.nan_to_num(pi), 0.0).sum(axis=1)
    actif = masse > 0
    pi_barre = np.divide(somme, masse, out=np.zeros_like(somme), where=actif)
    complet = np.where(utilisees, pi, pi_barre[:, None])
    complet[~actif] = 0.0
    return complet, pi_barre


def replicateur(x, pi, eta):
    """B.5 : x(s) <- x(s) * (1 + eta*(pi(s) - pi_barre)) / Z"""
    pi, pi_barre = completer_gains(x, pi)
    nouveau = x * (1.0 + eta * (pi - pi_barre[:, None]))
    return nouveau / nouveau.sum(axis=1, keepdims=True)


def appliquer_plancher(x, eps0):
    """B.5 : on impose x(s) >= eps0, PUIS on renormalise (ordre du texte).

    Après renormalisation, une valeur peut être très légèrement sous eps0.
    """
    x = np.maximum(x, eps0)
    return x / x.sum(axis=1, keepdims=True)


class ControleurReplicateur:
    """Garde les stratégies mixtes x_i et les met à jour à chaque génération."""

    def __init__(self, n, cfg):
        self.x = np.full((n, 3), 1 / 3)   # initialisation uniforme (B.3)
        self.eta = cfg.eta
        self.eps0 = cfg.eps0

    def mettre_a_jour(self, pi):
        self.x = appliquer_plancher(replicateur(self.x, pi, self.eta), self.eps0)
