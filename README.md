# Customer Value Demo — Italy Pilot

Démo interactive pour le COMEX : matérialiser l'écart entre une vue **portefeuille agrégée** (modèle naïf actuel) et une vue **POD-level granulaire** (backbone proposé).

## Contexte business

- **Pays cible** : Italie (1 des 3 pays pilotes, avec Australie et Pays-Bas)
- **Échelle simulée** : ~1,5M PODs, ~825M€ CA annuel, ~150M€ marge brute
- **Objectif de la démo** : montrer en € le coût d'un pilotage à mauvaise granularité

## Structure

```
customer_value_demo/
├── app.py                 # Streamlit app (3 onglets : Portefeuille, Modèle vs Réalité, Simulateur)
├── data_generator.py      # Génère un portefeuille italien synthétique réaliste
├── models.py              # Moteurs : survival, volume, revenue (naïf vs granulaire)
├── config.py              # Paramètres business centralisés
├── requirements.txt
└── README.md
```

## Quick start

```bash
pip install -r requirements.txt
streamlit run app.py
```

L'app génère le portefeuille au premier lancement (~10s pour 50k PODs représentatifs) puis met en cache.

## Le narratif de la démo (3 écrans)

1. **Portefeuille** — vue agrégée vs vue POD-level (segments, canaux, produits)
2. **Modèle vs Réalité** — projection 24 mois : naïf (churn flat 2%, volume moyen) vs granulaire (survival par cohorte, volume segmenté). Le **gap en M€** est la valeur du backbone.
3. **Simulateur** — sliders sur volatilité marché et mix canal → on voit en temps réel comment les deux modèles divergent

## Pour étendre avec Claude Code

Pistes prioritaires (par ordre d'impact démo) :
- Calibrer les hazard rates par segment sur des données réelles (cf. `models.py::granular_survival`)
- Ajouter un module **hedging** pour montrer l'impact volatilité côté sourcing
- Ajouter une vue **closed-loop** : value réalisée vs value forecast (problème #3 du slide 2)
- Branch un export PDF du scénario pour les COMEX members

## Données

100% synthétiques. Aucune donnée client réelle. Calibré sur les ordres de grandeur du marché italien retail et les KPIs du slide 3.
