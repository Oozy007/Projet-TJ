"""Mutation directionnelle (B.3 et B.6, point 1)."""
import numpy as np

# Ensemble des stratégies S. L'indice 0, 1, 2 correspond à -1, 0, +1.
STRATEGIES = np.array([-1, 0, 1])
NON_MUTE = -1   # marque : le gène n'a pas été muté


def muter(g, x, p_m, delta, g_min, g_max, rng):
    """Pour chaque gène muté (probabilité p_m), tire s ~ x_i puis g_i + s*delta.

    x : tableau (N, 3), une stratégie mixte par joueur.
    Retourne (enfant, utilise) où utilise[i] est l'INDICE de la stratégie
    employée sur le gène i, ou NON_MUTE.
    """
    enfant = g.copy()
    utilise = np.full(len(g), NON_MUTE)
    for i in np.flatnonzero(rng.random(len(g)) < p_m):
        k = rng.choice(3, p=x[i])
        utilise[i] = k      # s=0 compte aussi comme une stratégie utilisée
        enfant[i] = np.clip(g[i] + STRATEGIES[k] * delta, g_min, g_max)
    return enfant, utilise
