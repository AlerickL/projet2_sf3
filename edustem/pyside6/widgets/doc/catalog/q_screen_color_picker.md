<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QScreenColorPicker`

<img src="images/q_screen_color_picker.png" width="392" alt="QScreenColorPicker">

Une pipette, qui prend la couleur d'un pixel n'importe où à l'écran, sur tous les écrans. C'est celle de `QColorBox` et de `QColorEdit`, utilisable seule, par exemple derrière un bouton. Au lancement, l'écran se fige. Un réticule suit la souris, avec une loupe à côté, et un clic prend la couleur du pixel visé. Échap abandonne.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_screen_color_picker import QScreenColorPicker` |
| Construction | `QScreenColorPicker(parent)`. C'est un `QObject`, et non un widget : rien à placer dans un layout. |
| Prise | `start()`, un slot, rend la main aussitôt. Un clic gauche, Entrée ou `select()` retient la couleur ; Échap, un clic droit ou `cancel()` abandonne. Pendant la prise : `isActive()`, `currentColor()`. La couleur prise est toujours opaque. |
| Gestes | Les flèches déplacent le réticule d'un pixel, de dix avec Maj. La molette règle la loupe, les touches 1 à 9 la zone moyennée. Alt ne prend que la teinte, Ctrl que la luminosité (`QScreenColorPicker.PickMode`). Tab parcourt l'historique. Ctrl+C copie la couleur, `#RRGGBB`. |
| Loupe | `setZoom(int)` : 8 par défaut, de 2 à 24. `setLoupeSize(int)` règle son côté. |
| Zone moyennée | `setSampleSize(int)` : de 1 à 9, le pixel seul par défaut. Une taille impaire moyenne un carré, une taille paire un disque (`sampleShape()`). |
| Référence | `setReferenceColor(QColor)` : la couleur que la prise remplacerait. Le panneau la montre à côté de la couleur visée, avec leur contraste. `setPreviewWidget(QWidget)` ajoute un aperçu au panneau. |
| Historique | `history()`, `clearHistory()`, deux fonctions statiques : les huit dernières couleurs retenues, communes à toutes les pipettes. |
| Pilotage | `moveTo(QPoint)` place le réticule ; avec `select()`, un widget en tire le geste « appuyer, glisser, relâcher ». |
| Signaux | `colorSelected(QColor)`, `canceled()`, `activeChanged(bool)`, `currentColorChanged(QColor)` |
| Énumération | `EyedropperButton`, du même module : `Hidden`, `Corner`, `Section`. C'est la commande de la pipette dans [`QColorBox`](q_color_box.md) et [`QColorEdit`](q_color_edit.md). |

```python
picker = QScreenColorPicker(self)
picker.colorSelected.connect(self.setCurveColor)
button.clicked.connect(picker.start)
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_screen_color_picker-dark.svg">
  <img src="uml/q_screen_color_picker-light.svg" alt="Diagramme UML de QScreenColorPicker et de EyedropperButton">
</picture>

## Documentation détaillée

- [`QScreenColorPicker`](../../../../docs/qscreencolorpicker.html)
- [`EyedropperButton`](../../../../docs/q_screen_color_picker.html#enum-eyedropperbutton)
