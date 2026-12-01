<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QImageLabel`

<img src="images/q_image_label.png" width="204" alt="QImageLabel">

Une image qui suit la taille de son rectangle sans se déformer, nette sur tout écran. Contrairement à un `QLabel`, sa taille minimale reste petite : une grande image n'empêche plus la fenêtre de rétrécir.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_image_label import QImageLabel` |
| Construction | `QImageLabel(parent)` ou `QImageLabel(pixmap, parent)`, comme `QLabel` |
| Image | `setPixmap(QPixmap)`, un slot ; `pixmap()` rend l'image d'origine, jamais mise à l'échelle. `clear()`, `hasPixmap()`. |
| Échelle | `setScaleMode(QImageLabel.ScaleMode)` : `ShrinkToFit` par défaut, `Natural`, `Fit` (la hauteur suit la largeur dans un layout), `Fill` (rogne), `Stretch` (déforme, comme `setScaledContents`). |
| Placement | `setAlignment(Qt.AlignmentFlag)` : `AlignCenter` par défaut. Avec `Fill`, il choisit aussi la partie gardée. `imageRect()` donne le rectangle où l'image est peinte. |
| Lissage | `setTransformationMode(Qt.TransformationMode)` : `SmoothTransformation` par défaut. `FastTransformation` garde les pixels nets, pour une grille. |
| Haute densité | L'image est mise à l'échelle en pixels physiques. Une image de rapport 2 (`QPixmap.setDevicePixelRatio`) reste nette sur un écran Retina. |
| Signaux | `pixmapChanged()`, et un signal par réglage (`scaleModeChanged`…) |

```python
field = QImageLabel(QPixmap("field_map.png"))
field.setScaleMode(QImageLabel.ScaleMode.Fit)
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_image_label-dark.svg">
  <img src="uml/q_image_label-light.svg" alt="Diagramme UML de QImageLabel">
</picture>

## Documentation détaillée

- [`QImageLabel`](../../../../docs/qimagelabel.html)
