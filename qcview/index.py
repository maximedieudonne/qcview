"""
Indexation du dossier QC : <qc_dir>/<sub>/<fichiers> → structure lue par la webapp.

Structure renvoyée :
{
  sub: {
    "sessions": [ses, ...],
    ses: [                                     # une entrée par étape, triées par clé
      {
        "key": "01a-cropanat", "label": "…", "color": "#5b9bd5",
        "checks": [
          {   # une vue par axe
            "key": "QC-cylinder", "label": "…", "description": "…",
            "is_plot": false, "is_frames": false, "is_html": false,
            "has_methods": false, "methods": [], "axes": ["sagittal"],
            "images": {"sagittal": {"id": "…", "path": "sub-X/….png"}},
          },
          {   # plusieurs variantes (meth-…)
            "key": "QC-overlay", "has_methods": true, "methods": ["nostep3", "sct123"],
            "images_by_method": {"nostep3": {"axial": {"id": "…", "path": "…"}}, …},
            # graphique sans axe à variantes : {"geom": {"plot": {"id", "path"}}, …}
          },
          {   # graphique sans axe        → "item": {"id", "type": "image", "path"}
              # page HTML                 → "is_html": true, "item" ou "html_by_ax"
              # série d'images (_frames)  → "is_frames": true, "frames_dir", "n_frames"
          },
        ],
      },
    ],
  },
}

Les chemins sont relatifs au dossier QC.
"""

from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from .naming import parse_qc_filename, parse_qc_frames_folder
from .steps import StepsMeta

_AXES_ORDER = ("axial", "sagittal", "coronal")


# Sélection de sessions : {(sub, ses)} ; ses = "*" pour toutes les sessions du sujet
Selection = Set[Tuple[str, str]]


def load_sessions(path: Path) -> Selection:
    """
    Lit un fichier de sélection : une ligne par sujet (« sub-X ») ou par
    session (« sub-X ses-Y », séparés par des espaces ou une tabulation).
    Les lignes vides et celles qui commencent par « # » sont ignorées.
    """
    selection: Selection = set()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if not fields or fields[0].startswith("#"):
            continue
        selection.add((fields[0], fields[1] if len(fields) > 1 else "*"))
    return selection


def _selected(selection: Optional[Selection], sub: str, ses: str) -> bool:
    return selection is None or (sub, ses) in selection or (sub, "*") in selection


