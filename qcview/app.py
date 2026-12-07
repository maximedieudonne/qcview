"""
Webapp QC (Flask) : visualisation des fichiers d'un dossier QC et suivi de revue.

Routes :
  /                        page de l'application (templates/index.html)
  /api/data                index du dossier QC (index.collect)
  /api/qc       GET/POST   revues : lecture / enregistrement d'un statut + commentaire
  /api/csv                 contenu du fichier de suivi, pour le tableau « QC Status »
  /files/<chemin>          fichiers du dossier QC (images, pages HTML, frames)

Rien n'est calculé ici : la webapp affiche ce que le pipeline a produit.
"""

import csv
import json
from datetime import datetime
from importlib import resources
from pathlib import Path
from typing import Dict, List, Optional

from .index import Selection, collect
from .review import COLUMNS, REVIEW_FILE, load_review, review_key, save_review
from .steps import StepsMeta

DEFAULT_TITLE = "QC"


def _template(title: str) -> str:
    """Page de l'application, avec son titre."""
    html = resources.files("qcview").joinpath("templates/index.html").read_text(encoding="utf-8")
    return html.replace("__TITLE__", title)


def create_app(qc_dir: Path, review_csv: Optional[Path] = None, title: str = DEFAULT_TITLE,
               sessions: Optional[Selection] = None):
    """Application Flask pour le dossier QC ``qc_dir`` (``sessions`` : voir index.load_sessions)."""
    from flask import Flask, abort, jsonify, request, send_file

    qc_dir = Path(qc_dir).resolve()
    review_csv = Path(review_csv) if review_csv else qc_dir / REVIEW_FILE
    app = Flask(__name__)

    data = collect(qc_dir, StepsMeta.load(qc_dir), sessions)
    status = load_review(review_csv)
    page = _template(title)

    @app.route("/")
    def index():
        return page, 200, {"Content-Type": "text/html; charset=utf-8"}

    @app.route("/api/data")
    def api_data():
        return jsonify(data)

    @app.route("/api/qc", methods=["GET"])
    def api_qc_get():
        return jsonify(status)

    @app.route("/api/qc", methods=["POST"])
    def api_qc_post():
        body = request.get_json()
        status[review_key(body["sub"], body["ses"], body["step_key"])] = {
            "status": body["status"],
            "comment": body.get("comment", ""),
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        }
        save_review(review_csv, status)
        return jsonify({"ok": True})

    @app.route("/api/csv")
    def api_csv():
        columns = list(COLUMNS)
        rows: List[Dict] = []
        if review_csv.exists():
            with open(review_csv, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames:
                    columns = list(reader.fieldnames)
                rows = [dict(row) for row in reader]
        return jsonify({"columns": columns, "rows": rows})

    @app.route("/files/<path:rel_path>")
    def serve_file(rel_path):
        full = (qc_dir / rel_path).resolve()
        # Seuls les fichiers DU dossier QC sont servis (pas de « ../ »).
        if qc_dir not in full.parents or not full.is_file():
            abort(404)
        return send_file(str(full))

    return app


def run_server(
    qc_dir: Path,
    host: str = "127.0.0.1",
    port: int = 5050,
    review_csv: Optional[Path] = None,
    title: str = DEFAULT_TITLE,
    sessions: Optional[Selection] = None,
) -> None:
    """Lance le serveur (Ctrl+C pour arrêter)."""
    qc_dir = Path(qc_dir).resolve()
    review_csv = Path(review_csv) if review_csv else qc_dir / REVIEW_FILE
    print(f"\n  {title}  →  http://{host}:{port}")
    print(f"  Dossier QC : {qc_dir}")
    print(f"  Suivi      : {review_csv}")
    if sessions is not None:
        print(f"  Sélection  : {len(sessions)} entrée(s)")
    print("  Ctrl+C pour arrêter\n")
    app = create_app(qc_dir, review_csv, title, sessions)
    app.run(host=host, port=port, debug=False, use_reloader=False)


def export_html(qc_dir: Path, output: Optional[Path] = None, title: str = DEFAULT_TITLE,
                sessions: Optional[Selection] = None) -> Path:
    """
    Rapport HTML autonome (sans serveur), à ouvrir dans un navigateur.

    Les chemins des images sont relatifs au dossier QC : le fichier doit rester
    dans ce dossier (défaut : <qc_dir>/QC_report.html). Les revues faites dans
    ce rapport sont gardées dans le navigateur (localStorage), pas dans le CSV.
    """
    qc_dir = Path(qc_dir).resolve()
    output = Path(output) if output else qc_dir / "QC_report.html"
    data = collect(qc_dir, StepsMeta.load(qc_dir), sessions)
    script = (
        "<script>\nwindow._QC = {\n"
        f"  data: {json.dumps(data, ensure_ascii=False)}\n"
        "};\n</script>\n"
    )
    html = _template(title).replace("</head>", script + "</head>", 1)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8")
    return output
