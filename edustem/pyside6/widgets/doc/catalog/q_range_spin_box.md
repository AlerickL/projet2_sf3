<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QRangeSpinBox` et `QRealRangeSpinBox`

<img src="images/q_range_spin_box.png" width="141" alt="QRangeSpinBox">

<img src="images/q_real_range_spin_box.png" width="156" alt="QRealRangeSpinBox">

Une boîte numérique qui saisit un intervalle `[a, b]`, entier ou réel, dans un seul champ de la hauteur d'un `QDoubleSpinBox`. Chaque borne s'édite comme la valeur d'un `QSpinBox`. Une ligne fine au bas du champ situe l'intervalle dans les limites.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_range_spin_box import QRangeSpinBox, QRealRangeSpinBox` |
| Construction | `QRangeSpinBox(parent)`, comme `QSpinBox` |
| Limites | `setLimits(minimum, maximum)`, `limits()`. Par défaut, celles de `QSpinBox`, `[0, 99]`, et de `QDoubleSpinBox`, `[0.0, 99.99]`. |
| Intervalle choisi | `setRange(lower, upper)`, un slot, qui trie ses arguments ; `range()`, `lowerValue()`, `upperValue()`. Il couvre d'abord toutes les limites. |
| Tout l'intervalle | `length()`, `center()` ; `setLength`, `widenBy(pas)` ; `moveCenter`, `moveLowerValue`, `moveUpperValue`, `shiftBy(pas)`, à longueur constante. Les règles sont celles de `QRangeSlider`. |
| Rencontre des bornes | `setOverlapAllowed(bool)`, `setCollisionMode(QRangeSpinBox.CollisionMode.Pushing)` : le type et les règles de `QRangeSlider`. |
| Champ | `setPrefix(str)`, `setSuffix(str)`, qui encadrent tout l'intervalle. Les nombres suivent la langue du widget : `[-2,50; 3,75]` en français. |
| Saisie | Deux sections, une par borne (`currentSection()`). Taper sur tout le texte sélectionné ouvre la saisie libre, qui lit aussi `-2.5 .. 3.75` ou `0.625 ± 3.125`. `setFreeEntryEnabled(False)` la coupe. |
| Clavier | Les gestes de `QSpinBox`. Maj et une flèche élargit ou resserre. Tout le texte sélectionné, les flèches déplacent tout l'intervalle. |
| Réel seulement | `setDecimals(n)`, `2` par défaut, comme `QDoubleSpinBox` |
| Signaux | `rangeChanged(lower, upper)`, une seule fois par changement ; `lowerValueChanged`, `upperValueChanged`, `limitsChanged(minimum, maximum)`, `textChanged(str)`. En réels : `decimalsChanged(int)`. |
| Classe utilitaire | `QIntervalFormat` (`edustem.pyside6.core.q_interval_format`) : les délimiteurs et le séparateur, partagés avec les curseurs à intervalle. Le séparateur suit la langue par défaut. La classe s'utilise aussi seule : `toString(...)`, `freeParts(texte, langue)`. |

```python
bounds = QRealRangeSpinBox()
bounds.setLimits(-5.0, 5.0)
bounds.setRange(-2.0, 3.0)
bounds.rangeChanged.connect(self.updateIntegral)
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_range_spin_box-dark.svg">
  <img src="uml/q_range_spin_box-light.svg" alt="Diagramme UML de QRangeSpinBox, de QRealRangeSpinBox, de QAbstractRangeSpinBox et de QIntervalFormat">
</picture>

## Documentation détaillée

- [`QRangeSpinBox`](../../../../docs/qrangespinbox.html)
- [`QRealRangeSpinBox`](../../../../docs/qrealrangespinbox.html)
- [`QAbstractRangeSpinBox`](../../../../docs/qabstractrangespinbox.html)
- [`QIntervalFormat`](../../../../docs/qintervalformat.html)
