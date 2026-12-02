<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QSliderSpinBox` et `QRealSliderSpinBox`

<img src="images/q_slider_spin_box.png" width="384" alt="QSliderSpinBox">

<img src="images/q_real_slider_spin_box.png" width="384" alt="QRealSliderSpinBox">

Un curseur et une boîte numérique liés, toujours synchronisés, qui portent une seule valeur, entière ou réelle. L'utilisateur la règle d'un geste ou la tape au clavier. Le programme ne voit qu'un widget, une valeur et un signal.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_slider_spin_box import QSliderSpinBox, QRealSliderSpinBox` |
| Construction | `QSliderSpinBox(parent)` ou `QSliderSpinBox(orientation, parent)`, comme `QSlider`. Sans orientation, horizontal. Le curseur est à gauche, ou au-dessus à la verticale. |
| Valeur | `setValue(value)`, un slot, `value()`. Elle reste dans l'intervalle : `setRange(minimum, maximum)`, `setMinimum`, `setMaximum`. Par défaut, `[0, 99]` en entiers, `[0.0, 1.0]` en réels. |
| Pas et suivi | `setSingleStep(step)`, commun aux deux widgets ; `setPageStep(step)`, pour le curseur seul. `setTracking(False)` : la valeur ne change qu'au relâchement de la poignée ou à la touche Entrée. |
| Boîte numérique | `setPrefix(str)`, `setSuffix(str)`, `setSpecialValueText(str)` (un texte à la place du minimum), `setWrapping(bool)` |
| Curseur | `setOrientation(Qt.Orientation)`, `setTickPosition(QSlider.TickPosition)`, `setTickInterval(interval)` |
| Réel seulement | `setDecimals(n)`, `2` par défaut, et `resolution()`. `setScale(QRealSliderSpinBox.Scale.Logarithmic)` : l'échelle logarithmique de `QRealSlider`, pour le curseur. |
| Signaux | `valueChanged(value)`, une seule fois par changement ; `rangeChanged(minimum, maximum)` ; `editingFinished()`, à la fin d'une interaction. En réels : `decimalsChanged(int)`, `scaleChanged(Scale)`. |
| Autre combinaison | `QAbstractSliderSpinBox`, la base abstraite, reçoit un curseur et une boîte numérique. Ses protocoles `ValueSlider` et `ValueControl` les décrivent. |

```python
step = QRealSliderSpinBox()
step.setRange(0.01, 1.0)
step.setPrefix("h = ")
step.valueChanged.connect(self.updateDerivative)
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_slider_spin_box-dark.svg">
  <img src="uml/q_slider_spin_box-light.svg" alt="Diagramme UML de QSliderSpinBox, de QRealSliderSpinBox et de QAbstractSliderSpinBox">
</picture>

## Documentation détaillée

- [`QSliderSpinBox`](../../../../docs/qsliderspinbox.html)
- [`QRealSliderSpinBox`](../../../../docs/qrealsliderspinbox.html)
- [`QAbstractSliderSpinBox`](../../../../docs/qabstractsliderspinbox.html), avec ses protocoles [`ValueSlider`](../../../../docs/qabstractsliderspinbox-valueslider.html) et [`ValueControl`](../../../../docs/qabstractsliderspinbox-valuecontrol.html)
