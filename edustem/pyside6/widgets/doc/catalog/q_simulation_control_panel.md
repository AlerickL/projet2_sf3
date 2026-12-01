<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QSimulationControlPanel`

<table>
<tr>
<td align="center" valign="top"><img src="images/q_simulation_control_panel_vertical_minimal.png" width="232" alt="QSimulationControlPanel en colonne, Detail.Minimal"><br><sub><code>Minimal</code></sub></td>
<td align="center" valign="top"><img src="images/q_simulation_control_panel_vertical_partial.png" width="232" alt="QSimulationControlPanel en colonne, Detail.Partial"><br><sub><code>Partial</code>, défaut</sub></td>
<td align="center" valign="top"><img src="images/q_simulation_control_panel_vertical_extended.png" width="232" alt="QSimulationControlPanel en colonne, Detail.Extended"><br><sub><code>Extended</code></sub></td>
</tr>
</table>

<table>
<tr><td align="center"><img src="images/q_simulation_control_panel_horizontal_minimal.png" width="693" alt="QSimulationControlPanel en bande, Detail.Minimal"><br><sub>Bande, <code>Minimal</code></sub></td></tr>
<tr><td align="center"><img src="images/q_simulation_control_panel_horizontal_partial.png" width="693" alt="QSimulationControlPanel en bande, Detail.Partial"><br><sub>Bande, <code>Partial</code>, défaut</sub></td></tr>
<tr><td align="center"><img src="images/q_simulation_control_panel_horizontal_extended.png" width="693" alt="QSimulationControlPanel en bande, Detail.Extended"><br><sub>Bande, <code>Extended</code></sub></td></tr>
</table>

Le panneau de commande d'un moteur de simulation, `QSimulationEngine`. Un bandeau donne l'état de marche du moteur, dans sa couleur. Les boutons démarrent, mettent en pause, avancent d'un pas ou réinitialisent. Dessous, le temps simulé, la vitesse et la charge des fils. Les captures montrent les trois niveaux de contenu (`setDetail`), en colonne puis en bande, branchés au même moteur en marche.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.simulation.widgets.q_simulation_control_panel import QSimulationControlPanel` <br> `from edustem.pyside6.simulation.core import QSimulationEngine` |
| Construction | `QSimulationControlPanel(parent)` ou `QSimulationControlPanel(engine, parent)`, comme `QLabel`. Sans moteur, ou avec `None`, le panneau est inactif et ses commandes sont grisées. |
| Moteur | `setEngine(engine)`, `engine()`. Le panneau se branche lui-même aux signaux du moteur : ses slots `apply…` et `show…` ne se branchent pas à la main. Pour régler le moteur par programmation, on appelle ses propres mutateurs, comme `QSimulationEngine.setTickPeriod`. |
| Vue | `setView(view)` : le panneau compte les images dessinées par une `QSimulationView`. Une vue d'une autre nature relie elle-même son signal d'image dessinée au slot `countFrame(seconds)`. |
| Contenu | `setDetail(QSimulationControlPanel.Detail.Extended)` : `Minimal`, `Partial` (défaut), `Extended`, qui règlent les blocs et les réglages ; `setVisibleBlocks(blocs)`, un bloc à la fois. Sous la charge, les cadences et la configuration par pages de trois, des pastilles pour changer de page, ou en colonnes si la place le permet. |
| Réglages | `setVisibleSettings(réglages)` : des drapeaux `Setting`, `Speed` (défaut, avec `Minimal` et `Partial`), `TickPeriod`, `DeliveryPeriod` ; `Extended` les offre tous trois. |
| Vitesse | `setSpeedEditor(QSimulationControlPanel.SpeedEditor.Slider)` : `SpinBox` par défaut, `Slider`, à échelle logarithmique, ou `Presets`, une liste. Un clic sur le libellé « Speed » passe à l'éditeur suivant. |
| Disposition | `setOrientation(Qt.Orientation.Horizontal)` : une bande sous la vue plutôt qu'une colonne. `setZoneStyle(QSimulationControlPanel.ZoneStyle.Headings)` : des titres plutôt que des cadres, `GroupBoxes` par défaut. `setCompact(True)`, ou un groupe à la fois par `setCompactGroups`. |
| Couleurs | `setColor(QSimulationControlPanel.ColorRole.Running, couleur)`, à la manière de `QPalette` : un rôle par état du bandeau, par part de la charge et par niveau de charge. |
| Signal | `speedEditorChanged(editor)` |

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
