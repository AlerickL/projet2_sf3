<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QSimulationView`

<img src="images/q_simulation_view.png" width="184" alt="QSimulationView">

La base abstraite d'une vue de simulation. Elle reçoit les instantanés du moteur, garde le dernier et demande son dessin. Elle mesure aussi chaque dessin, pour le panneau de commande. Une classe dérivée ne redéfinit qu'une méthode, `paintState`, qui dessine l'état avec un `QPainter` déjà ouvert. Elle reçoit l'état figé : la classe de données immuable que rend la méthode `frozenState()` de la simulation. L'image montre une vue dérivée qui dessine une horloge.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.simulab.widgets.q_simulation_view import QSimulationView` |
| Construction | `super().__init__(StateType, parent)`, dans le constructeur de la classe dérivée : le type de l'état, que la vue vérifie à chaque instantané. Une seule forme, car le type est obligatoire. |
| À redéfinir | `paintState(painter, state)`, la seule méthode abstraite ; `paintEvent` ne se redéfinit pas. |
| Instantanés | `showSnapshot(snapshot)`, le slot à relier à `QSimulationEngine.snapshotReady` ; `snapshot()` rend le dernier. Un instantané dont l'état n'est pas du type de la vue est ignoré. |
| Unités | `self._fitInView(painter, rect, margin=8.0)`, dans `paintState` : la boîte `rect` de la simulation, centrée dans le widget, sans distorsion, l'axe y vers le haut. Elle rend l'échelle, en pixels par unité. C'est une méthode protégée, écrite pour les classes dérivées. |
| Image | `renderImage(QSize(800, 600))` rend le dessin de `paintState` dans une image de cette taille, sans passer par l'écran : elle réussit aussi dans un onglet jamais visité, où `grab()` rendrait une image nulle. Sans taille, celle du widget. |
| Fond | Avant le premier instantané, seul le fond paraît. Une vue au fond uni règle le rôle `QPalette.ColorRole.Window` de sa palette et `setAutoFillBackground(True)`. |
| Signal | `framePainted(seconds)`, la durée du dessin, que le panneau compte après `setView(view)` |

```python
@dataclass(frozen=True)
class HandState:
    angle: float  # degrees, clockwise from noon

class QHandView(QSimulationView[HandState]):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(HandState, parent)

    @override
    def paintState(self, painter: QPainter, state: HandState) -> None:
        # A dial of radius 1 in a box of 2.5; y points down, as in Qt.
        self._fitInView(painter, QRectF(-1.25, -1.25, 2.5, 2.5), yUp=False)
        painter.rotate(state.angle)
        painter.drawLine(QLineF(0.0, 0.0, 0.0, -1.0))
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_simulation_view-dark.svg">
  <img src="uml/q_simulation_view-light.svg" alt="Diagramme UML de QSimulationView et de sa base QAbstractWidget">
</picture>

## Documentation détaillée

- [`QSimulationView`](../../../../docs/qsimulationview.html)
- [`QAbstractWidget`](../../../../docs/qabstractwidget.html)
