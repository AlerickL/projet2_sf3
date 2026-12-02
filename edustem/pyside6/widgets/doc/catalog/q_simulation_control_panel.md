<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QSimulationControlPanel`

<table>
<tr>
<td align="center" valign="top"><img src="images/q_simulation_control_panel_vertical_minimal.png" width="216" alt="QSimulationControlPanel en colonne, Detail.Minimal"><br><sub><code>Minimal</code></sub></td>
<td align="center" valign="top"><img src="images/q_simulation_control_panel_vertical_partial.png" width="216" alt="QSimulationControlPanel en colonne, Detail.Partial"><br><sub><code>Partial</code>, défaut</sub></td>
<td align="center" valign="top"><img src="images/q_simulation_control_panel_vertical_extended.png" width="222" alt="QSimulationControlPanel en colonne, Detail.Extended"><br><sub><code>Extended</code></sub></td>
</tr>
</table>

<table>
<tr><td align="center"><img src="images/q_simulation_control_panel_horizontal_minimal.png" width="681" alt="QSimulationControlPanel en bande, Detail.Minimal"><br><sub>Bande, <code>Minimal</code></sub></td></tr>
<tr><td align="center"><img src="images/q_simulation_control_panel_horizontal_partial.png" width="681" alt="QSimulationControlPanel en bande, Detail.Partial"><br><sub>Bande, <code>Partial</code>, défaut</sub></td></tr>
<tr><td align="center"><img src="images/q_simulation_control_panel_horizontal_extended.png" width="681" alt="QSimulationControlPanel en bande, Detail.Extended"><br><sub>Bande, <code>Extended</code></sub></td></tr>
</table>

Le panneau de commande d'un moteur de simulation, `QSimulationEngine`. Un bandeau donne l'état de marche du moteur, dans sa couleur. Les boutons démarrent, mettent en pause, avancent d'un pas ou d'un tic, ou réinitialisent. Une simulation arrivée à sa fin (`QSimulationEngine.isFinished`) affiche « Finished », en bleu comme « Stopped » : Start et Step restent grisés jusqu'à Reset. Dessous, le temps simulé, la vitesse et la charge des fils. Les captures montrent les trois niveaux de contenu (`setDetail`), en colonne puis en bande, branchés au même moteur en marche.

<table>
<tr>
<td align="center" valign="top"><img src="images/q_simulation_control_panel_step_menu.png" width="216" alt="QSimulationControlPanel à l'arrêt, le menu du bouton Step ouvert : Step et Tick"><br><sub>Menu de Step</sub></td>
<td align="center" valign="top"><img src="images/q_simulation_control_panel_reset_menu.png" width="248" alt="QSimulationControlPanel à l'arrêt, le menu du bouton Reset ouvert : Reset et Restore defaults"><br><sub>Menu de Reset</sub></td>
</tr>
</table>

Les boutons Step et Reset portent chacun un menu, que leur flèche ouvre ; un clic sur le bouton fait toujours sa première entrée. *Step* calcule un pas. *Tick* fait un tic, comme en marche, la période du tic tenant lieu de temps écoulé : la vitesse multipliée par cette période s'ajoute aux pas dus, les pas entiers sont calculés et le reste attend le tic suivant. En ralenti, un tic peut ne calculer aucun pas ; au tic le plus rapide et en flux synchrone, il en calcule un. Les deux entrées sont actives à l'arrêt seulement, et grisées à la fin d'une simulation.

Au menu de Reset, *Reset* ramène la simulation à son état initial, avec les réglages actuels. *Restore defaults* rétablit la configuration par défaut du moteur et les paramètres par défaut de la simulation, puis l'état initial ; il est actif à l'arrêt et en erreur, grisé en marche.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.simulab.widgets.q_simulation_control_panel import QSimulationControlPanel` <br> `from edustem.pyside6.simulab.core import QSimulationEngine` |
| Construction | `QSimulationControlPanel(parent)` ou `QSimulationControlPanel(engine, parent)`, comme `QLabel`. Sans moteur, ou avec `None`, le panneau est inactif et ses commandes sont grisées. |
| Moteur | `setEngine(engine)`, `engine()`. Le panneau se branche lui-même aux signaux du moteur : ses slots `apply…` et `show…` ne se branchent pas à la main. Il montre la configuration du moteur, `EngineConfig`, par `showConfig(config)`, relié à `QSimulationEngine.configChanged`. Pour régler le moteur par programmation, on appelle ses propres mutateurs, comme `QSimulationEngine.setConfig` ou `setTickPeriod`. |
| Commandes | `togglePause()`, `stepOnce()`, `tickOnce()` et `reset()` : les slots de Start (ou Pause), de *Step*, de *Tick* et de *Reset*, qui transmettent la commande au moteur (`QSimulationEngine.tickOnce` pour un tic). |
| Valeurs par défaut | `restoreDefaults()`, l'entrée *Restore defaults* du menu de Reset : `QSimulationEngine.restoreDefaults`, puis le signal `defaultsRestored`, auquel une application rétablit ce qui ne dépend pas du moteur, comme les options d'affichage. |
| Vue | `setView(view)` : le panneau compte les images dessinées par une `QSimulationView`. Une vue d'une autre nature relie elle-même son signal d'image dessinée au slot `countFrame(seconds)`. |
| Contenu | `setDetail(QSimulationControlPanel.Detail.Extended)` : `Minimal`, `Partial` (défaut), `Extended`, qui règlent les blocs et les réglages ; `setVisibleBlocks(blocs)`, un bloc à la fois. Sous la charge, les cadences et la configuration par pages de trois, des pastilles pour changer de page, ou en colonnes si la place le permet. |
| Réglages | `setVisibleSettings(réglages)` : des drapeaux `Setting`, `Speed` (défaut, avec `Minimal` et `Partial`), `TickPeriod`, `DeliveryPeriod` ; `Extended` les offre tous trois. |
| Vitesse | `setSpeedEditor(QSimulationControlPanel.SpeedEditor.Slider)` : `SpinBox` par défaut, `Slider`, à échelle logarithmique, ou `Presets`, une liste. Un clic sur le libellé « Speed » passe à l'éditeur suivant. |
| Disposition | `setOrientation(Qt.Orientation.Horizontal)` : une bande sous la vue plutôt qu'une colonne. `setZoneStyle(QSimulationControlPanel.ZoneStyle.Headings)` : des titres plutôt que des cadres, `GroupBoxes` par défaut. `setCompact(True)`, ou un groupe à la fois par `setCompactGroups`. |
| Couleurs | `setColor(QSimulationControlPanel.ColorRole.Running, couleur)`, à la manière de `QPalette` : un rôle par état du bandeau, par part de la charge et par niveau de charge. |
| Signaux | `speedEditorChanged(editor)`, `defaultsRestored()` |

```python
engine = QSimulationEngine(MySimulation(), window)
panel = QSimulationControlPanel(engine)
engine.snapshotReady.connect(view.showSnapshot)
panel.setView(view)
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_simulation_control_panel-dark.svg">
  <img src="uml/q_simulation_control_panel-light.svg" alt="Diagramme UML de QSimulationControlPanel et de ses énumérations">
</picture>

## Documentation détaillée

- [`QSimulationControlPanel`](../../../../docs/qsimulationcontrolpanel.html)
- [`QSimulationEngine`](../../../../docs/qsimulationengine.html)
- [`EngineConfig`](../../../../docs/engineconfig.html)
