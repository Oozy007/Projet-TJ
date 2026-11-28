"""Interface entre l'algorithme et les problèmes, plus un problème JOUET.

ATTENTION : ProblemeJouet n'est PAS le simulateur de trafic de la partie B.1.
Il sert seulement à tester que l'algorithme fonctionne.
Le vrai simulateur doit hériter de `Probleme`.
"""
import numpy as np


class Probleme:
    """Tout problème doit fournir les attributs et la méthode ci-dessous.

    n        : nombre de joueurs (= nombre de gènes)
    g_min    : borne inférieure d'un gène
    g_max    : borne supérieure d'un gène (doit être > 0, utilisée dans c_ij)
    aretes   : liste des arêtes (i, j) du graphe G, chacune une seule fois
    poids    : poids omega_i (positifs, de somme 1)
    """

    def __init__(self, n, g_min, g_max, aretes, poids=None):
        if not 0 <= g_min < g_max:
            raise ValueError("il faut 0 <= g_min < g_max")
        self.n = n
        self.g_min = float(g_min)
        self.g_max = float(g_max)
        self.aretes = list(aretes)
        poids = np.ones(n) if poids is None else np.asarray(poids, dtype=float)
        self.poids = poids / poids.sum()

        # Matrice d'adjacence symétrique (N(i) = voisins de i)
        self.adjacence = np.zeros((n, n))
        for i, j in self.aretes:
            if i == j:
                raise ValueError("pas de boucle (i, i) dans le graphe")
            self.adjacence[i, j] = self.adjacence[j, i] = 1.0

    def retards(self, g):
        """Retourne le vecteur (D_1, ..., D_N) mesuré sur le profil complet g."""
        raise NotImplementedError

    def evaluer(self, g):
        """Une simulation : retourne (F, D) avec F = somme_i omega_i * D_i (B.1)."""
        d = np.asarray(self.retards(g), dtype=float)
        return float(self.poids @ d), d


class ProblemeJouet(Probleme):
    """Réseau en ligne. D_i = écart quadratique à une durée idéale cachée.

    D_i ne dépend que de g_i : c'est l'hypothèse simplificatrice de B.7.
    """

    def __init__(self, n=10, g_min=15, g_max=75, graine=0):
        aretes = [(i, i + 1) for i in range(n - 1)]
        super().__init__(n, g_min, g_max, aretes)
        rng = np.random.default_rng(graine)
        self.cible = rng.uniform(g_min + 5, g_max - 5, size=n)

    def retards(self, g):
        return 10.0 + (g - self.cible) ** 2 / 20.0
