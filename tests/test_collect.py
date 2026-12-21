"""Tests des scripts de collecte, SANS appel réseau.

On utilise une réponse d'API enregistrée dans tests/fixtures/ (une "fixture") :
les tests sont rapides, ne dépendent pas d'internet et ne consomment pas de quota.
"""
import json
from pathlib import Path

import pandas as pd
import pytest

from collect_eco2mix import COLONNES, vers_tableau as eco2mix_vers_tableau
from csv_utils import COLONNE_TEMPS, fusionner

DOSSIER_FIXTURES = Path(__file__).parent / "fixtures"


def charger_fixture_eco2mix() -> list[dict]:
    texte = (DOSSIER_FIXTURES / "eco2mix_reponse.json").read_text(encoding="utf-8")
    return json.loads(texte)["results"]


# ---------- éCO2mix ----------

def test_eco2mix_colonnes_attendues():
    df = eco2mix_vers_tableau(charger_fixture_eco2mix())
    assert list(df.columns) == list(COLONNES.values())


def test_eco2mix_nombre_de_lignes():
    df = eco2mix_vers_tableau(charger_fixture_eco2mix())
    assert len(df) == 7


def test_eco2mix_horodatage_en_utc():
    df = eco2mix_vers_tableau(charger_fixture_eco2mix())
    # "+00:00" de l'API devient "Z" (notation UTC)
    assert df[COLONNE_TEMPS].iloc[0] == "2026-12-14T13:30:00Z"


def test_eco2mix_valeur_lue():
    df = eco2mix_vers_tableau(charger_fixture_eco2mix())
    assert df["consommation_mw"].iloc[0] == 64069


def test_eco2mix_reponse_vide():
    df = eco2mix_vers_tableau([])
    assert df.empty


# ---------- Prix ENTSO-E ----------

def test_prix_conversion_heure_paris_vers_utc():
    # Tant que collect_prix.py (exo 3B) n'existe pas, ce test est ignoré ("skipped") au lieu d'échouer
    prix_vers_tableau = pytest.importorskip("collect_prix").vers_tableau
    # Série fabriquée à la main : 2 prix au pas de 15 min, en heure de Paris (UTC+1 en hiver)
    index = pd.date_range("2026-12-15 00:00", periods=2, freq="15min", tz="Europe/Paris")
    serie = pd.Series([80.123, 75.0], index=index)
    df = prix_vers_tableau(serie)
    assert list(df.columns) == [COLONNE_TEMPS, "prix_eur_mwh"]
    assert df[COLONNE_TEMPS].tolist() == ["2026-12-14T23:00:00Z", "2026-12-14T23:15:00Z"]
    assert df["prix_eur_mwh"].tolist() == [80.12, 75.0]  # arrondi à 2 décimales


def paris_time_of(utc_values: list[str]) -> list[str]:
    """Helper: run add_paris_time on hand-built UTC timestamps, return the Paris column."""
    add_paris_time = pytest.importorskip("collect_prix").add_paris_time
    df = pd.DataFrame({COLONNE_TEMPS: utc_values, "prix_eur_mwh": [50.0] * len(utc_values)})
    return add_paris_time(df)["horodatage_paris"].tolist()


def test_prix_add_paris_time_winter_and_column_order():
    add_paris_time = pytest.importorskip("collect_prix").add_paris_time
    df = pd.DataFrame({COLONNE_TEMPS: ["2026-12-14T23:00:00Z"], "prix_eur_mwh": [80.12]})
    result = add_paris_time(df)
    assert list(result.columns) == [COLONNE_TEMPS, "horodatage_paris", "prix_eur_mwh"]
    assert result["horodatage_paris"].tolist() == ["2026-12-15T00:00:00+01:00"]


def test_prix_add_paris_time_summer():
    assert paris_time_of(["2026-07-01T12:00:00Z"]) == ["2026-07-01T14:00:00+02:00"]


def test_prix_add_paris_time_clock_change():
    # On 25 Oct 2026, 02:15 Paris time happens twice: the offset tells them apart
    assert paris_time_of(["2026-10-25T00:15:00Z", "2026-10-25T01:15:00Z"]) == [
        "2026-10-25T02:15:00+02:00",
        "2026-10-25T02:15:00+01:00",
    ]


def test_prix_add_paris_time_empty():
    add_paris_time = pytest.importorskip("collect_prix").add_paris_time
    assert add_paris_time(pd.DataFrame()).empty


# ---------- Fusion (idempotence) ----------

def test_fusion_sans_doublon():
    df = eco2mix_vers_tableau(charger_fixture_eco2mix())
    # Fusionner deux fois les mêmes données ne doit pas doubler les lignes
    assert len(fusionner(df, df)) == len(df)


def test_fusion_garde_la_valeur_la_plus_recente_et_trie():
    ancien = pd.DataFrame({COLONNE_TEMPS: ["2026-12-15T10:00:00Z", "2026-12-15T09:00:00Z"], "v": [1, 2]})
    nouveau = pd.DataFrame({COLONNE_TEMPS: ["2026-12-15T10:00:00Z"], "v": [99]})
    resultat = fusionner(ancien, nouveau)
    assert resultat[COLONNE_TEMPS].tolist() == ["2026-12-15T09:00:00Z", "2026-12-15T10:00:00Z"]
    assert resultat["v"].tolist() == [2, 99]
