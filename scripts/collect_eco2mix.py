"""Collecte des données éCO2mix (RTE, via la plateforme ODRÉ).

Ce que fait le script :
1. appelle l'API publique éCO2mix (pas de clé nécessaire) ;
2. récupère les dernières 24 h au pas de 15 minutes ;
3. les ajoute au fichier docs/data/eco2mix.csv sans créer de doublon.

Lancer en local :  python scripts/collect_eco2mix.py
Source : éCO2mix, RTE / ODRÉ, Licence Ouverte 2.0.
"""
from pathlib import Path

import pandas as pd
import requests

from csv_utils import COLONNE_TEMPS, ecrire_csv, fusionner, lire_csv

# Adresse de l'API (format "Explore v2.1" d'Opendatasoft, endpoint "records")
URL_API = (
    "https://odre.opendatasoft.com/api/explore/v2.1/catalog/datasets/"
    "eco2mix-national-tr/records"
)

# Colonnes à garder : nom dans l'API -> nom dans notre CSV
COLONNES = {
    "date_heure": COLONNE_TEMPS,
    "consommation": "consommation_mw",
    "nucleaire": "nucleaire_mw",
    "eolien": "eolien_mw",
    "solaire": "solaire_mw",
    "hydraulique": "hydraulique_mw",
    "gaz": "gaz_mw",
    "taux_co2": "taux_co2_g_kwh",
}

# Fichier de sortie, dans docs/ pour que le site puisse le lire (exo 4)
FICHIER_CSV = Path(__file__).resolve().parent.parent / "docs" / "data" / "eco2mix.csv"


def telecharger(jours: int = 1) -> list[dict]:
    """Appelle l'API et renvoie la liste brute des enregistrements.

    24 h au pas de 15 min = 96 lignes, ce qui tient dans une seule page
    (l'API renvoie 100 lignes maximum par appel).
    """
    parametres = {
        "select": ",".join(COLONNES.keys()),
        # On filtre les dernières 24 h et on ignore les lignes encore vides
        "where": f"date_heure >= now(days=-{jours}) and consommation is not null",
        "order_by": "date_heure",
        "limit": 100,
    }
    reponse = requests.get(URL_API, params=parametres, timeout=30)
    reponse.raise_for_status()  # stoppe le script avec une erreur claire si l'API répond mal
    return reponse.json()["results"]


def vers_tableau(enregistrements: list[dict]) -> pd.DataFrame:
    """Transforme la réponse JSON en tableau propre (sans appel réseau, donc testable)."""
    df = pd.DataFrame(enregistrements)
    if df.empty:
        return pd.DataFrame(columns=list(COLONNES.values()))
    df = df[list(COLONNES.keys())].rename(columns=COLONNES)
    # Horodatage normalisé en UTC, format ISO lisible par JavaScript : 2026-12-15T13:00:00Z
    df[COLONNE_TEMPS] = pd.to_datetime(df[COLONNE_TEMPS], utc=True).dt.strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    return df


def main() -> None:
    nouveau = vers_tableau(telecharger())
    ancien = lire_csv(FICHIER_CSV)
    resultat = fusionner(ancien, nouveau)
    ecrire_csv(resultat, FICHIER_CSV)
    print(f"{len(nouveau)} lignes reçues, {len(resultat)} lignes au total dans {FICHIER_CSV.name}")


# Ce bloc ne s'exécute que si on lance le fichier directement (pas lors d'un import par les tests)
if __name__ == "__main__":
    main()
