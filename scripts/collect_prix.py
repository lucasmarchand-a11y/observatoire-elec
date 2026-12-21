"""Collecte des prix spot day-ahead France (ENTSO-E Transparency Platform).

Ce que fait le script :
1. lit le jeton ENTSOE_TOKEN (fichier .env en local, GitHub Secret en ligne) ;
2. récupère les prix des 3 derniers jours et de demain s'ils sont publiés ;
3. les ajoute à docs/data/prix.csv sans créer de doublon.

Columns of prix.csv: horodatage_utc (key), horodatage_paris (derived, recomputed
on every run), prix_eur_mwh.

Depuis octobre 2025, le marché day-ahead européen est au pas de 15 minutes :
on reçoit donc 96 prix par jour (24 avant cette date). Le script accepte les deux.

Lancer en local :  python scripts/collect_prix.py
Source : ENTSO-E Transparency Platform.
"""
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from entsoe import EntsoePandasClient
from entsoe.exceptions import NoMatchingDataError

from csv_utils import COLONNE_TEMPS, ecrire_csv, fusionner, lire_csv

FICHIER_CSV = Path(__file__).resolve().parent.parent / "docs" / "data" / "prix.csv"
ZONE = "FR"  # zone de prix France


def lire_jeton() -> str:
    """Récupère le jeton sans jamais l'écrire dans le code ni l'afficher."""
    load_dotenv()  # en local : charge le fichier .env s'il existe (sur GitHub, il n'y en a pas)
    jeton = os.getenv("ENTSOE_TOKEN")
    if not jeton:
        # Message volontairement clair : c'est celui que tu verras dans les logs à l'exo de débogage
        sys.exit("Erreur : la variable ENTSOE_TOKEN est absente (fichier .env ou secret GitHub).")
    return jeton


def telecharger(jeton: str) -> pd.Series:
    """Demande à ENTSO-E les prix de J-3 jusqu'à la fin de demain (heure de Paris)."""
    client = EntsoePandasClient(api_key=jeton)
    aujourdhui = pd.Timestamp.now(tz="Europe/Paris").normalize()  # aujourd'hui à 00:00
    debut = aujourdhui - pd.Timedelta(days=3)
    fin = aujourdhui + pd.Timedelta(days=2)  # couvre toute la journée de demain
    return client.query_day_ahead_prices(ZONE, start=debut, end=fin)


def vers_tableau(serie: pd.Series) -> pd.DataFrame:
    """Transforme la série de prix (index = date) en tableau à 2 colonnes, en UTC.

    Fonction sans appel réseau : on peut la tester avec une série fabriquée (exo 5).
    """
    df = serie.rename("prix_eur_mwh").reset_index()
    df.columns = [COLONNE_TEMPS, "prix_eur_mwh"]
    df[COLONNE_TEMPS] = pd.to_datetime(df[COLONNE_TEMPS], utc=True).dt.strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    df["prix_eur_mwh"] = df["prix_eur_mwh"].round(2)
    return df


def add_paris_time(df: pd.DataFrame) -> pd.DataFrame:
    """Add a "horodatage_paris" column: the same instant in Paris local time.

    The value keeps the UTC offset (e.g. 2026-12-15T00:00:00+01:00), so the
    repeated hour on the October clock change stays unambiguous.
    Pure function (no network): it is applied to the whole table after the merge,
    so older rows get the column too.
    """
    if df.empty:
        return df
    df = df.copy()
    paris = pd.to_datetime(df[COLONNE_TEMPS], utc=True).dt.tz_convert("Europe/Paris")
    # strftime gives "+0100": we add the ":" to get the ISO form "+01:00"
    texte = paris.dt.strftime("%Y-%m-%dT%H:%M:%S%z")
    df["horodatage_paris"] = texte.str[:-2] + ":" + texte.str[-2:]
    return df[[COLONNE_TEMPS, "horodatage_paris", "prix_eur_mwh"]]


def main() -> None:
    jeton = lire_jeton()
    try:
        serie = telecharger(jeton)
    except NoMatchingDataError:
        print("Aucun prix disponible sur la période demandée, rien à faire.")
        return
    nouveau = vers_tableau(serie)
    resultat = add_paris_time(fusionner(lire_csv(FICHIER_CSV), nouveau))
    ecrire_csv(resultat, FICHIER_CSV)
    print(f"{len(nouveau)} prix reçus, {len(resultat)} lignes au total dans {FICHIER_CSV.name}")


if __name__ == "__main__":
    main()
