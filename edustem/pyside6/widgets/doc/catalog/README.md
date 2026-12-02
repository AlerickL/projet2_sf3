<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

# Catalogue des widgets fournis

Les widgets suivants sont offerts par la bibliothèque `edustem`. Chacun se trouve dans son propre fichier `q_*.py`, dans l'un de deux dossiers :

| Widgets | Dossier | Démonstrations |
| :--- | :--- | :--- |
| D'usage général | `edustem/pyside6/widgets/` | `edustem/pyside6/widgets/demo/` |
| Du moteur de simulation : `QSimulabWindow`, `QSimulationControlPanel`, `QSimulationPanel`, `QSimulationView` | `edustem/pyside6/simulab/widgets/` | `edustem/pyside6/simulab/widgets/demo/` |

Une démonstration porte le nom du module qu'elle montre, précédé de `demo_`. Tous les widgets en ont une, sauf `QPythonCodeView` et `QSimulationPanel`, une base abstraite, que montre la démonstration de Simulab. On la lance depuis le dossier `sf3` :

```
python -m edustem.pyside6.widgets.demo.demo_q_real_slider
python -m edustem.pyside6.simulab.widgets.demo.demo_q_simulation_control_panel
```

## Fiches

Une fiche par widget : une capture, une phrase sur son rôle, un tableau des éléments importants, et l'UML de son interface publique. Le détail de chaque classe reste sur le site de la documentation d'edustem (`edustem/docs`), où chaque fiche renvoie.

| Widget | Rôle |
| :--- | :--- |
| [`QColorBox`](q_color_box.md) | Un petit bouton qui montre une couleur : un clic ouvre le dialogue de couleur, son coin lance la pipette |
| [`QColorEdit`](q_color_edit.md) | Un éditeur de couleur sur une rangée : une bande par canal (RGB, HSV, HSL, CMYK), un plan à deux canaux, la saisie des valeurs |
| [`QDomainExplorerBox`](q_domain_explorer_box.md) | Un axe à repères encadré de boutons, qui parcourt le domaine d'un autre widget : repère, valeur par défaut, hasard, balayage |
| [`QImageLabel`](q_image_label.md) | Une image qui suit la taille de son rectangle sans se déformer, nette sur tout écran |
| [`QLatexLabel`](q_latex_label.md) | Une formule LaTeX rendue par MathJax, hors ligne, qui s'exporte en SVG ou en MathML |
| [`QMeasureLabel`](q_measure_label.md) | Une mesure qui change souvent, dans un label de taille fixe réglée par un gabarit : changer le texte ne relance pas la mise en page |
| [`QPythonCodeView`](q_python_code_view.md) | Du code Python en lecture seule, coloré et numéroté |
| [`QRangeSlider`, `QRealRangeSlider`](q_range_slider.md) | Un curseur à deux poignées qui choisit un intervalle, entier ou réel, à l'intérieur de limites |
| [`QRangeSliderSpinBox`, `QRealRangeSliderSpinBox`](q_range_slider_spin_box.md) | Un curseur à deux poignées et une boîte à intervalle liés, qui portent un seul intervalle |
| [`QRangeSpinBox`, `QRealRangeSpinBox`](q_range_spin_box.md) | Une boîte numérique qui saisit un intervalle `[a, b]`, entier ou réel, dans un seul champ |
| [`QRealSlider`, `QRealScrollBar`, `QRealDial`](q_real_slider.md) | Le curseur, la barre de défilement et le bouton rotatif de Qt à valeur réelle : décimales, échelle logarithmique |
| [`QScreenColorPicker`](q_screen_color_picker.md) | Une pipette qui prend la couleur d'un pixel n'importe où à l'écran, seule ou derrière un bouton |
| [`QSegmentedBar`](q_segmented_bar.md) | Un total décomposé en parts colorées, comparé à deux seuils qui donnent son niveau |
| [`QSimulabWindow`](q_simulab_window.md) | La fenêtre de Simulab, une simulation par onglet : un seul panneau de commande, branché sur l'onglet courant, les menus, la barre d'état et les exportations |
| [`QSimulationControlPanel`](q_simulation_control_panel.md) | Le panneau de commande d'un moteur de simulation : état de marche, commandes, temps simulé, vitesse, charge des fils |
| [`QSimulationPanel`](q_simulation_panel.md) | La base abstraite d'un panneau de Simulab : elle crée et garde le moteur, et déclare ce que la fenêtre attend d'un panneau |
| [`QSimulationView`](q_simulation_view.md) | La base abstraite d'une vue de simulation : elle garde le dernier instantané et mesure son dessin ; une classe dérivée fournit `paintState` |
| [`QSliderSpinBox`, `QRealSliderSpinBox`](q_slider_spin_box.md) | Un curseur et une boîte numérique liés, qui portent une seule valeur, entière ou réelle |
| [`QStateIndicatorBar`](q_state_indicator_bar.md) | Une rangée de voyants qui montrent chacun l'état d'une source par sa couleur |
| [`QTextLabel`](q_text_label.md) | Un texte ou un nombre qui tient toujours dans son rectangle : élision, retour à la ligne, police ajustée |

---

## Classes utilitaires

`QAbstractObject` et `QAbstractWidget` permettent de déclarer une classe abstraite qui hérite de `QObject` ou de `QWidget`. Une classe ne peut pas hériter à la fois de `ABC` et de `QObject`. Ces deux classes contournent cette limite. Pour une classe dérivée d'une autre classe de Qt, comme `QAbstractSpinBox`, on nomme soi-même leur métaclasse, `QABCMeta`.

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.core.q_abstract_object import QAbstractObject, QABCMeta` <br> `from edustem.pyside6.widgets.q_abstract_widget import QAbstractWidget` |
| Métaclasse | `class QRangeEdit(QAbstractSpinBox, metaclass=QABCMeta):` |

```python
class QAnalysisPanel(QAbstractWidget):
    @abstractmethod
    def reset(self) -> None: ...
```
