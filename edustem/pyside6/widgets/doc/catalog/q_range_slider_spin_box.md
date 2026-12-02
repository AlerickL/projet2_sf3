<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QRangeSliderSpinBox` et `QRealRangeSliderSpinBox`

<img src="images/q_range_slider_spin_box.png" width="384" alt="QRangeSliderSpinBox">

<img src="images/q_real_range_slider_spin_box.png" width="384" alt="QRealRangeSliderSpinBox">

Un curseur à deux poignées et une boîte à intervalle liés, toujours synchronisés, qui portent un seul intervalle, entier ou réel. L'utilisateur le choisit d'un geste ou le tape au clavier. Le programme ne voit qu'un widget, un intervalle et un signal.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_range_slider_spin_box import QRangeSliderSpinBox, QRealRangeSliderSpinBox` |
| Construction | `QRangeSliderSpinBox(parent)` ou `QRangeSliderSpinBox(orientation, parent)`, comme `QSlider`. Sans orientation, horizontal. La boîte est à droite du curseur, ou au-dessous à la verticale. |
| Limites | `setLimits(minimum, maximum)`, `limits()`. Par défaut, celles du curseur : `[0, 99]` en entiers, `[0.0, 1.0]` en réels. |
| Intervalle choisi | `setRange(lower, upper)`, un slot, qui trie ses arguments ; `range()`, `lowerValue()`, `upperValue()` |
| Tout l'intervalle | `length()`, `center()` ; `setLength`, `widenBy(pas)` ; `moveCenter`, `moveLowerValue`, `moveUpperValue`, `shiftBy(pas)`, à longueur constante |
| Règles | Celles de `QRangeSlider` : `setOverlapAllowed(bool)`, `setCollisionMode(QRangeSliderSpinBox.CollisionMode.Pushing)`. `setSingleStep(step)` vaut pour les deux widgets, `setPageStep(step)` pour le curseur seul. |
| Affichage | `setPrefix(str)`, `setSuffix(str)` pour la boîte ; `setTickPosition`, `setTickInterval` pour le curseur. `setTracking(False)` : l'intervalle ne change qu'au relâchement ou à la touche Entrée. |
| Réel seulement | `setDecimals(n)`, `2` par défaut, pour les deux widgets |
| Signaux | `rangeChanged(lower, upper)`, une seule fois par changement ; `lowerValueChanged`, `upperValueChanged`, `limitsChanged(minimum, maximum)`, `editingFinished()`. En réels : `decimalsChanged(int)`. |
| Composants | [`QRangeSlider`](q_range_slider.md) et [`QRangeSpinBox`](q_range_spin_box.md), ou leurs variantes réelles. Le widget ne les expose pas. Leur notation commune : `QIntervalFormat`. |

```python
box = QRealRangeSliderSpinBox()
box.setLimits(-10.0, 10.0)
box.setRange(-2.5, 3.75)
box.setSuffix(" m")
box.rangeChanged.connect(self.updateDomain)
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_range_slider_spin_box-dark.svg">
  <img src="uml/q_range_slider_spin_box-light.svg" alt="Diagramme UML de QRangeSliderSpinBox, de QRealRangeSliderSpinBox et de QAbstractRangeSliderSpinBox">
</picture>

## Documentation détaillée

Ces classes n'ont pas encore leur page sur le site. Leurs composants ont la leur :

- [`QRangeSlider`](../../../../docs/qrangeslider.html) et [`QRealRangeSlider`](../../../../docs/qrealrangeslider.html)
- [`QRangeSpinBox`](../../../../docs/qrangespinbox.html) et [`QRealRangeSpinBox`](../../../../docs/qrealrangespinbox.html)
- [`QIntervalFormat`](../../../../docs/qintervalformat.html)
