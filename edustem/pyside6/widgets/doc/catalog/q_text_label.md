<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QTextLabel`

<img src="images/q_text_label.png" width="384" alt="QTextLabel">

Un label qui garde son texte, ou son nombre, toujours dans son rectangle. Là où un `QLabel` coupe le texte net ou bloque la fenêtre, il élide, passe à la ligne ou réduit sa police. Texte brut seulement.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_text_label import QTextLabel` |
| Construction | `QTextLabel(parent)` ou `QTextLabel(text, parent)`, comme `QLabel` |
| Texte | `setText(str)`, `text()`, `clear()` ; `displayedText()` rend le texte tel qu'affiché, `isElided()` dit s'il est élidé |
| Nombre | `setNum(v)`, un slot. Le nombre s'écrit selon `setNumberFormat(QNumberFormat(...))`, dans la langue du widget. |
| Élision | `setElideMode(Qt.TextElideMode)` : `ElideRight` par défaut, par trois points « ... ». `setElideFunction(f)` pour une élision sur mesure, qui reprend celle du label par `QTextLabel.elided(...)`. Le texte complet s'affiche en infobulle. |
| Lignes | `setWrapMode(QTextOption.WrapMode)` : `NoWrap` par défaut. `setMaximumLineCount(n)` : la dernière ligne reçoit le reste, élidé. |
| Police | `setFontScaling(QTextLabel.FontScaling)` : `Natural` par défaut, `ShrinkToFit`, `Fit`. Bornes : `setMinimumFontPointSize(pt)`, `setMaximumFontPointSize(pt)`. |
| Signaux | `textChanged(str)`, `elisionChanged(bool)`, et un signal par réglage (`elideModeChanged`…) |
| Classe utilitaire | `QNumberFormat` (`edustem.pyside6.core.q_number_format`) : notation `Fixed`, `Scientific` ou `Auto`, précision, préfixe, suffixe, séparateur des milliers. Elle s'utilise aussi seule : `toString(value, locale)`. |

```python
speed = QTextLabel()
speed.setNumberFormat(QNumberFormat(QNumberFormat.Notation.Fixed, 2, suffix=" m/s"))
slider.valueChanged.connect(speed.setNum)
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_text_label-dark.svg">
  <img src="uml/q_text_label-light.svg" alt="Diagramme UML de QTextLabel et de QNumberFormat">
</picture>

## Documentation détaillée

- [`QTextLabel`](../../../../docs/qtextlabel.html)
- [`QNumberFormat`](../../../../docs/qnumberformat.html)
