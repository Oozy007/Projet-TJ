"""Point d'entrée unique : une méthode = un contrôleur + balayage ou non."""
from algorithme_genetique import executer
from jeu import ControleurReplicateur
from references import MelangeUniforme, OperateurUnique, ProbabilityMatching

METHODES = {
    # nom : (fabrique du contrôleur, balayage de meilleure réponse)
    "hybride": (ControleurReplicateur, True),
    "replicateur_seul": (ControleurReplicateur, False),   # étude d'ablation
    "uniforme": (MelangeUniforme, False),                 # AG de référence
    "probability_matching": (ProbabilityMatching, False),
    "unique_moins": (lambda n, cfg: OperateurUnique(n, -1), False),
    "unique_zero": (lambda n, cfg: OperateurUnique(n, 0), False),
    "unique_plus": (lambda n, cfg: OperateurUnique(n, +1), False),
}


def lancer(nom, probleme, cfg, graine=0):
    fabrique, avec_balayage = METHODES[nom]
    return executer(probleme, fabrique(probleme.n, cfg), cfg, graine, avec_balayage)
