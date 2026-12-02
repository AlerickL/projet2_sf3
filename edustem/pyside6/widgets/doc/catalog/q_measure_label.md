<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QMeasureLabel`

<img src="images/q_measure_label.png" width="139" alt="QMeasureLabel">

Un `QLabel` de taille fixe pour une mesure qui change souvent. Sa taille vient d'un gabarit, le plus long texte attendu, et non de son texte : changer le texte ne relance pas la mise en page de la fenêtre, et un `QTabWidget` ne redessine plus tout l'onglet.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_measure_label import QMeasureLabel` |
| Construction | `QMeasureLabel(template, parent)` ou `QMeasureLabel(parent)`. Le gabarit compte un caractère par position du plus long texte attendu : `"-0000.000 s"`. |
| Taille | Fixe dans les deux sens : celle d'un `QLabel` qui afficherait le gabarit, marges comprises. Recalculée au changement de police, de style, de langue, de marges ou d'écran. `setTemplate(str)` la change. |
| Texte | `setText(str)`, `setNum(v)`, `clear()`, comme `QLabel`. Texte brut, aligné à droite. Un texte inchangé ne fait rien. |
| Élision | Un texte plus long que le gabarit est élidé à droite par « ... » ; `isElided()` le dit, l'infobulle montre le texte complet. `text()` rend le texte complet, `displayedText()` le texte affiché. |
| Rythme | La taille fixe règle le coût d'un changement, pas sa lisibilité : lire une mesure sur un minuteur de 4 à 10 Hz. |

```python
self.timeLabel = QMeasureLabel("-0000.000 s")
self.timeLabel.setText(f"{seconds:.3f} s")
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_measure_label-dark.svg">
  <img src="uml/q_measure_label-light.svg" alt="Diagramme UML de QMeasureLabel">
</picture>

## Documentation détaillée

- [`QMeasureLabel`](../../../../docs/qmeasurelabel.html)
