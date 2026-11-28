"""Sélection des parents et remplacement. On MINIMISE F."""
import numpy as np


def tournoi(fitness, taille, rng):
    """Tire `taille` individus au hasard et retourne l'indice du meilleur."""
    candidats = rng.integers(len(fitness), size=taille)
    return int(candidats[np.argmin(fitness[candidats])])


def remplacement_elitiste(parents, enfants, nb_elites, taille_pop):
    """Les meilleurs parents (élites) + les meilleurs enfants.

    `parents` et `enfants` sont des triplets (population, F, D).
    Fonctionne aussi si le budget a réduit le nombre d'enfants.
    """
    elites = np.argsort(parents[1], kind="stable")[:nb_elites]
    reste = np.setdiff1d(np.arange(len(parents[1])), elites)

    # Candidats non élites : les enfants d'abord.
    places = taille_pop - nb_elites
    meilleurs_enfants = np.argsort(enfants[1], kind="stable")[:places]
    manque = places - len(meilleurs_enfants)
    # Si les enfants ne suffisent pas, on complète avec des parents.
    complement = reste[np.argsort(parents[1][reste], kind="stable")][:manque]

    return tuple(
        np.concatenate([p[elites], e[meilleurs_enfants], p[complement]])
        for p, e in zip(parents, enfants)
    )
