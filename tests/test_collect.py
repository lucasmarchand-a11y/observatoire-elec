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
