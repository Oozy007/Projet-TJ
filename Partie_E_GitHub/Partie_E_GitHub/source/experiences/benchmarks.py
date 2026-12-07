"""Famille 2 : fonctions de benchmark continues (une dimension par joueur).

Les gènes sont dans [0, 2L] (g_min >= 0 est exigé par l'interface) ;
on pose x = g - L. Le voisinage est la chaîne (i, i+1).
F = somme omega_i D_i avec omega_i = 1/n, donc la valeur standard est n * F.
"""
import numpy as np

from probleme import Probleme


class _Benchmark(Probleme):
    demi = 1.0

    def __init__(self, n):
        aretes = [(i, i + 1) for i in range(n - 1)]
        super().__init__(n, 0.0, 2 * self.demi, aretes)

    def reinitialiser(self, graine):
        pass                                  # fonction déterministe

    def valeur_vraie(self, g):
        return float(self.poids @ self.retards(g))


class Rastrigin(_Benchmark):
    demi = 5.12

    def retards(self, g):
        x = np.asarray(g, dtype=float) - self.demi
        return (10 + x ** 2 - 10 * np.cos(2 * np.pi * x)) * self.n


class Rosenbrock(_Benchmark):
    demi = 2.048

    def retards(self, g):
        x = np.asarray(g, dtype=float) - self.demi
        d = np.zeros(self.n)
        d[:-1] = 100 * (x[1:] - x[:-1] ** 2) ** 2 + (1 - x[:-1]) ** 2
        return d * self.n
