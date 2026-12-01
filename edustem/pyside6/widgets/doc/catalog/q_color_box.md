<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QColorBox`

<img src="images/q_color_box.png" width="50" alt="QColorBox">

Un petit bouton rempli d'une couleur, de la hauteur d'un `QLineEdit`, pour montrer une couleur dans un formulaire. Un clic ouvre le dialogue de couleur de Qt sur cette couleur. Le coin replié, en bas à droite, lance la pipette : elle prend une couleur n'importe où à l'écran.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_color_box import QColorBox` |
| Construction | `QColorBox(parent)` ou `QColorBox(initColor, useAlpha, parent)`, comme `QPushButton`. Sans couleur, le blanc opaque. Par mot-clé seulement : `eyedropperButton`. |
| Couleur | `setColor(QColor)`, un slot, `color()`. Les deux copient la couleur. Une couleur invalide est ignorée. Un dialogue annulé ne change rien. |
| Transparence | `setUseAlpha(bool)` : `True` par défaut. Faux, la couleur s'affiche opaque et le dialogue n'offre pas l'alpha ; la couleur stockée garde le sien. Une couleur transparente s'affiche sur un damier. |
| Pipette | `pickScreenColor()`, un slot, ou la touche I. Sa commande : `setEyedropperButton(QColorBox.EyedropperButton)` : `Corner` par défaut, `Section`, `Hidden`. La couleur prise garde l'alpha de la couleur courante. |
| Réglages de la pipette | `screenColorPicker()` rend la pipette du widget, pour en régler le zoom ou la zone moyennée. |
| Signaux | `colorChanged(QColor)`, que la couleur vienne du dialogue, de la pipette ou de `setColor` ; `useAlphaChanged(bool)`, `eyedropperButtonChanged(EyedropperButton)` |
| Classe utilitaire | [`QScreenColorPicker`](q_screen_color_picker.md) (`edustem.pyside6.widgets.q_screen_color_picker`) : la pipette, partagée avec `QColorEdit`. Elle s'utilise aussi seule. Le même module déclare l'énumération `EyedropperButton`. |

```python
box = QColorBox(QColor("#1e88e5"), useAlpha=False)
box.colorChanged.connect(self.setCurveColor)
box.screenColorPicker().setZoom(12)
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_color_box-dark.svg">
  <img src="uml/q_color_box-light.svg" alt="Diagramme UML de QColorBox, de QScreenColorPicker et de EyedropperButton">
</picture>

## Documentation détaillée

- [`QColorBox`](../../../../docs/qcolorbox.html)
- [`QScreenColorPicker`](../../../../docs/qscreencolorpicker.html)
- [`EyedropperButton`](../../../../docs/q_screen_color_picker.html#enum-eyedropperbutton)
