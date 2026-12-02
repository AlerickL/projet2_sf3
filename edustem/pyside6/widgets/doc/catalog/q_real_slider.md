<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QRealSlider`, `QRealScrollBar` et `QRealDial`

<img src="images/q_real_slider.png" width="384" alt="QRealSlider">

<img src="images/q_real_scroll_bar.png" width="384" alt="QRealScrollBar">

<img src="images/q_real_dial.png" width="74" alt="QRealDial">

Le curseur, la barre de défilement et le bouton rotatif de Qt, dont la valeur est un nombre réel. Ils s'emploient comme `QSlider`, `QScrollBar` et `QDial`, sous les mêmes noms, mais la valeur, les bornes et les pas portent un `float`. La barre de défilement est montrée survolée : au repos, le style Windows 11 la réduit à un mince trait.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_real_slider import QRealSlider, QRealScrollBar, QRealDial` |
| Construction | Celle de Qt, transmise telle quelle : `QRealSlider(parent)` ou `QRealSlider(orientation, parent)`, de même pour `QRealScrollBar`, et `QRealDial(parent)`. Sans orientation, vertical, comme `QSlider`. |
| Valeur | `setValue(float)`, un slot, `value()`. Elle reste dans l'intervalle, de `0.0` à `1.0` par défaut : `setRange(minimum, maximum)`, `setMinimum`, `setMaximum`. |
| Décimales | `setDecimals(n)`, de 0 à 15, `2` par défaut : la résolution, `resolution()`, vaut alors `0.01`. Toute valeur reçue est arrondie aux décimales, comme dans un `QDoubleSpinBox`. |
| Pas | `setSingleStep(float)`, `setPageStep(float)` : une et dix fois la résolution par défaut. Dans `QRealScrollBar`, le pas de page fixe aussi la longueur de la poignée. |
| Échelle | `setScale(QRealSlider.Scale.Logarithmic)`, après un minimum strictement positif : chaque décade a la même longueur. `Linear` par défaut. |
| Propre à un widget | `QRealSlider.setTickInterval(float)`, l'écart des graduations ; `QRealDial.notchSize()`, l'écart des crans, en lecture seule. |
| Signaux | `valueChanged(float)`, `sliderMoved(float)`, `rangeChanged(float, float)`, `decimalsChanged(int)`, `scaleChanged(Scale)`. `sliderPressed` et `sliderReleased` restent ceux de Qt. |
| Base commune | `QRealSliderMixin` porte toute l'API réelle. Elle sert seulement à rendre réel un autre curseur de Qt. `QRealControl` annote une variable qui reçoit l'un des trois. |

```python
slider = QRealSlider(Qt.Orientation.Horizontal)
slider.setRange(-5.0, 5.0)
slider.valueChanged.connect(self.updatePlot)
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_real_slider-dark.svg">
  <img src="uml/q_real_slider-light.svg" alt="Diagramme UML de QRealSlider, de QRealScrollBar, de QRealDial et de QRealSliderMixin">
</picture>

## Documentation détaillée

- [`QRealSlider`](../../../../docs/qrealslider.html)
- [`QRealScrollBar`](../../../../docs/qrealscrollbar.html)
- [`QRealDial`](../../../../docs/qrealdial.html)
- [`QRealSliderMixin`](../../../../docs/qrealslidermixin.html)
- [Le module `q_real_slider`](../../../../docs/q_real_slider.html), avec `QRealControl`
