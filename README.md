# Partie C : AG hybride (algorithme et jeu)

Python 3.8+ et NumPy. Les commandes se lancent depuis ce dossier.

    python main.py                            # démonstration
    python -m unittest discover tests -v      # vérification des formules

## Un fichier par tâche

| Fichier                   | Rôle                                                     |
| ------------------------- | -------------------------------------------------------- |
| `algorithme_genetique.py` | boucle de l'AG, budget d'évaluations                     |
| `selection.py`            | tournoi, remplacement élitiste                           |
| `croisement.py`           | un point, deux points, uniforme                          |
| `mutation.py`             | mutation directionnelle -1 / 0 / +1                      |
| `jeu.py`                  | gains, normalisation, réplicateur, plancher              |
| `meilleure_reponse.py`    | balayage de meilleure réponse                            |
| `references.py`           | mélange uniforme, Probability Matching, opérateur unique |
| `methodes.py`             | assemble chaque méthode ; point d'entrée `lancer()`      |
| `config.py`               | paramètres                                               |
| `probleme.py`             | interface `Probleme` et problème jouet                   |
| `main.py`                 | démonstration                                            |
| `tests/test_formules.py`  | tests                                                    |

## Correspondance formules (partie B) / code

| Partie B | Formule                                | Fonction                         |
| -------- | -------------------------------------- | -------------------------------- |
| B.1      | F = somme ω_i D_i                      | `Probleme.evaluer`               |
| B.3      | g_i + s·δ, borné ; x_i = 1/3 au départ | `muter`, `ControleurReplicateur` |
| B.4      | u_i = -D_i - α Σ ((g_i-g_j)/g_max)²    | `jeu.gains`                      |
| B.4      | û = (u - min)/(max - min + 1e-9)       | `jeu.normaliser`                 |
| B.4      | π_i(s) = moyenne des û                 | `jeu.gains_par_strategie`        |
| B.5      | x(s)(1 + η(π(s) - π̄))/Z                | `jeu.replicateur`                |
| B.5      | plancher puis renormalisation          | `jeu.appliquer_plancher`         |
| B.6      | pseudo-code, balayage tous les K       | `executer`, `balayage`           |

## Interprétations (là où le texte ne suffit pas) : à valider par la personne 1

1. **π̄ est défini de façon circulaire** (π(s) = π̄ si s n'est pas utilisée, et π̄
   dépend de π(s)). Solution cohérente avec les deux définitions :
   π̄ = Σ_utilisées x·π / Σ_utilisées x. Une stratégie non utilisée garde alors
   sa proportion (avant le plancher et sa renormalisation).
2. Seuls les gènes mutés comptent dans π_i(s) ; un tirage s = 0 compte.
   Un +1 bloqué sur la borne compte aussi comme +1.
3. La normalisation porte sur les enfants de la génération.
4. Le balayage est séquentiel, avec changement seulement si u_i augmente
   strictement. Le résultat remplace le meilleur individu, même si F augmente.
   La meilleure solution jamais évaluée est conservée à part et retournée.
5. Les simulations du balayage comptent dans le budget. F et D ne sont pas
   recalculés pour les survivants. Avec un simulateur bruité, il faut donc
   fixer sa graine (ou revoir ce choix).
6. Choix absents de la partie B : population initiale uniforme, durées réelles,
   p_m = 1/N, M = 30, tournoi de 3, 2 élites, croisement à un point (p = 0,9),
   α = 0,5, η = 0,3, ε0 = 0,02, δ = 5, K = 10.
7. Probability Matching (non décrit dans la partie B) : une instance par joueur,
   même récompense π, p_min = ε0, Q initial = 1, β = 0,3. À ajouter au rapport.
8. `unique_zero` ne mute jamais : c'est un témoin « sans mutation ».
   `replicateur_seul` (sans balayage) sert à séparer les deux apports du jeu.

## Points à corriger ou discuter dans les parties A et B

- **Plancher** : après renormalisation, x_i(s) peut être un peu sous ε0.
  Écrire « plancher avant renormalisation ».
- **Positivité (B.5)** : avec η = 1, le facteur peut valoir 0 ; il est
  « positif ou nul ».
- **Φ et F diffèrent** : Φ somme les D_i sans les poids ω_i et ajoute le
  couplage. Maximiser Φ ne revient donc pas forcément à minimiser F.
- **Potentiel exact** : prouvé seulement si D_i ne dépend que de g_i (B.7).
  Avec un vrai simulateur, la garantie de convergence ne s'applique plus telle quelle.
- **Échelle de α** : c_ij ≤ 1 alors que D_i est en secondes. Avec α ≤ 2, le couplage
  risque d'être négligeable. Tester des valeurs plus grandes ou mettre D_i à l'échelle.
- **Partie A** : le sujet demande au moins trois approches combinant jeu et
  métaheuristique (ou voisines). D'après leur description en A.4, Foy et al.
  n'utilisent pas de jeu et Abdelghaffar et Rakha pas de métaheuristique.
  Ajouter des travaux qui combinent les deux. Références non vérifiées ici.

## Brancher le vrai simulateur de trafic

`ProblemeJouet` n'est **pas** le modèle de trafic. Créer une classe :

    class ProblemeTrafic(Probleme):
        def __init__(self):
           super().__init__(n, g_min, g_max, aretes, poids=trafic_par_intersection)

        def retards(self, g):
            return D   # tableau de taille n, une seule simulation

puis `lancer("hybride", ProblemeTrafic(), Config(), graine=0)`.
Pour une autre famille (B.8), `retards` doit aussi donner une valeur par dimension.
