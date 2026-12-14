"""
Métadonnées des étapes : qc_steps.json, écrit par le pipeline dans le dossier QC.

Format :
    {
      "steps": {
        "01a-cropanat": {
          "label": "Crop anat",
          "color": "#5b9bd5",
          "checks": {
            "cylinder": {"label": "Cylindre de crop", "description": "…"}
          }
        }
      }
    }

Tout est facultatif : une étape ou un contrôle absent du fichier est affiché
avec son nom brut, en gris. Sans fichier, la webapp fonctionne quand même.
"""

import json
import os
from pathlib import Path
from typing import Dict, Optional

STEPS_FILE = "qc_steps.json"
DEFAULT_COLOR = "#888888"


class StepsMeta:
    """Libellés, couleurs et descriptions des étapes et de leurs contrôles."""

    def __init__(self, steps: Optional[Dict[str, dict]] = None):
        self.steps: Dict[str, dict] = steps or {}

    @classmethod
    def load(cls, qc_dir: Path) -> "StepsMeta":
        """Lit <qc_dir>/qc_steps.json ; métadonnées vides si le fichier est absent."""
        path = Path(qc_dir) / STEPS_FILE
        if not path.exists():
            return cls()
        return cls(json.loads(path.read_text(encoding="utf-8")).get("steps", {}))

    def step_label(self, step_key: str) -> str:
        return self.steps.get(step_key, {}).get("label", step_key)

    def step_color(self, step_key: str) -> str:
        return self.steps.get(step_key, {}).get("color", DEFAULT_COLOR)

    def check_meta(self, step_key: str, check: str) -> dict:
        """{"label": …, "description": …} d'un contrôle (nom brut par défaut)."""
        checks = self.steps.get(step_key, {}).get("checks", {})
        meta = checks.get(check, {})
        return {"label": meta.get("label", check), "description": meta.get("description", "")}


def write_steps(qc_dir: Path, steps: Dict[str, dict]) -> Path:
    """
    Écrit <qc_dir>/qc_steps.json (à appeler par le pipeline qui produit les figures).

    Les étapes déjà présentes dans le fichier et absentes de ``steps`` sont
    conservées : plusieurs étapes d'un pipeline peuvent chacune y ajouter les leurs.
    """
    path = Path(qc_dir) / STEPS_FILE
    current = StepsMeta.load(qc_dir).steps
    current.update(steps)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Écriture atomique (fichier temporaire puis os.replace) : plusieurs jobs
    # SLURM écrivent ce fichier en parallèle, un lecteur ne doit jamais voir un
    # fichier à moitié écrit.
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps({"steps": current}, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    return path
