"""Balayage de meilleure réponse sur le meilleur individu (B.6, point 2)."""
import numpy as np

from jeu import gains
from mutation import STRATEGIES


def balayage(g, f, d, probleme, evaluer, cfg):
    """Chaque joueur, l'un après l'autre, garde la stratégie qui maximise u_i.

    evaluer(g) retourne (F, D), ou None si le budget est épuisé.
    Un joueur ne change que si son gain augmente STRICTEMENT.
    Coût : au plus 2N simulations (s = 0 est déjà évalué).

    Le critère est u_i et non F : F peut donc augmenter.
    """
    def gain_joueur(profil, retards, i):
        return gains(profil[None], retards[None], probleme.adjacence,
                     cfg.alpha, probleme.g_max)[0, i]

    for i in range(probleme.n):
        meilleur = (gain_joueur(g, d, i), g, f, d)
        for s in STRATEGIES[STRATEGIES != 0]:
            essai = g.copy()
            essai[i] = np.clip(g[i] + s * cfg.delta, probleme.g_min, probleme.g_max)
            if essai[i] == g[i]:
                continue                    # bloqué sur une borne
            resultat = evaluer(essai)
            if resultat is None:            # budget épuisé
                _, g, f, d = meilleur
                return g, f, d
            u = gain_joueur(essai, resultat[1], i)
            if u > meilleur[0]:
                meilleur = (u, essai, *resultat)
        _, g, f, d = meilleur
    return g, f, d
