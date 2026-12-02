<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QSimulabWindow`

<img src="images/q_simulab_window.png" width="768" alt="QSimulabWindow avec les panneaux des balles et du trafic, le trafic en marche">

La fenêtre de Simulab, l'application à onglets du moteur de simulation. Chaque onglet est un panneau, dérivé de `QSimulationPanel`, écrit pour sa simulation. La fenêtre fournit ce qui est commun à tous : un seul panneau de commande, branché sur l'onglet courant, les menus, la barre d'état et les exportations. Elle ne connaît aucune simulation particulière. L'image montre les panneaux minimaux des exemples, les balles et le trafic ; le trafic tourne, vingt fois plus vite que le temps réel.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.simulab.widgets.q_simulab_window import QSimulabWindow` |
| Construction | `QSimulabWindow(parent)`, sans panneau. Tant qu'elle n'en a aucun, un texte d'accueil remplace les onglets et seules quelques commandes restent actives. |
| Panneaux | `addSimulationPanel(panel)`, un appel par panneau, au démarrage : un onglet de plus et son entrée dans *View › Simulation*, avec Ctrl+1 à Ctrl+9. Le premier devient le panneau courant. `panels()`, `currentPanel()`, `setCurrentPanel(panel)`. Le panneau quitté se met en pause. |
| Configuration | `restoreSettings()`, après les panneaux et avant `show()` : la taille de la fenêtre, la place et les réglages du contrôle, la simulation visible. Elle rend `False` au premier démarrage, où l'appelant choisit une taille. La fenêtre retient ensuite sa configuration à la fermeture (`saveSettings`). Sans cet appel, comme dans un test, elle ne touche pas aux réglages de l'utilisateur. |
| Contrôle | `controlPanel()`, le `QSimulationControlPanel` unique. `setControlPosition(Qt.Edge.RightEdge)` le place sur un bord de la page courante : une bande en bas, le défaut, ou en haut ; une colonne à gauche ou à droite. Le menu *View › Control panel* règle aussi ses zones et son détail. |
| Commandes | `action(QSimulabWindow.Command.Reset)` rend la `QAction` d'une commande des menus, avec son raccourci ; `Command` en nomme dix-neuf. `panelActions()`, `detailAction(...)`, `positionAction(...)` et `zoneStyleAction(...)` rendent les entrées de *View* ; `shortcutSections()`, les raccourcis par thème. |
| Exportations | Le panneau rend le contenu, la fenêtre écrit le fichier, sans jamais en écraser un. Les tables partent en CSV et les images en PNG, sans dialogue, dans `exportDirectory()`, par défaut `Simulab` dans le dossier Documents ; `setExportDirectory(dossier)` le change. L'expérience, les paramètres de la simulation et les options d'affichage du panneau, s'échange en JSON par un dialogue (*File › Export experiment…*, *Import experiment…*) : le fichier de `QSimulationPanel.exportExperiment`. |
| Valeurs par défaut | *Edit › Restore defaults* (`Command.RestoreDefaults`, Ctrl+Maj+D), comme l'entrée du même nom dans le menu du bouton Reset du contrôle : la configuration par défaut du moteur, les paramètres par défaut et les options d'affichage qu'avait le panneau à son ajout, puis l'état initial. Active à l'arrêt et en erreur, grisée en marche. |
| Barre d'état | Un message de `MessageTimeout` millisecondes annonce chaque action et chaque `parameterChanged` d'un panneau. La fin d'une simulation s'annonce « Simulation finished », jamais comme une suspension ; *Start* et *Step* restent grisés jusqu'à la réinitialisation. Une erreur s'y affiche en rouge. À droite, la charge du fil de l'interface pendant la marche, le temps simulé et le titre court du panneau courant. |
| Tests | Les dialogues passent par des méthodes protégées, `_chooseFileToOpen`, `_chooseFileToSave` et `_showModal`, qu'une classe dérivée redéfinit dans un test. |

```python
app = QApplication(sys.argv)
# Before the window: each widget reads its translated texts when it is built.
installTranslations(QLocale(QLocale.Language.French, QLocale.Country.Canada), app)
window = QSimulabWindow()
window.addSimulationPanel(QBouncingBallsPanel())
window.addSimulationPanel(QTrafficPanel())
if not window.restoreSettings():
    window.resize(1200, 800)
window.show()
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_simulab_window-dark.svg">
  <img src="uml/q_simulab_window-light.svg" alt="Diagramme UML de QSimulabWindow, de son énumération Command et des classes qu'elle possède">
</picture>

## Documentation détaillée

- [`QSimulabWindow`](../../../../docs/qsimulabwindow.html)
- [`QSimulationPanel`](../../../../docs/qsimulationpanel.html)
- [`QSimulationControlPanel`](../../../../docs/qsimulationcontrolpanel.html)
- [Le fichier de l'expérience](../../../../docs/simulab_experiment.html)
