<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QSegmentedBar`

<img src="images/q_segmented_bar.png" width="384" alt="QSegmentedBar">

Une barre qui montre un total décomposé en parts colorées : une charge, un budget, une énergie. Chaque part occupe un segment de la piste, et le texte à droite donne le total. Comparé à deux seuils, le total donne un niveau : normal, avertissement ou critique. Le programme pousse les valeurs, même plusieurs fois par seconde.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_segmented_bar import QSegmentedBar` |
| Construction | `QSegmentedBar(parent)` ou `QSegmentedBar(title, parent)`, comme `QGroupBox`. Sans titre, aucun titre affiché. |
| Segments | `addSegment(nom, couleur)`, `insertSegment(index, nom, couleur)`, `removeSegment(index)`, `clear()`. Un préfixe ou un suffixe propre à un segment : `setSegmentPrefix`, `setSegmentSuffix`. |
| Valeurs | `setValues(liste)`, une valeur par segment ; `setValue(index, valeur)`, `clearValues()`, `total()` |
| Échelle | `setMaximum(float)`, `1.0` par défaut ; le total peut le dépasser. |
| Texte | `setSuffix(str)`, `setPrefix(str)`, `setDecimals(n)`. `setTotalContent(QSegmentedBar.TextContent.Value)` : des drapeaux à combiner par `\|`, `PercentOfMaximum` par défaut. La légende a les siens : `setLegendContent(...)`. |
| Niveau | `level()`. Seuils en fractions du maximum : `setWarningThreshold(0.8)`, `setCriticalThreshold(1.0)`, les valeurs par défaut. Où il se voit : `setLevelIndication(QSegmentedBar.LevelIndication.Dot)`, `Hidden` par défaut. `setLevelOverride(niveau)` l'impose. |
| Disposition | `setDisplayMode(QSegmentedBar.DisplayMode.Compact)` : une seule rangée, le détail en infobulle. `setLegendOverflow(...)` : la légende trop longue se replie, passe à la ligne ou s'élide. `setTrackStyle(...)` : la piste d'une `QProgressBar` (`Native`, par défaut) ou un bloc. |
| Signal | `levelChanged(level)`, quand le niveau change |

```python
bar = QSegmentedBar("Power budget")
bar.setMaximum(3000.0)
bar.setSuffix(" W")
bar.setTotalContent(QSegmentedBar.TextContent.Value | QSegmentedBar.TextContent.Affixes)
bar.addSegment("Heater", "#c2185b")
bar.addSegment("Kettle", "#e65100")
bar.setValues([1500.0, 900.0])
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_segmented_bar-dark.svg">
  <img src="uml/q_segmented_bar-light.svg" alt="Diagramme UML de QSegmentedBar et de ses énumérations">
</picture>

## Documentation détaillée

- [`QSegmentedBar`](../../../../docs/qsegmentedbar.html)
