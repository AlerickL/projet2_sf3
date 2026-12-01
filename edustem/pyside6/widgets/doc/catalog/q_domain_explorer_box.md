<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QDomainExplorerBox`

<img src="images/q_domain_explorer_box.png" width="384" alt="QDomainExplorerBox">

Un axe à repères encadré de boutons, de la hauteur d'un bouton, pour parcourir le domaine d'un autre widget : aller à un repère, revenir à la valeur par défaut, tirer au hasard ou balayer le domaine pas à pas. Une liaison traduit chaque geste en un déplacement dans le widget lié.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_domain_explorer_box import QDomainExplorerBox` |
| Construction | `QDomainExplorerBox(parent)` |
| Repères | `setMarkerCount(n)`, `3` par défaut, au moins `2`. Seul le repère survolé ou qui a le focus montre son glyphe. `activateMarker(i)` agit comme un clic. |
| Actions | `ResetToDefault` et `Randomize` à gauche, instantanées ; `AnimWrap` et `AnimBounce` à droite, des animations. `setActionVisible(action, bool)`, `setActionEnabled(action, bool)`, `activateAction(action)`. |
| Animation | `startAnimation(QDomainExplorerBox.AnimationMode.Bounce)`, `stopAnimation()`. `setStepInterval(ms)`, `500` par défaut ; l'utilisateur règle `speedFactor` par les touches `+` et `-`. |
| Liaison | `setBinding(liaison)` relie l'axe à un autre widget ; l'explorateur devient son parent. Sans liaison, il suit une position à lui. |
| Pilote et suiveurs | `addFollower(autre)` : chaque geste sur ce pilote est rejoué chez le suiveur, avec sa propre liaison. |
| Repliement | Un bouton étroit replie la barre : `setCollapsed(bool)`, `setCollapsible(bool)`, `setCollapseButtonPosition(...)`. |
| Signaux | `markerActivated(index)`, puis `positionRequested(position)`, de `0.0` à `1.0` ; `triggered(Action)`, `animationStepped(AnimationMode)`, `animationStateChanged(AnimationState)`, `speedFactorChanged(float)`, `collapsedChanged(bool)` |

```python
explorer = QDomainExplorerBox()
explorer.setMarkerCount(5)
explorer.positionRequested.connect(self.moveTo)
```

### Les liaisons

Une liaison (*binding*) relie l'explorateur à un autre widget. L'axe parcourt alors les positions de ce widget, et les boutons agissent sur lui. `QDomainBinding` en est le contrat : une classe abstraite, générique en `T`, le type du widget lié, et `V`, le type d'une valeur. Une classe dérivée fournit `index()`, `setIndex(i)` et `size()`. La valeur par défaut, celle où ramène `ResetToDefault`, se donne par `setDefaultValue(v)` ou au constructeur.

```python
explorer.setBinding(QSpinBoxDomainBinding(spinBox, defaultValue=10))
```

| Liaison | Widgets liés |
| :--- | :--- |
| `QSliderDomainBinding` | `QSlider`, `QScrollBar`, `QDial` |
| `QSpinBoxDomainBinding` | `QSpinBox` |
| `QDoubleSpinBoxDomainBinding` | `QDoubleSpinBox`, découpé selon un pas : `singleStep()` par défaut, ou le paramètre `step` |
| `QComboBoxDomainBinding` | `QComboBox` |
| `QListViewDomainBinding` | `QListView`, `QListWidget` |
| `QCurrentIndexDomainBinding` | `QTabBar`, `QTabWidget`, `QToolBox` et tout élément doté de `currentIndex()`, `setCurrentIndex()` et `count()` |
| `QButtonDomainBinding` | `QCheckBox`, `QRadioButton`, ou un `QPushButton` cochable |
| `QButtonGroupDomainBinding` | `QButtonGroup` |
| `QRealSliderDomainBinding` | `QRealSlider`, `QRealScrollBar`, `QRealDial` |
| `QSliderSpinBoxDomainBinding` | `QSliderSpinBox`, `QRealSliderSpinBox` |
| `QRangeDomainBinding` | `QRangeSlider`, `QRealRangeSlider`, `QRangeSpinBox`, `QRealRangeSpinBox`, `QRangeSliderSpinBox`, `QRealRangeSliderSpinBox`. Sa cible, `QRangeDomainBinding.Target`, choisit la borne balayée : `Center` par défaut, `LowerValue` ou `UpperValue`. |
| `QCallbackDomainBinding` | Tout autre élément, par fonctions de rappel : `index`, `setIndex` et `size`, obligatoires |

Les liaisons des widgets Qt, et `QCallbackDomainBinding`, se trouvent dans `q_domain_explorer_box`. Celles des widgets `edustem` se trouvent dans le module `q_*_domain_binding` du widget lié, par exemple `q_real_slider_domain_binding`.

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_domain_explorer_box-dark.svg">
  <img src="uml/q_domain_explorer_box-light.svg" alt="Diagramme UML de QDomainExplorerBox, de QDomainBinding et de ses liaisons">
</picture>

## Documentation détaillée

- [`QDomainExplorerBox`](../../../../docs/qdomainexplorerbox.html)
- [`QDomainBinding`](../../../../docs/qdomainbinding.html)
- [`QCallbackDomainBinding`](../../../../docs/qcallbackdomainbinding.html)
- [`QSliderDomainBinding`](../../../../docs/qsliderdomainbinding.html)
- [`QSpinBoxDomainBinding`](../../../../docs/qspinboxdomainbinding.html)
- [`QDoubleSpinBoxDomainBinding`](../../../../docs/qdoublespinboxdomainbinding.html)
- [`QComboBoxDomainBinding`](../../../../docs/qcomboboxdomainbinding.html)
- [`QListViewDomainBinding`](../../../../docs/qlistviewdomainbinding.html)
- [`QCurrentIndexDomainBinding`](../../../../docs/qcurrentindexdomainbinding.html)
- [`QButtonDomainBinding`](../../../../docs/qbuttondomainbinding.html)
- [`QButtonGroupDomainBinding`](../../../../docs/qbuttongroupdomainbinding.html)
