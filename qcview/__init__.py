"""
qcview — visualisation et suivi des fichiers de contrôle qualité d'un pipeline.

Le pipeline produit ses figures et les nomme selon la convention de
qcview.naming ; il décrit ses étapes dans qc_steps.json (qcview.steps).
qcview les indexe, les affiche dans une webapp et enregistre les revues
(statut + commentaire).
"""

from .naming import QCName, make_qc_name, parse_qc_filename, parse_qc_frames_folder
from .steps import STEPS_FILE, StepsMeta, write_steps

__version__ = "0.1.0"
__all__ = [
    "QCName",
    "make_qc_name",
    "parse_qc_filename",
    "parse_qc_frames_folder",
    "STEPS_FILE",
    "StepsMeta",
    "write_steps",
]
