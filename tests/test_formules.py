"""Vérifie que le code calcule exactement les formules de la partie B.
Chaque test recalcule la formule "à la main", avec des boucles simples.

Lancer depuis le dossier du projet :  python -m unittest discover tests -v
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import source.jeu as jeu
from source.config import Config
from source.croisement import CROISEMENTS
from source.meilleure_reponse import balayage
from source.methodes import METHODES, lancer
from source.mutation import NON_MUTE, muter
from source.probleme import ProblemeJouet


class TestFormules(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(1)
        self.pb = ProblemeJouet(n=6)

    def test_gains_B4(self):
        pop = self.rng.uniform(15, 75, (4, 6))
        ret = self.rng.uniform(1, 50, (4, 6))
        u = jeu.gains(pop, ret, self.pb.adjacence, 0.7, 75)
        for k in range(4):
            for i in range(6):
                voisins = [j for j in range(6) if abs(i - j) == 1]
                attendu = -ret[k, i] - 0.7 * sum(
                    ((pop[k, i] - pop[k, j]) / 75) ** 2 for j in voisins)
                self.assertAlmostEqual(u[k, i], attendu)

    def test_normalisation_B4(self):
        u = np.array([[-10.0, -3.0], [-20.0, -3.0], [-15.0, -3.0]])
        v = jeu.normaliser(u)
        np.testing.assert_allclose(v[:, 0], [1, 0, 0.5], atol=1e-8)
        np.testing.assert_array_equal(v[:, 1], 0)   # tous égaux -> 0

    def test_pi_B4(self):
        utilise = np.array([[0, NON_MUTE], [0, 2], [1, NON_MUTE]])
        u = np.array([[0.2, 0.9], [0.6, 0.4], [1.0, 0.1]])
        pi = jeu.gains_par_strategie(utilise, u)
        np.testing.assert_allclose(pi[0, :2], [0.4, 1.0])
        self.assertAlmostEqual(pi[1, 2], 0.4)
        self.assertEqual(np.isnan(pi).sum(), 3)

    def test_replicateur_B5(self):
        x = np.array([[0.5, 0.3, 0.2]])
        pi = np.array([[0.9, 0.1, np.nan]])
        complet, barre = jeu.completer_gains(x, pi)
        # Les deux définitions du texte sont vérifiées en même temps
        self.assertAlmostEqual(barre[0], (x * complet).sum())
        self.assertAlmostEqual(complet[0, 2], barre[0])
        brut = x[0] * (1 + 0.3 * (complet[0] - barre[0]))
        nouveau = jeu.replicateur(x, pi, 0.3)[0]
        np.testing.assert_allclose(nouveau, brut / brut.sum())
        self.assertAlmostEqual(nouveau[2], 0.2)     # non utilisée : inchangée
        self.assertGreater(nouveau[0], 0.5)

    def test_aucune_strategie_utilisee(self):
        x = np.array([[0.5, 0.3, 0.2]])
        np.testing.assert_allclose(
            jeu.replicateur(x, np.full((1, 3), np.nan), 1.0), x)

    def test_plancher_B5(self):
        x = jeu.appliquer_plancher(np.array([[0.0, 0.0, 1.0]]), 0.02)
        np.testing.assert_allclose(x, [[0.02 / 1.04, 0.02 / 1.04, 1 / 1.04]])

    def test_potentiel_exact_B7(self):
        """Avec D_i(g_i) seulement : delta u_i == delta Phi."""
        def phi(g):
            return -self.pb.retards(g).sum() - 0.5 * sum(
                ((g[i] - g[j]) / 75) ** 2 for i, j in self.pb.aretes)

        def u(g, i):
            return jeu.gains(g[None], self.pb.retards(g)[None],
                             self.pb.adjacence, 0.5, 75)[0, i]

        for _ in range(100):
            g = self.rng.uniform(15, 75, 6)
            h = g.copy()
            i = self.rng.integers(6)
            h[i] = self.rng.uniform(15, 75)
            self.assertAlmostEqual(u(h, i) - u(g, i), phi(h) - phi(g))


class TestAlgorithme(unittest.TestCase):
    def test_mutation_B3(self):
        rng = np.random.default_rng(0)
        g = np.array([15.0, 40.0, 75.0])
        x = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 0, 1.0]])
        enfant, utilise = muter(g, x, 1.0, 5, 15, 75, rng)
        np.testing.assert_array_equal(enfant, [15, 45, 75])   # bornes respectées
        np.testing.assert_array_equal(utilise, [0, 2, 2])
        _, utilise = muter(g, x, 0.0, 5, 15, 75, rng)
        np.testing.assert_array_equal(utilise, NON_MUTE)

    def test_croisements(self):
        rng = np.random.default_rng(0)
        for operateur in CROISEMENTS.values():
            for n in (1, 2, 3, 8):
                enfant = operateur(np.zeros(n), np.ones(n), rng)
                self.assertEqual(len(enfant), n)
                self.assertTrue(np.isin(enfant, [0, 1]).all())

    def test_budget_et_invariants(self):
        for budget in (30, 31, 307, 1000):
            for nom in METHODES:
                pb = ProblemeJouet(n=6)
                appels, original = [], pb.evaluer
                pb.evaluer = lambda g: appels.append(1) or original(g)
                r = lancer(nom, pb, Config(budget=budget, periode_mr=1))
                self.assertEqual(len(appels), budget, nom)
                self.assertEqual(r["nb_evaluations"], budget, nom)
                self.assertAlmostEqual(original(r["meilleur_g"])[0], r["meilleur_f"])
                np.testing.assert_allclose(r["historique_x"].sum(axis=2), 1)
                courbe = [f for _, f in r["historique"]]
                self.assertTrue(np.all(np.diff(courbe) <= 0))

    def test_reproductible(self):
        for nom in METHODES:
            a = lancer(nom, ProblemeJouet(), Config(budget=600), graine=3)
            b = lancer(nom, ProblemeJouet(), Config(budget=600), graine=3)
            self.assertEqual(a["meilleur_f"], b["meilleur_f"], nom)

    def test_balayage_augmente_les_gains(self):
        """Sur un jeu de potentiel exact, le balayage ne diminue jamais Phi."""
        pb, cfg = ProblemeJouet(n=6), Config(alpha=0.0)
        g = np.full(6, 45.0)
        f, d = pb.evaluer(g)
        nb = []
        h, f2, _ = balayage(g, f, d, pb, lambda z: nb.append(1) or pb.evaluer(z), cfg)
        self.assertLessEqual(f2, f)
        self.assertLessEqual(len(nb), 12)    # au plus 2N

    def test_config_invalide(self):
        for mauvais in ({"eta": 1.5}, {"eps0": 0.5}, {"budget": 5}):
            with self.assertRaises(ValueError):
                Config(**mauvais)


if __name__ == "__main__":
    unittest.main()

