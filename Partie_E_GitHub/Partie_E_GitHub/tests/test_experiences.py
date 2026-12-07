"""Tests de la partie E (simulateur, benchmarks, suivi, statistiques).

Lancer depuis le dossier source/ :  python -m unittest discover ../tests -v
"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "source"))

from experiences.benchmarks import Rastrigin, Rosenbrock
from experiences.runner import une_execution
from experiences.statistiques import holm
from experiences.suivi import Suivi
from experiences.trafic import ProblemeTrafic


class TestPartieE(unittest.TestCase):
    def test_optima_benchmarks(self):
        r, b = Rastrigin(5), Rosenbrock(5)
        self.assertAlmostEqual(r.valeur_vraie(np.full(5, r.demi)), 0.0)
        self.assertAlmostEqual(b.valeur_vraie(np.full(5, b.demi + 1.0)), 0.0)

    def test_trafic_sans_bruit_deterministe_et_bruit_reproductible(self):
        p = ProblemeTrafic(2, 3, graine_instance=1)
        g = np.full(p.n, 45.0)
        self.assertTrue(np.array_equal(p.retards_vrais(g), p.retards_vrais(g)))
        p.reinitialiser(7); a = p.retards(g)
        p.reinitialiser(7); b = p.retards(g)
        self.assertTrue(np.array_equal(a, b))
        self.assertFalse(np.array_equal(a, p.retards_vrais(g)))

    def test_poids_somme_un(self):
        self.assertAlmostEqual(ProblemeTrafic(2, 2).poids.sum(), 1.0)

    def test_trajectoire_est_le_vrai_F_de_la_solution_retenue(self):
        s = Suivi(Rastrigin(3))
        s.bruite, s.vrai = [5.0, 3.0, 4.0, 2.0], [50.0, 30.0, 40.0, 20.0]
        self.assertEqual(list(s.trajectoire()), [50.0, 30.0, 30.0, 20.0])

    def test_une_execution_budget_et_reproductibilite(self):
        l1, c1, _ = une_execution("rastrigin_10", "uniforme", 0, 10.0, budget=300)
        l2, c2, _ = une_execution("rastrigin_10", "uniforme", 0, 10.0, budget=300)
        self.assertEqual(l1["nb_evals"], 300)
        self.assertEqual(l1["f_final"], l2["f_final"])
        self.assertTrue(np.all(np.diff(c1) <= 1e-12))

    def test_holm(self):
        self.assertTrue(np.allclose(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06]))


if __name__ == "__main__":
    unittest.main()
