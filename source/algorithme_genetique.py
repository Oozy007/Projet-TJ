"""Boucle de l'algorithme génétique (pseudo-code de B.6).

La même boucle sert à toutes les méthodes. Seuls changent :
  - le contrôleur (qui fournit les probabilités x_i) ;
  - l'activation du balayage de meilleure réponse.
"""
import numpy as np

import jeu as jeu
from croisement import CROISEMENTS
from meilleure_reponse import balayage
from mutation import muter
from selection import remplacement_elitiste, tournoi


class Evaluateur:
    """Compte les simulations et mémorise la meilleure solution rencontrée."""

    def __init__(self, probleme, budget):
        self.probleme = probleme
        self.budget = budget
        self.nb = 0
        self.meilleur_g = None
        self.meilleur_f = np.inf

    def __call__(self, g):
        """Retourne (F, D), ou None si le budget est épuisé."""
        if self.nb >= self.budget:
            return None
        self.nb += 1
        f, d = self.probleme.evaluer(g)
        if f < self.meilleur_f:
            self.meilleur_f, self.meilleur_g = f, g.copy()
        return f, d


def executer(probleme, controleur, cfg, graine=0, meilleure_reponse=False):
    """Lance une exécution et retourne un dictionnaire de résultats."""
    rng = np.random.default_rng(graine)
    evaluer = Evaluateur(probleme, cfg.budget)
    croiser = CROISEMENTS[cfg.croisement]
    p_m = 1 / probleme.n if cfg.p_mutation is None else cfg.p_mutation

    # 1. Population initiale (F et D sont gardés en mémoire ensuite)
    pop = rng.uniform(probleme.g_min, probleme.g_max,
                      size=(cfg.taille_pop, probleme.n))
    resultats = [evaluer(g) for g in pop]
    fit = np.array([r[0] for r in resultats])
    ret = np.array([r[1] for r in resultats])

    historique = [(evaluer.nb, evaluer.meilleur_f)]
    historique_x = [controleur.x.copy()]
    t = 0

    while evaluer.nb < evaluer.budget:
        t += 1
        # 2. Sélection, croisement, mutation (moins d'enfants en fin de budget)
        nb_enfants = min(cfg.taille_pop, evaluer.budget - evaluer.nb)
        enfants, utilise = [], []
        for _ in range(nb_enfants):
            p1 = pop[tournoi(fit, cfg.taille_tournoi, rng)]
            p2 = pop[tournoi(fit, cfg.taille_tournoi, rng)]
            base = croiser(p1, p2, rng) if rng.random() < cfg.p_croisement else p1
            enfant, strategie = muter(base, controleur.x, p_m, cfg.delta,
                                      probleme.g_min, probleme.g_max, rng)
            enfants.append(enfant)
            utilise.append(strategie)
        enfants, utilise = np.array(enfants), np.array(utilise)

        # 3. Évaluation des enfants
        resultats = [evaluer(g) for g in enfants]
        fit_e = np.array([r[0] for r in resultats])
        ret_e = np.array([r[1] for r in resultats])

        # 4. Jeu : gains, normalisation, pi_i(s), mise à jour de x_i
        u = jeu.gains(enfants, ret_e, probleme.adjacence, cfg.alpha, probleme.g_max)
        pi = jeu.gains_par_strategie(utilise, jeu.normaliser(u, cfg.eps_norm))
        controleur.mettre_a_jour(pi)

        # 5. Meilleure réponse toutes les K générations, sur le meilleur
        #    individu parmi les parents et les enfants
        if meilleure_reponse and t % cfg.periode_mr == 0:
            if fit_e.min() <= fit.min():
                groupe, f_grp, d_grp = enfants, fit_e, ret_e
            else:
                groupe, f_grp, d_grp = pop, fit, ret
            b = int(np.argmin(f_grp))
            groupe[b], f_grp[b], d_grp[b] = balayage(
                groupe[b].copy(), f_grp[b], d_grp[b].copy(), probleme, evaluer, cfg)

        # 6. Élitisme
        pop, fit, ret = remplacement_elitiste(
            (pop, fit, ret), (enfants, fit_e, ret_e), cfg.nb_elites, cfg.taille_pop)

        historique.append((evaluer.nb, evaluer.meilleur_f))
        historique_x.append(controleur.x.copy())

    return {
        "meilleur_g": evaluer.meilleur_g,
        "meilleur_f": evaluer.meilleur_f,
        "nb_evaluations": evaluer.nb,
        "generations": t,
        "historique": historique,                  # (simulations, meilleur F)
        "historique_x": np.array(historique_x),    # (générations+1, N, 3)
    }
