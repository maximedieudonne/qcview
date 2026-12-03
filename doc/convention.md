# Le contrat entre un pipeline et qcview

qcview affiche n'importe quel dossier QC qui respecte les quatre règles
ci-dessous. Le pipeline écrit (1), (2) et (3) ; qcview écrit (4).

## 1. Arborescence

```
<dossier_qc>/
├── qc_steps.json                         (3) description des étapes, facultatif
├── QC_status.csv                         (4) suivi des revues, écrit par qcview
├── sub-CTS20/
│   ├── <figure>.png                      une figure
│   ├── <figure>.html                     une figure interactive (page HTML autonome)
│   └── <série>_frames/                   une série d'images parcourue avec un curseur
│       ├── vol_0000.png
│       ├── vol_0001.png
│       └── …
└── sub-CTS21/
    └── …
```

- un sous-dossier par sujet, dont le nom commence par `sub-` ; les autres
  dossiers sont ignorés ;
- un fichier qui ne suit pas la grammaire (2) est ignoré.

## 2. Grammaire des noms

```
{sub}_{ses}[_{run}]_img-{img}_step-{step}[_meth-{meth}]_QC-{check}[_ax-{ax}].png
{sub}_{ses}[_{run}]_img-{img}_step-{step}[_meth-{meth}]_QC-{check}[_ax-{ax}].html
{sub}_{ses}[_{run}]_img-{img}_step-{step}[_meth-{meth}]_QC-{check}_frames/
```

| Entité | Obligatoire | Forme | Rôle dans la webapp |
|---|---|---|---|
| `sub` | oui | `sub-<lettres/chiffres>` | sujet (colonne de gauche) |
| `ses` | oui | `ses-<…>` | session (sous le sujet) |
| `run` | non | `run-<chiffres>` | run ; omis pour un QC de session |
| `img` | oui | `img-<…>` | image contrôlée (T2, EPI…) |
| `step` | oui | `step-<numéro><lettre?>-<nom>` | étape ; **l'ordre alphabétique des clés est l'ordre d'affichage** (`00-setup`, `01a-…`, `01b-…`, `02-…`) |
| `meth` | non | `meth-<…>` | variante de la même figure : si un contrôle en a plusieurs, la webapp propose de les comparer (côte à côte ou superposées) |
| `check` | oui | `QC-<…>` | contrôle (une ligne dans l'arbre de l'étape) |
| `ax` | non | `ax-axial` \| `ax-sagittal` \| `ax-coronal` | vue ; un contrôle peut exister dans plusieurs vues (boutons Axial / Sagittal / Coronal) ; sans `ax`, la figure est un graphique |

Chaque valeur ne contient que des lettres, chiffres et `_`… sauf le tiret de
la clé d'étape (`01a-cropanat`). Utiliser `qcview.make_qc_name()` évite de
construire ces noms à la main :

```python
from qcview import make_qc_name
name = make_qc_name("sub-CTS20", "ses-SPpre", img="EPI", step_key="02b-moco",
                    check="FDslice", run="run-01")
name.filename()          # sub-CTS20_ses-SPpre_run-01_img-EPI_step-02b-moco_QC-FDslice.png
name.filename(".html")   # … .html
name.frames_dirname()    # sub-CTS20_ses-SPpre_run-01_img-EPI_step-02b-moco_QC-FDslice_frames
name.path(qc_dir)        # <qc_dir>/sub-CTS20/<filename>
```

## 3. `qc_steps.json` : description des étapes

Écrit par le pipeline, dans le dossier QC. Il donne, pour chaque clé d'étape,
le libellé et la couleur affichés, et pour chaque contrôle un libellé et une
description (affichée sous la figure).

```json
{
  "steps": {
    "01a-deepseganat": {
      "label": "DeepSeg T2",
      "color": "#5b9bd5",
      "checks": {
        "deepseg": {
          "label": "Segmentation de la moelle",
          "description": "Segmentation sur le T2w plein champ. QC : la segmentation suit le cordon sur toute sa longueur."
        }
      }
    }
  }
}
```

- tout est **facultatif** : sans fichier, ou pour une étape ou un contrôle
  absent, la webapp affiche le nom brut (`01a-deepseganat`, `deepseg`) en gris ;
- `qcview.write_steps(qc_dir, {...})` écrit ou complète ce fichier : les
  étapes déjà présentes et non mentionnées sont conservées, si bien que
  chaque étape d'un pipeline peut y ajouter les siennes ;
- dans la description, les mots `QC :`, `Réf. :`, `Formule :`, `Zones :`,
  `Mode :`, `Attendu :` commencent une nouvelle ligne, mise en évidence.

## 4. `QC_status.csv` : suivi des revues

Écrit par qcview à chaque Pass / Fail ou modification de commentaire. Une
ligne par sujet, session et étape, avec le **dernier** statut :

```
sub,ses,step_key,status,comment,timestamp
sub-CTS20,ses-SPpre,01a-deepseganat,pass,segmentation correcte,2026-12-03T15:02:11
sub-CTS20,ses-SPpost,01a-deepseganat,fail,fuite dans le LCR en L1,2026-12-03T15:04:37
```

- la revue porte sur une **étape** (pas sur chaque figure) ;
- le fichier peut être placé ailleurs (`qcview serve --review-csv …`), par
  exemple pour que deux personnes revoient le même dossier sans se mélanger ;
- dans un rapport exporté (`qcview export`), les revues sont gardées par le
  navigateur et ne sont pas écrites dans ce fichier.
