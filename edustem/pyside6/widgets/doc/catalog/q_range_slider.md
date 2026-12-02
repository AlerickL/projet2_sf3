<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QRangeSlider` et `QRealRangeSlider`

<img src="images/q_range_slider.png" width="384" alt="QRangeSlider">

<img src="images/q_real_range_slider.png" width="384" alt="QRealRangeSlider">

Un curseur à deux poignées qui choisit un intervalle, entier ou réel, à l'intérieur de limites. Il se dessine avec les mesures d'un `QSlider` du style courant. Les poignées ne se croisent jamais.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_range_slider import QRangeSlider, QRealRangeSlider` |
| Construction | `QRangeSlider(parent)` ou `QRangeSlider(orientation, parent)`, comme `QSlider`. Sans orientation, horizontal, alors que `QSlider` est vertical. |
| Limites | `setLimits(minimum, maximum)`, `limits()`. Par défaut, `[0, 99]` en entiers, `[0.0, 1.0]` en réels. Attention : le `setRange` de `QSlider` devient ici `setLimits`. |
| Intervalle choisi | `setRange(lower, upper)`, un slot, qui trie ses arguments ; `range()`, `lowerValue()`, `upperValue()`. Il couvre d'abord toutes les limites. |
| Tout l'intervalle | `length()`, `center()` ; `setLength`, `widenBy(pas)` ; `moveCenter`, `moveLowerValue`, `moveUpperValue`, `shiftBy(pas)`, à longueur constante |
| Rencontre des poignées | `setOverlapAllowed(bool)` : bornes égales permises par défaut. `setCollisionMode(QRangeSlider.CollisionMode.Pushing)` : une poignée pousse l'autre. `Blocking` par défaut. |
| Souris et clavier | Glisser le segment déplace tout l'intervalle. La touche Espace passe d'une poignée à l'autre, puis aux deux (`currentHandle()`). Maj et une flèche élargit ou resserre. |
| Apparence | `setTickPosition(QSlider.TickPosition)`, `setTickInterval(interval)`, `setInvertedAppearance(bool)`, `setInvertedControls(bool)`, `setTracking(bool)` |
| Réel seulement | `setDecimals(n)`, `2` par défaut : un pas vaut `0.01`. Toute valeur reçue est arrondie, comme dans un `QDoubleSpinBox`. |
| Signaux | `rangeChanged(lower, upper)`, une seule fois par changement ; `lowerValueChanged`, `upperValueChanged`, `limitsChanged(minimum, maximum)`, `sliderMoved(lower, upper)`, `sliderPressed(Handle)`, `sliderReleased(Handle)`. En réels : `decimalsChanged(int)`. |
| Classe utilitaire | [`QIntervalFormat`](q_range_spin_box.md) (`edustem.pyside6.core.q_interval_format`) : la notation de l'intervalle. `text()` écrit l'intervalle choisi, par exemple `[-2.50, 3.75]`. |

```python
bounds = QRealRangeSlider()
bounds.setLimits(-5.0, 5.0)
bounds.setRange(-2.0, 3.0)
bounds.rangeChanged.connect(self.updateIntegral)
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_range_slider-dark.svg">
  <img src="uml/q_range_slider-light.svg" alt="Diagramme UML de QRangeSlider, de QRealRangeSlider et de QAbstractRangeSlider">
</picture>

## Documentation détaillée

- [`QRangeSlider`](../../../../docs/qrangeslider.html)
- [`QRealRangeSlider`](../../../../docs/qrealrangeslider.html)
- [`QAbstractRangeSlider`](../../../../docs/qabstractrangeslider.html)
- [`QIntervalFormat`](../../../../docs/qintervalformat.html)
