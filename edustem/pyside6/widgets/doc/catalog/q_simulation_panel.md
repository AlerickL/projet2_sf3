<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QSimulationPanel`

<img src="images/q_simulation_panel.png" width="664" alt="QBouncingBallsPanel, un panneau dérivé de QSimulationPanel, sous l'en-tête de Simulab">

La base abstraite d'un panneau de Simulab, une simulation par onglet. Elle crée le moteur de la simulation et le garde. Elle n'ajoute aucun widget : le panneau dérivé dispose son interface comme il le veut. Elle déclare ce que la fenêtre attend de lui : ses titres, sa vue, ses réglages et ses exportations. Une classe abstraite ne se montre pas : l'image montre un panneau dérivé, celui des balles, sous l'en-tête que Simulab ajoute au-dessus de chaque panneau.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.simulation.widgets.q_simulation_panel import QSimulationPanel` <br> `from edustem.pyside6.simulation.widgets.panel_check import check_panel` |
| Construction | `super().__init__(MySimulation(...), parent)`, dans le constructeur du panneau dérivé : la base confie la simulation à un moteur neuf, arrêté. Le panneau n'en garde aucune référence. Une seule forme, car la simulation est obligatoire. |
| Abstraites | `shortTitle`, `longTitle`, `summary`, `description`, `view`, `updateSettings`, et les exportations `exportStateTable`, `exportPlotTables`, `exportImages`, `exportParameters`, `importParameters`. Toutes se redéfinissent, avec `@override`, sinon Python refuse d'instancier le panneau. Un service que le panneau n'offre pas rend `None`, sauf les quatre textes. |
| Redéfinissables | `icon()`, aucune icône par défaut ; `exportedFilePrefix()`, par défaut `shortTitle` en minuscules, sans accents. |
| Fournies | `engine()`, le seul chemin vers la simulation ; `checkSimulation()`, qui vérifie une copie de la simulation de départ ; `shutdown()`, que la fenêtre appelle à sa fermeture. Déclarées `@final` : on les appelle, sans les redéfinir. |
| Modifier la simulation | `self.engine().modify(fonction, reset=True)`, puis `parameterChanged` aussitôt. La fonction s'exécute dans le fil du moteur : elle capture une valeur, jamais un widget. *reset* vrai pour un paramètre de l'état initial. |
| Réglages | `updateSettings(runState)` active ou grise les réglages : à l'arrêt, tous actifs ; en marche, ceux qui réinitialisent grisés ; en erreur, tous grisés. La base l'appelle à chaque changement d'état du moteur. |
| Vérification | `check_panel(panel, changes)`, dans les tests du panneau, l'exerce comme Simulab et rend la liste des règles enfreintes. |
| Signaux | `parameterChanged(label, value)`, obligatoire après chaque modification ; `messageRequested(text)`, facultatif. La barre d'état de Simulab annonce les deux. |

```python
class QBouncingBallsPanel(QSimulationPanel[BouncingBalls]):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(BouncingBalls(200), parent)
        self.__view = QBouncingBallsView()
        self.engine().snapshotReady.connect(self.__view.showSnapshot)

    @Slot(int)
    def __applyBallCount(self, count: int) -> None:
        self.engine().modify(lambda balls: balls.set_count(count), reset=True)
        self.parameterChanged.emit("Ball count", str(count))

# In the tests of the panel:
self.assertEqual(check_panel(QBouncingBallsPanel(), changes={"ballCount": 50}), [])
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_simulation_panel-dark.svg">
  <img src="uml/q_simulation_panel-light.svg" alt="Diagramme UML de QSimulationPanel, de sa base QAbstractWidget, de son moteur et de check_panel">
</picture>

## Documentation détaillée

- [`QSimulationPanel`](../../../../docs/qsimulationpanel.html), avec `check_panel`
- [`QSimulationEngine`](../../../../docs/qsimulationengine.html)
- [`QAbstractWidget`](../../../../docs/qabstractwidget.html)
