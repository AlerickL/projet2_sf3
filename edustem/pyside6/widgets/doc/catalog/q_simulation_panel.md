<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QSimulationPanel`

<img src="images/q_simulation_panel.png" width="664" alt="QBouncingBallsPanel, un panneau dérivé de QSimulationPanel, sous l'en-tête de Simulab">

La base abstraite d'un panneau de Simulab, une simulation par onglet. Elle crée le moteur de la simulation et le garde. Elle n'ajoute aucun widget : le panneau dérivé dispose son interface comme il le veut. Elle déclare ce que la fenêtre attend de lui : ses titres, sa vue, ses réglages et ses exportations. Elle fournit le fichier de l'expérience, les paramètres et les options d'affichage. Une classe abstraite ne se montre pas : l'image montre un panneau dérivé, celui des balles, sous l'en-tête que Simulab ajoute au-dessus de chaque panneau.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.simulab.widgets.q_simulation_panel import QSimulationPanel` <br> `from edustem.pyside6.simulab.widgets.panel_check import checkPanel` <br> `from edustem.pyside6.simulab.widgets.panel_tool_tip import panelToolTip` |
| Construction | `super().__init__(MySimulation(MyParameters(...)), parent)`, dans le constructeur du panneau dérivé : la base confie la simulation à un moteur neuf, arrêté, à la configuration que propose la simulation (`Simulation.engineConfig`). Le panneau n'en garde aucune référence et ne règle pas le moteur. Une seule forme, car la simulation est obligatoire. |
| Abstraites | `shortTitle`, `longTitle`, `summary`, `description`, `view`, `updateSettings`, et les exportations `exportStateTable`, `exportPlotTables`, `exportImages`. Toutes se redéfinissent, avec `@override`, sinon Python refuse d'instancier le panneau. Un service que le panneau n'offre pas rend `None`, sauf les quatre textes. |
| Redéfinissables | `icon()`, aucune icône par défaut ; `exportedFilePrefix()`, par défaut `shortTitle` en minuscules, sans accents ; `showParameters(parameters)`, qui montre les paramètres dans les widgets ; `exportView()` et `importView(values)`, pour un panneau qui a des options d'affichage. |
| Fournies | `engine()`, le seul chemin vers la simulation ; `checkSimulation()`, qui vérifie une copie de la simulation de départ ; `shutdown()`, que la fenêtre appelle à sa fermeture ; `exportParameters()` et `importParameters(values)`, les paramètres en dictionnaire ; `exportExperiment()` et `importExperiment(document)`, le fichier de l'expérience. Déclarées `@final` : on les appelle, sans les redéfinir. |
| Paramètres | Un réglage appelle `self.engine().changeParameters(champ=valeur)`, puis émet `parameterChanged`. Le moteur réinitialise lui-même si le champ porte la métadonnée `reset`. La base relie `QSimulationEngine.parametersChanged` à `showParameters`, qui montre les paramètres, signaux des widgets bloqués ; le panneau l'appelle aussi en dernière ligne de son constructeur. |
| Fichier de l'expérience | JSON : `format`, `version` (`ExperimentFormat`, `ExperimentVersion`), `simulation`, puis `parameters` et `view`. La configuration du moteur n'y va pas. Le format complet, avec son schéma, est sur le site. |
| Démarrer et arrêter | `self.engine().start()`, `pause()` ou `reset()`, pour une action propre au panneau : un tir change le paramètre du lancement par `changeParameters`, réinitialise, puis appelle `start()`. Le contrôle, les menus et la barre d'état suivent d'eux-mêmes. Pour s'arrêter d'elle-même, la simulation rend `Simulation.finished` vraie : le moteur s'arrête au pas exact de la fin, et le panneau réagit à `simulationFinished` au lieu d'appeler `pause()`. Une action ponctuelle, qui ne définit pas l'expérience, passe par `modify`. |
| Réglages | `updateSettings(runState)` active ou grise les réglages : à l'arrêt, tous actifs ; en marche, ceux qui réinitialisent grisés ; en erreur, tous grisés. Une simulation finie est à l'arrêt. La base l'appelle à chaque changement d'état du moteur. |
| Infobulles | `panelToolTip(title, summary, widget, default=…)` écrit l'infobulle d'un réglage, d'une mesure ou d'un graphique, toujours de la même façon : le titre en gras, une phrase, les valeurs du widget, puis le détail. Le texte est riche et de largeur bornée : Qt ne coupe les lignes que d'une infobulle en texte riche. Pour une boîte numérique ou un curseur, l'aide lit les bornes, l'unité et le pas du widget lui-même : on l'appelle après `setRange` et `setSuffix`, et de nouveau quand la plage change. |
| Vérification | `checkPanel(panel, changes, viewChanges)`, dans les tests du panneau, l'exerce comme Simulab et rend la liste des règles enfreintes. *changes* et *viewChanges* sont aux clés du fichier. Elle refuse une infobulle en texte brut, et celle d'une boîte numérique ou d'un curseur qui ne dit pas ses bornes. |
| Signaux | `parameterChanged(label, value)`, obligatoire après chaque réglage ; `messageRequested(text)`, facultatif. La barre d'état de Simulab annonce les deux. |

```python
class QBouncingBallsPanel(QSimulationPanel[BouncingBalls]):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(BouncingBalls(BouncingBallsParameters(count=200)), parent)
        self.__view = QBouncingBallsView()
        self.__ballCountBox = QSpinBox()
        self.__ballCountBox.setRange(0, BouncingBallsParameters.MaxCount)
        self.__ballCountBox.setToolTip(panelToolTip(  # after setRange: the help reads the bounds
            "Ball count", "Number of balls in the box.", self.__ballCountBox, default=200))
        self.engine().snapshotReady.connect(self.__view.showSnapshot)
        self.__ballCountBox.valueChanged.connect(self.__applyBallCount)
        self.showParameters(self.engine().parameters())  # last

    @override
    @Slot(object)
    def showParameters(self, parameters: BouncingBallsParameters) -> None:
        with QSignalBlocker(self.__ballCountBox):  # a value shown does not go back to the engine
            self.__ballCountBox.setValue(parameters.count)

    @Slot(int)
    def __applyBallCount(self, count: int) -> None:
        self.engine().changeParameters(count=count)  # count is marked reset: the engine restarts
        self.parameterChanged.emit("Ball count", str(count))

# In the tests of the panel:
self.assertEqual(checkPanel(QBouncingBallsPanel(), changes={"count": 50}), [])
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_simulation_panel-dark.svg">
  <img src="uml/q_simulation_panel-light.svg" alt="Diagramme UML de QSimulationPanel, de sa base QAbstractWidget, de son moteur, de checkPanel et de panelToolTip">
</picture>

## Documentation détaillée

- [`QSimulationPanel`](../../../../docs/qsimulationpanel.html), avec `checkPanel` et `panelToolTip`
- [`QSimulationEngine`](../../../../docs/qsimulationengine.html)
- [Le fichier de l'expérience](../../../../docs/simulab_experiment.html), avec son schéma JSON
- [`QAbstractWidget`](../../../../docs/qabstractwidget.html)
