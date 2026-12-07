"""
Ligne de commande : qcview serve | export.

    qcview serve <dossier_qc> [--port 5050] [--host 127.0.0.1] [--title …] [--review-csv …] [--sessions …]
    qcview export <dossier_qc> [--output rapport.html] [--title …] [--sessions …]
"""

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from .app import DEFAULT_TITLE, export_html, run_server
from .index import load_sessions


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qcview",
        description="Visualisation et suivi des fichiers QC d'un pipeline.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    serve = sub.add_parser("serve", help="lance la webapp sur un dossier QC")
    serve.add_argument("qc_dir", type=Path, help="dossier QC (contient les sous-dossiers sub-*)")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=5050)
    serve.add_argument("--title", default=DEFAULT_TITLE, help="titre affiché")
    serve.add_argument(
        "--review-csv", type=Path, default=None,
        help="fichier de suivi (défaut : <dossier_qc>/QC_status.csv)",
    )

    export = sub.add_parser("export", help="écrit un rapport HTML autonome (sans serveur)")
    export.add_argument("qc_dir", type=Path)
    export.add_argument("--output", type=Path, default=None, help="défaut : <dossier_qc>/QC_report.html")
    export.add_argument("--title", default=DEFAULT_TITLE)

    for p in (serve, export):
        p.add_argument(
            "--sessions", type=Path, default=None,
            help="fichier listant les sujets (« sub-X ») ou sessions (« sub-X ses-Y ») à afficher ; défaut : tout",
        )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = _parser().parse_args(argv)
    if not args.qc_dir.is_dir():
        print(f"Dossier QC introuvable : {args.qc_dir}", file=sys.stderr)
        return 2
    sessions = load_sessions(args.sessions) if args.sessions else None
    if args.command == "serve":
        run_server(args.qc_dir, host=args.host, port=args.port, review_csv=args.review_csv, title=args.title,
                   sessions=sessions)
    else:
        print(f"Rapport écrit : {export_html(args.qc_dir, args.output, title=args.title, sessions=sessions)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
