"""Petits outils partagés par les scripts de collecte.

Ce fichier ne télécharge rien : il sait seulement lire, fusionner et écrire
un CSV. On l'isole ici pour pouvoir le tester facilement (exo 5).
"""
from pathlib import Path
import pandas as pd

# Nom de la colonne qui sert d'identifiant unique à chaque ligne
COLONNE_TEMPS = "horodatage_utc"


def fusionner(ancien: pd.DataFrame, nouveau: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les nouvelles lignes aux anciennes, sans doublon, triées par date.

    Si une même date existe des deux côtés, on garde la version la plus
    récente (celle de `nouveau`) : la source a pu corriger une valeur.
    C'est ce qui rend le script "idempotent" : le relancer ne crée pas de doublons.
    """
    tout = pd.concat([ancien, nouveau], ignore_index=True)
    tout = tout.drop_duplicates(subset=COLONNE_TEMPS, keep="last")
    tout = tout.sort_values(COLONNE_TEMPS).reset_index(drop=True)
    return tout


def lire_csv(chemin: Path) -> pd.DataFrame:
    """Lit le CSV existant, ou renvoie un tableau vide au premier lancement."""
    if chemin.exists():
        return pd.read_csv(chemin)
    return pd.DataFrame()


def ecrire_csv(df: pd.DataFrame, chemin: Path) -> None:
    """Écrit le CSV en créant le dossier si besoin."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, index=False)