def collect(qc_dir: Path, meta: StepsMeta, sessions: Optional[Selection] = None) -> Dict:
    """
    Parcourt <qc_dir>/sub-*/ et renvoie la structure décrite en tête de module.
    ``sessions`` (voir load_sessions) limite l'index aux sessions listées.
    """
    qc_dir = Path(qc_dir)
    data: Dict = {}
    if not qc_dir.exists():
        return data

    for sub_dir in sorted(qc_dir.iterdir()):
        if not sub_dir.is_dir() or not sub_dir.name.startswith("sub-"):
            continue
        sub = sub_dir.name

        # Images (.png) et pages interactives (.html) : même convention de nom
        parsed: List = []
        for png in sorted(sub_dir.glob("*.png")):
            qcn = parse_qc_filename(png.name)
            if qcn:
                parsed.append((qcn, str(png.relative_to(qc_dir)), False))
        for html_f in sorted(sub_dir.glob("*.html")):
            qcn = parse_qc_filename(html_f.name)
            if qcn:
                parsed.append((qcn, str(html_f.relative_to(qc_dir)), True))

        # Séries d'images : dossiers *_frames contenant vol_XXXX.png
        parsed_frames: List = []
        for frames_dir in sorted(sub_dir.glob("*_frames")):
            if not frames_dir.is_dir():
                continue
            qcn = parse_qc_frames_folder(frames_dir.name)
            if qcn:
                n_frames = len(list(frames_dir.glob("vol_*.png")))
                if n_frames > 0:
                    parsed_frames.append((qcn, str(frames_dir.relative_to(qc_dir)), n_frames))

        if not parsed and not parsed_frames:
            continue

        parsed = [x for x in parsed if _selected(sessions, sub, x[0].ses)]
        parsed_frames = [x for x in parsed_frames if _selected(sessions, sub, x[0].ses)]
        if not parsed and not parsed_frames:
            continue

        sub_sessions = sorted({q.ses for q, _, _h in parsed} | {q.ses for q, _, _ in parsed_frames})
        data[sub] = {"sessions": sub_sessions}

        for ses in sub_sessions:
            ses_items = [(q, p, is_html) for q, p, is_html in parsed if q.ses == ses]

            # Regroupement par étape puis par contrôle
            steps_dict: Dict[str, Dict[str, List]] = OrderedDict()
            for qcn, path, is_html in ses_items:
                checks = steps_dict.setdefault(qcn.step_key, OrderedDict())
                checks.setdefault(f"QC-{qcn.check}", []).append((qcn, path, is_html))

            # Étapes triées par clé (« 01a-… » : ordre alphabétique = ordre du pipeline)
            steps_data = []
            for step_key in sorted(steps_dict.keys()):
                checks = []
                for check_key, items in steps_dict[step_key].items():
                    check_name = check_key[3:]  # sans « QC- »
                    cmeta = meta.check_meta(step_key, check_name)
                    html_items = [(q, p) for q, p, ih in items if ih]
                    png_items = [(q, p) for q, p, ih in items if not ih]

                    if html_items:
                        html_axes = [q.ax for q, _ in html_items if q.ax]
                        check_d: Dict = {
                            "key": check_key,
                            "label": cmeta["label"],
                            "description": cmeta["description"],
                            "is_plot": True,
                            "is_frames": False,
                            "is_html": True,
                            "has_methods": False,
                            "methods": [],
                            "axes": html_axes,
                        }
                        if html_axes:
                            check_d["html_by_ax"] = {
                                q.ax: {
                                    "id": f"{step_key}__{check_key}__{q.ax}__html",
                                    "type": "html",
                                    "path": p,
                                }
                                for q, p in html_items
                                if q.ax
                            }
                        else:
                            q, p = html_items[0]
                            check_d["item"] = {
                                "id": f"{step_key}__{check_key}__html",
                                "type": "html",
                                "path": p,
                            }
                        checks.append(check_d)
                        continue

                    methods = sorted({q.meth for q, _ in png_items if q.meth})
                    has_methods = len(methods) > 1
                    axes = [ax for ax in _AXES_ORDER if any(q.ax == ax for q, _ in png_items)]
                    is_plot = not axes
                    check_d = {
                        "key": check_key,
                        "label": cmeta["label"],
                        "description": cmeta["description"],
                        "is_plot": is_plot,
                        "is_frames": False,
                        "is_html": False,
                        "has_methods": has_methods,
                        "methods": methods,
                        "axes": axes,
                    }
                    if has_methods:
                        # Graphique sans axe : clé « plot » (sinon la clé serait None, illisible côté page)
                        check_d["images_by_method"] = {
                            meth: {
                                (q.ax or "plot"): {
                                    "id": f"{step_key}__{check_key}__{meth}__{q.ax or 'plot'}", "path": p
                                }
                                for q, p in png_items
                                if q.meth == meth
                            }
                            for meth in methods
                        }
                    elif is_plot:
                        q, p = png_items[0]
                        check_d["item"] = {
                            "id": f"{step_key}__{check_key}__plot",
                            "type": "image",
                            "path": p,
                        }
                    else:
                        check_d["images"] = {
                            q.ax: {"id": f"{step_key}__{check_key}__{q.ax}", "path": p}
                            for q, p in png_items
                            if q.ax
                        }
                    checks.append(check_d)

                steps_data.append(
                    {
                        "key": step_key,
                        "label": meta.step_label(step_key),
                        "color": meta.step_color(step_key),
                        "checks": checks,
                    }
                )

            # Séries d'images : ajoutées à leur étape (créée si besoin)
            for qcn, rel_dir, n_frames in [(q, d, n) for q, d, n in parsed_frames if q.ses == ses]:
                cmeta = meta.check_meta(qcn.step_key, qcn.check)
                frames_check: Dict = {
                    "key": f"QC-{qcn.check}",
                    "label": cmeta["label"],
                    "description": cmeta["description"],
                    "is_plot": False,
                    "is_frames": True,
                    "has_methods": False,
                    "methods": [],
                    "axes": [],
                    "frames_dir": rel_dir,
                    "n_frames": n_frames,
                    "run": qcn.run,
                }
                for step_entry in steps_data:
                    if step_entry["key"] == qcn.step_key:
                        step_entry["checks"].append(frames_check)
                        break
                else:
                    steps_data.append(
                        {
                            "key": qcn.step_key,
                            "label": meta.step_label(qcn.step_key),
                            "color": meta.step_color(qcn.step_key),
                            "checks": [frames_check],
                        }
                    )
                    steps_data.sort(key=lambda s: s["key"])

            data[sub][ses] = steps_data

    return data
