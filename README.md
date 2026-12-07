# qcview

Visualisation et suivi des fichiers de **contrôle qualité** (QC) produits par
un pipeline d'imagerie : une webapp locale pour parcourir les figures par
sujet, session et étape, comparer sessions et méthodes, et noter chaque étape
(pass / fail + commentaire).

qcview **ne fabrique aucune figure** et ne connaît aucun pipeline. Le pipeline
produit ses figures ; qcview les organise, les affiche et enregistre les revues.

```
pipeline (ex. spinalflow)                     qcview
─────────────────────────                     ──────
fabrique les figures (matplotlib, SCT…)
les nomme avec qcview.make_qc_name()  ──►     convention de nommage (naming.py)
décrit ses étapes : qc_steps.json     ──►     libellés, couleurs, descriptions (steps.py)
                                              indexe le dossier QC (index.py)
                                              webapp + suivi des revues (app.py, review.py)
```

## Installation

Dans le projet qui produit les figures (par exemple un pipeline géré avec uv) :

```bash
uv add --editable ../qcview          # pendant le développement : dépôt local
```

Pour développer qcview lui-même :

```bash
cd qcview
uv sync
uv run qcview --help
```

## Utilisation

```bash
uv run qcview serve <dossier_qc>                 # webapp sur http://127.0.0.1:5050
uv run qcview serve <dossier_qc> --port 5060 --title "SpinalFlow QC"
uv run qcview export <dossier_qc>                # rapport HTML autonome (sans serveur)
uv run qcview serve <dossier_qc> --sessions selection.txt   # seulement les sessions listées
```

`--sessions` (serve et export) limite l'affichage aux sujets ou sessions
listés dans un fichier texte, une entrée par ligne : `sub-X` (toutes ses
sessions) ou `sub-X ses-Y`. Les lignes vides ou commençant par `#` sont
ignorées. Les fichiers ne sont ni déplacés ni supprimés.

`<dossier_qc>` contient un sous-dossier par sujet (`sub-*/`), et
facultativement `qc_steps.json`. Les revues sont enregistrées dans
`<dossier_qc>/QC_status.csv`.

Dans la webapp : `↑` `↓` contrôle précédent / suivant, `←` `→` vue (axial,
sagittal, coronal) ou image de la série, `P` pass, `F` fail ; le commentaire
est enregistré en quittant le champ ou avec Entrée.

## Côté pipeline : produire des fichiers lisibles par qcview

```python
from qcview import make_qc_name, write_steps

name = make_qc_name("sub-CTS20", "ses-SPpre", img="T2", step_key="01a-deepseganat",
                    check="deepseg", ax="sagittal")
fig.savefig(name.path(qc_dir))       # <qc_dir>/sub-CTS20/sub-CTS20_ses-SPpre_img-T2_step-01a-deepseganat_QC-deepseg_ax-sagittal.png

write_steps(qc_dir, {
    "01a-deepseganat": {
        "label": "DeepSeg T2",
        "color": "#5b9bd5",
        "checks": {"deepseg": {"label": "Segmentation de la moelle",
                               "description": "QC : la segmentation suit le cordon."}},
    },
})
```

Le contrat complet (arborescence, grammaire des noms, format de
`qc_steps.json`, fichier de suivi) est décrit dans
[doc/convention.md](doc/convention.md).

## Organisation du code

```
qcview/
├── naming.py            grammaire des noms : make_qc_name, parse_qc_filename, parse_qc_frames_folder
├── steps.py             qc_steps.json : StepsMeta (lecture), write_steps (écriture par le pipeline)
├── index.py             collect() : parcours du dossier QC → structure de la webapp
├── review.py            suivi : QC_status.csv (dernier statut par sujet / session / étape)
├── app.py               webapp Flask, export HTML autonome
├── cli.py               qcview serve | export
└── templates/index.html interface (HTML + JavaScript)
```
