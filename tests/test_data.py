"""Tests de validité des CSV réellement présents dans le repo (docs/data/).

Si un fichier n'existe pas encore, le test est "skipped" (ignoré) au lieu d'échouer.
"""
from pathlib import Path

import pandas as pd
import pytest

DOSSIER_DATA = Path(__file__).resolve().parent.parent / "docs" / "data"


def lire(nom: str) -> pd.DataFrame:
    chemin = DOSSIER_DATA / nom
    if not chemin.exists():
        pytest.skip(f"{nom} n'existe pas encore")
    return pd.read_csv(chemin)


@pytest.mark.parametrize("nom", ["eco2mix.csv", "prix.csv"])
def test_pas_de_doublon_et_trie(nom):
    df = lire(nom)
    assert not df["horodatage_utc"].duplicated().any(), "horodatage en double"
    assert df["horodatage_utc"].is_monotonic_increasing, "lignes non triées"


def test_eco2mix_colonnes():
    df = lire("eco2mix.csv")
    attendues = {"horodatage_utc", "consommation_mw", "nucleaire_mw", "eolien_mw",
                 "solaire_mw", "hydraulique_mw", "gaz_mw", "taux_co2_g_kwh"}
    assert attendues.issubset(df.columns)


def test_eco2mix_consommation_plausible():
    df = lire("eco2mix.csv")
    # La consommation française reste entre ~25 et ~105 GW
    assert df["consommation_mw"].between(20_000, 110_000).all()


def test_prix_colonnes_et_plage_plausible():
    df = lire("prix.csv")
    # "horodatage_paris" is optional until the bot regenerates the CSV with it
    assert list(df.columns) in (
        ["horodatage_utc", "prix_eur_mwh"],
        ["horodatage_utc", "horodatage_paris", "prix_eur_mwh"],
    )
    # Les prix day-ahead peuvent être négatifs ; les bornes du marché sont autour de -500 et +4 000 €/MWh
    assert df["prix_eur_mwh"].between(-500, 5000).all()


def test_prix_heure_paris_coherente():
    df = lire("prix.csv")
    if "horodatage_paris" not in df.columns:
        pytest.skip("prix.csv n'a pas encore la colonne horodatage_paris")
    # Both columns must describe the same instant
    utc = pd.to_datetime(df["horodatage_utc"], utc=True)
    paris = pd.to_datetime(df["horodatage_paris"], utc=True)
    assert (utc == paris).all()
