"""Tous les paramètres (partie B.9) au même endroit."""
from dataclasses import dataclass
from typing import Optional


@dataclass
class Config:
    # --- Algorithme génétique de base ---
    taille_pop: int = 30            # M
    budget: int = 3000              # nombre maximal de simulations
    taille_tournoi: int = 3
    nb_elites: int = 2
    p_croisement: float = 0.9
    croisement: str = "un_point"    # "un_point", "deux_points", "uniforme"
    p_mutation: Optional[float] = None  # p_m ; None signifie 1/N
    delta: float = 5.0              # pas de mutation

    # --- Composant jeu ---
    alpha: float = 0.5              # poids du couplage entre voisins
    eta: float = 0.3                # pas d'apprentissage, dans ]0, 1]
    eps0: float = 0.02              # plancher d'exploration
    eps_norm: float = 1e-9          # epsilon de la normalisation min-max
    periode_mr: int = 10            # K : période de la meilleure réponse

    # --- Probability Matching (référence) ---
    pm_beta: float = 0.3            # vitesse d'adaptation de la qualité

    def __post_init__(self):
        if self.taille_pop < 2 or self.budget < self.taille_pop:
            raise ValueError("il faut taille_pop >= 2 et budget >= taille_pop")
        if not 0 <= self.nb_elites < self.taille_pop:
            raise ValueError("il faut 0 <= nb_elites < taille_pop")
        if self.taille_tournoi < 1:
            raise ValueError("taille_tournoi doit être >= 1")
        if not 0 < self.eta <= 1:
            raise ValueError("eta doit être dans ]0, 1]")
        if not 0 <= self.eps0 <= 1 / 3:
            raise ValueError("eps0 doit être dans [0, 1/3]")
        if self.alpha < 0 or self.delta <= 0 or self.periode_mr < 1:
            raise ValueError("il faut alpha >= 0, delta > 0, periode_mr >= 1")
        if not 0 < self.pm_beta <= 1:
            raise ValueError("pm_beta doit être dans ]0, 1]")
        if self.p_mutation is not None and not 0 <= self.p_mutation <= 1:
            raise ValueError("p_mutation doit être dans [0, 1]")
