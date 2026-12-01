<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QColorEdit`

<img src="images/q_color_edit.png" width="384" alt="QColorEdit">

Un éditeur de couleur sur une rangée, de la hauteur d'un `QLineEdit`, qui règle la couleur sur place, canal par canal. Après la couleur, une bande par canal (RGB, HSV, HSL ou CMYK) : chaque bande montre les couleurs qu'on obtiendrait en y glissant la poignée. Au bout, un plan à deux canaux, qui s'ouvre en grand d'un clic. La poignée à points, à gauche des bandes, ouvre une zone où taper les valeurs.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_color_edit import QColorEdit` |
| Construction | `QColorEdit(parent)` ou `QColorEdit(color, orientation, parent)`, comme `QSlider`. Sans couleur, le noir opaque. Par mot-clé seulement : `eyedropperButton`. |
| Couleur | `setColor(QColor)`, un slot, `color()`. `setColor` ne change pas l'espace affiché. Un clic sur la pastille ouvre le dialogue de couleur de Qt. |
| Canaux | `channelValues()`, de 0 à 1 ; `setChannelValue(canal, valeur)`. `setTracking(False)` : la couleur ne change qu'au relâchement de la poignée. |
| Espace | `setColorSpace(QColorEdit.ColorSpace.Hsv)` : `Rgb` par défaut, `Hsv`, `Hsl`, `Cmyk`. Un clic sur l'étiquette passe au suivant parmi `setAvailableColorSpaces(...)`. |
| Notation | `setValueNotation(QColorEdit.ValueNotation.Real)` : `Integer` par défaut (0 à 255, la teinte de 0 à 359), `Real` (0 à 1), `Hexadecimal` |
| Alpha | `setAlphaVisible(True)` : une bande de plus. `setUseAlpha(False)` : la couleur s'affiche opaque, et ni le dialogue ni les bandes n'offrent l'alpha. |
| Plan | `setPlaneVisible(bool)`, `setPlane(premier, second)` parmi `planes()`. `showPlanePopup()`, ou la touche P, l'ouvre en grand. |
| Texte | `setTextVisible(True)`. La touche F2, ou `editAsText()`, y donne le focus. Ctrl+C et Ctrl+V copient et collent la couleur. |
| Pipette | `pickScreenColor()`, ou la touche I, comme `QColorBox`. Sa commande : `setEyedropperButton(QColorEdit.EyedropperButton)`. `screenColorPicker()` rend la pipette, pour la régler. |
| Présentation | `setOrientation(Qt.Orientation)`, `setInvertedAppearance(bool)`, `setTextDirection(QColorEdit.TextDirection)`, `setExpanded(bool)`, `setSwatchLength(int)`, `setFrame(bool)`. Chaque bascule, l'étiquette et les deux poignées se masquent (`setPlaneToggleVisible(False)`…). |
| Signaux | `colorChanged(QColor)`, `colorSpaceChanged(ColorSpace)`, `planeChanged(int, int)`, et un signal par réglage (`valueNotationChanged`…) |
| Classe utilitaire | [`QScreenColorPicker`](q_screen_color_picker.md) (`edustem.pyside6.widgets.q_screen_color_picker`) : la pipette, partagée avec `QColorBox`. Elle s'utilise aussi seule. Le même module déclare l'énumération `EyedropperButton`. |

```python
edit = QColorEdit(QColor("tomato"))
edit.setColorSpace(QColorEdit.ColorSpace.Hsv)
edit.colorChanged.connect(self.setCurveColor)
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_color_edit-dark.svg">
  <img src="uml/q_color_edit-light.svg" alt="Diagramme UML de QColorEdit, de QScreenColorPicker et de EyedropperButton">
</picture>

## Documentation détaillée

- [`QColorEdit`](../../../../docs/qcoloredit.html)
- [`QScreenColorPicker`](../../../../docs/qscreencolorpicker.html)
- [`EyedropperButton`](../../../../docs/q_screen_color_picker.html#enum-eyedropperbutton)
