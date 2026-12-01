<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QStateIndicatorBar`

<img src="images/q_state_indicator_bar.png" width="336" alt="QStateIndicatorBar">

Une rangée de voyants, un par source : un appareil, une liaison, une mesure. Chaque voyant montre l'état de sa source par sa couleur, comme sur un tableau de bord. Le programme pousse chaque nouvel état ; le widget ne change jamais un état de lui-même.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_state_indicator_bar import QStateIndicatorBar, QStateSet` |
| Construction | `QStateIndicatorBar(parent)` ou `QStateIndicatorBar(orientation, parent)`, comme `QSlider`. Sans orientation, une rangée horizontale. |
| Voyants | `addIndicator(nom, QStateSet)`, `insertIndicator(index, …)`, `addIndicators(noms, QStateSet)` ; `removeIndicator(index)`, `clear()`, `count()`, `indexOf(nom)` |
| État | `setState(index, état)`, un slot ; `setStates(liste)`, `clearStates()`. L'état est le rang d'un état dans le jeu du voyant ; `NoState` (`-1`), le voyant vide, tant que la source n'a rien fourni. |
| Trois portées | Un réglage par voyant (`setIndicatorShape(index, forme)`), une liste (`setIndicatorShapes(formes)`) ou le même pour tous (`setAllIndicatorShapes(forme)`). Même plan pour les jeux d'états et l'activation. |
| Apparence | `Shape` par voyant, `Circular` par défaut ; `setBevel(QStateIndicatorBar.Bevel)`, `setFinish(QStateIndicatorBar.Finish)` pour tout le widget |
| Texte | `setTextMode(QStateIndicatorBar.TextMode)` : `Visible` par défaut, `Hidden`, ou `Collapsible`, qui masque les noms quand la place manque. `setMarkerPosition(...)` place le voyant par rapport à son nom. |
| Clignotement | Un état marqué clignotant clignote. `setBlinkPeriod(ms)`, `1000` par défaut, jamais sous `MinimumBlinkPeriod` (`334`) ; `setBlinkEnabled(False)` le coupe. L'application respecte elle-même le réglage « réduire les animations » du système. |
| Signaux | `stateChanged(index, état)`, pour chaque état qui change ; `statesChanged()`, une fois par appel ; `indicatorClicked(index)`. Le clic ne change aucun état. |
| Classe utilitaire | `QStateSet`, dans le même module : les états possibles d'un voyant, chacun un `QStateSet.State` (nom, couleur, clignotement, image). Jeux courants : `onOff()`, `connection()`, `trafficLight()`, `severity()`, `activity()`, `passFail()` ; jeux calculés : `fromColors`, `gradient`, `categorical`. C'est une classe valeur : le widget en garde une copie. |

```python
bar = QStateIndicatorBar()
bar.addIndicators(["Pump", "Fan"], QStateSet.activity())
bar.setState(0, 2)
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_state_indicator_bar-dark.svg">
  <img src="uml/q_state_indicator_bar-light.svg" alt="Diagramme UML de QStateIndicatorBar, de QStateSet et de QStateSet.State">
</picture>

## Documentation détaillée

- [`QStateIndicatorBar`](../../../../docs/qstateindicatorbar.html)
- [`QStateSet`](../../../../docs/qstateset.html)
- [`QStateSet.State`](../../../../docs/qstateset-state.html)
