# Observatoire des prix de l'électricité

[![Collecte des données](https://github.com/lucasmarchand-a11y/observatoire-elec/actions/workflows/collect.yml/badge.svg)](https://github.com/lucasmarchand-a11y/observatoire-elec/actions/workflows/collect.yml)
[![CI](https://github.com/lucasmarchand-a11y/observatoire-elec/actions/workflows/ci.yml/badge.svg)](https://github.com/lucasmarchand-a11y/observatoire-elec/actions/workflows/ci.yml)

Un tableau de bord public des prix spot de l'électricité en France et du mix de production, mis à jour automatiquement chaque jour. Projet de formation à GitHub, sans serveur.

**Site :** https://lucasmarchand-a11y.github.io/observatoire-elec/
- `index.html` : simulateur de coût d'électricité
- `dashboard.html` : prix day-ahead, production par filière, taux de CO2

<!-- Ajoute ici une capture d'écran du dashboard : glisse l'image dans l'éditeur GitHub -->

## Architecture en 3 lignes
1. **Collecte** : `.github/workflows/collect.yml` lance chaque jour à 13:00 UTC les scripts de `scripts/`, qui ajoutent les nouvelles données dans `docs/data/*.csv` et les commitent.
2. **Affichage** : GitHub Pages publie le dossier `docs/`. La page lit les CSV dans le navigateur et trace les graphiques avec Chart.js.
3. **Qualité** : `.github/workflows/ci.yml` lance les tests pytest sur chaque Pull Request ; `main` est protégée et Dependabot surveille les dépendances.

## Sources et licences des données
| Données | Source | Licence |
|---|---|---|
| Consommation, production par filière, taux de CO2 | [éCO2mix, RTE, via ODRÉ](https://odre.opendatasoft.com/explore/dataset/eco2mix-national-tr/) | Licence Ouverte 2.0 |
| Prix day-ahead France | [ENTSO-E Transparency Platform](https://transparency.entsoe.eu/) | Conditions d'usage ENTSO-E, source citée |

Les horodatages des CSV sont en UTC ; le site affiche l'heure de Paris.

## Lancer en local
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux : source .venv/bin/activate)
pip install -r requirements.txt
cp .env.example .env            # puis colle ton jeton ENTSO-E dans .env
python scripts/collect_eco2mix.py
python scripts/collect_prix.py
pytest -v
```
Pour voir le site : extension VS Code Live Server sur `docs/index.html`.

## Licence
Code sous licence MIT. Les données restent soumises aux licences de leurs sources.
