"""Opérateurs de croisement. Chacun prend deux parents et retourne un enfant."""
import numpy as np


def un_point(p1, p2, rng):
    if len(p1) < 2:
        return p1.copy()
    coupe = rng.integers(1, len(p1))
    return np.concatenate([p1[:coupe], p2[coupe:]])


def deux_points(p1, p2, rng):
    if len(p1) < 3:
        return un_point(p1, p2, rng)
    a, b = np.sort(rng.choice(np.arange(1, len(p1)), size=2, replace=False))
    enfant = p1.copy()
    enfant[a:b] = p2[a:b]
    return enfant


def uniforme(p1, p2, rng):
    return np.where(rng.random(len(p1)) < 0.5, p1, p2)


CROISEMENTS = {"un_point": un_point, "deux_points": deux_points, "uniforme": uniforme}
