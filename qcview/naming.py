"""
Convention de nommage des fichiers QC.

Format :
  {sub}_{ses}[_{run}]_img-{img}_step-{step}[_meth-{meth}]_QC-{check}[_ax-{ax}].{png|html}
  {sub}_{ses}[_{run}]_img-{img}_step-{step}[_meth-{meth}]_QC-{check}_frames/   (dossier)

Exemples :
  sub-CTS15_ses-SPpre_img-T2_step-01a-cropanat_QC-cylinder_ax-sagittal.png
  sub-CTS15_ses-SPpre_run-01_img-EPI_step-04a-regfunc2anat_meth-sct123_QC-overlay_ax-axial.png
  sub-CTS15_ses-SPpre_run-01_img-EPI_step-07-denoising_QC-carpet.png
  sub-CTS19_ses-SPpre_run-01_img-EPI_step-02b-moco_QC-FDslice_frames/vol_0000.png …

Entités :
  sub, ses, run  entités BIDS (sub-…, ses-…, run-NN) ; run omis pour un QC de session
  img            l'image contrôlée, libre (T2, EPI…)
  step           l'étape : un numéro d'ordre puis un nom (01a-cropanat) ; l'ordre
                 alphabétique des étapes est leur ordre d'affichage
  meth           variante d'une même figure (méthodes comparées) ; omis s'il n'y
                 en a qu'une
  check          le contrôle
  ax             vue anatomique (axial, sagittal, coronal) ; omis pour un graphique

Les libellés, couleurs et descriptions des étapes et contrôles ne font pas
partie du nom : ils sont fournis par le pipeline dans qc_steps.json (steps.py).
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

EXTENSIONS = (".png", ".html")


@dataclass
class QCName:
    """Un fichier (ou dossier de frames) QC selon la convention."""

    sub: str  # "sub-CTS15"
    ses: str  # "ses-SPpre"
    img: str  # "T2" | "EPI" | …
    step_key: str  # "01a-cropanat"
    check: str  # "cylinder" | "overlay" | …
    run: Optional[str] = None  # "run-01" | None (QC de session)
    meth: Optional[str] = None  # "sct123" | None
    ax: Optional[str] = None  # "axial" | "sagittal" | "coronal" | None (graphique)

    @property
    def is_plot(self) -> bool:
        return self.ax is None

    def stem(self) -> str:
        """Nom sans extension."""
        parts = [self.sub, self.ses]
        if self.run:
            parts.append(self.run)
        parts.append(f"img-{self.img}")
        parts.append(f"step-{self.step_key}")
        if self.meth:
            parts.append(f"meth-{self.meth}")
        parts.append(f"QC-{self.check}")
        if self.ax:
            parts.append(f"ax-{self.ax}")
        return "_".join(parts)

    def filename(self, ext: str = ".png") -> str:
        """Nom de fichier (.png par défaut, ou .html pour une figure interactive)."""
        return self.stem() + ext

    def frames_dirname(self) -> str:
        """Nom du dossier d'une série d'images (vol_0000.png, vol_0001.png…)."""
        return self.stem() + "_frames"

    def path(self, qc_dir: Path, ext: str = ".png") -> Path:
        """Chemin complet : <qc_dir>/<sub>/<nom>."""
        return Path(qc_dir) / self.sub / self.filename(ext)


_ENTITIES = (
    r"^(?P<sub>sub-\w+)"
    r"_(?P<ses>ses-\w+)"
    r"(?:_(?P<run>run-\d+))?"
    r"_img-(?P<img>\w+)"
    r"_step-(?P<step_key>\d+[a-z]?-\w+)"
    r"(?:_meth-(?P<meth>\w+))?"
    r"_QC-(?P<check>\w+)"
)
_FILE_PATTERN = re.compile(_ENTITIES + r"(?:_ax-(?P<ax>\w+))?\.(?:png|html)$")
_FRAMES_PATTERN = re.compile(_ENTITIES + r"_frames$")


def _from_match(m: "re.Match[str]", with_ax: bool) -> QCName:
    return QCName(
        sub=m.group("sub"),
        ses=m.group("ses"),
        run=m.group("run"),
        img=m.group("img"),
        step_key=m.group("step_key"),
        meth=m.group("meth"),
        check=m.group("check"),
        ax=m.group("ax") if with_ax else None,
    )


def parse_qc_filename(filename: str) -> Optional[QCName]:
    """
    Déchiffre un nom de fichier QC (.png ou .html) ; None s'il ne suit pas la convention.

    >>> parse_qc_filename(
    ...     "sub-CTS15_ses-SPpre_run-01_img-EPI_step-09a-regfunc2anat_meth-sct123_QC-overlay_ax-axial.png"
    ... ).meth
    'sct123'
    """
    m = _FILE_PATTERN.match(Path(filename).name)
    return _from_match(m, with_ax=True) if m else None


def parse_qc_frames_folder(folder_name: str) -> Optional[QCName]:
    """
    Déchiffre un nom de dossier de frames ; None s'il ne suit pas la convention.

    >>> parse_qc_frames_folder(
    ...     "sub-CTS19_ses-SPpre_run-01_img-EPI_step-02b-moco_QC-FDslice_frames"
    ... ).check
    'FDslice'
    """
    m = _FRAMES_PATTERN.match(folder_name)
    return _from_match(m, with_ax=False) if m else None


def make_qc_name(
    sub: str,
    ses: str,
    img: str,
    step_key: str,
    check: str,
    run: Optional[str] = None,
    meth: Optional[str] = None,
    ax: Optional[str] = None,
) -> QCName:
    """Construit un QCName (pour nommer une figure produite par un pipeline)."""
    return QCName(
        sub=sub, ses=ses, img=img, step_key=step_key, check=check, run=run, meth=meth, ax=ax
    )
