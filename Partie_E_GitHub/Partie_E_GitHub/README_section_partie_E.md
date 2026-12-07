# Partie E : expérimentation

Depuis `source/` :

    python -m experiences.lancer_E        # 30 graines x 7 méthodes x 7 instances (~15 min)
    python -m experiences.sensibilite     # sensibilité α, η, ε0, δ, K (~10 min)
    python -m experiences.sensibilite --ag   # sensibilité p_m et M, hybride et AG uniforme (~6 min)
    python -m experiences.statistiques    # tableaux et Wilcoxon + Holm

Résultats dans `resultats/`. Dépendances ajoutées : pandas, scipy (Wilcoxon, L-BFGS-B).
