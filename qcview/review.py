"""
Suivi de revue : statut (pass / fail) et commentaire par sujet, session et étape.

Fichier CSV, par défaut <qc_dir>/QC_status.csv, une ligne par
(sub, ses, step_key) avec le DERNIER statut enregistré :

    sub,ses,step_key,status,comment,timestamp
    sub-CTS20,ses-SPpre,01a-deepseganat,pass,segmentation correcte,2026-12-03T15:02:11
"""

import csv
from pathlib import Path
from typing import Dict

REVIEW_FILE = "QC_status.csv"
COLUMNS = ["sub", "ses", "step_key", "status", "comment", "timestamp"]


def review_key(sub: str, ses: str, step_key: str) -> str:
    """Clé interne d'une revue : "sub|ses|step_key"."""
    return f"{sub}|{ses}|{step_key}"


def load_review(csv_path: Path) -> Dict[str, dict]:
    """{"sub|ses|step_key": {"status", "comment", "timestamp"}} ; vide si le fichier manque."""
    status: Dict[str, dict] = {}
    if not Path(csv_path).exists():
        return status
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            status[review_key(row["sub"], row["ses"], row["step_key"])] = {
                "status": row["status"],
                "comment": row.get("comment", ""),
                "timestamp": row.get("timestamp", ""),
            }
    return status


def save_review(csv_path: Path, status: Dict[str, dict]) -> None:
    """Réécrit le CSV complet à partir du dictionnaire de revues."""
    csv_path = Path(csv_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for key, val in status.items():
            sub, ses, step_key = key.split("|", 2)
            w.writerow(
                {
                    "sub": sub,
                    "ses": ses,
                    "step_key": step_key,
                    "status": val["status"],
                    "comment": val.get("comment", ""),
                    "timestamp": val.get("timestamp", ""),
                }
            )
