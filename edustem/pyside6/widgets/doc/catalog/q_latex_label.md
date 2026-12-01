<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QLatexLabel`

<img src="images/q_latex_label.png" width="222" alt="QLatexLabel">

Une formule écrite en LaTeX, nette à toute taille, là où un `QLabel` n'affiche que du texte. MathJax la rend hors ligne, et elle s'exporte en SVG ou en MathML.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_latex_label import QLatexLabel` |
| Construction | `QLatexLabel(parent)` ou `QLatexLabel(latex, parent)`, comme `QLabel`. Par mot-clé seulement : `renderer`, `errorMode`. |
| Formule | `setLatex(str)`, un slot, `latex()`, `clear()`. La source s'écrit sans délimiteurs : `r"\frac{1}{2}"`. |
| Rendu | Asynchrone : la formule apparaît après un court délai. `renderState()` : `Empty`, `Pending`, `Ready` ou `Error`. Au plus un rendu par `updateInterval()`, 16 ms par défaut. |
| Présentation | `setDisplayMode(bool)` : hors texte par défaut, en ligne avec `False`. `setScaleMode(QLatexLabel.ScaleMode)` : `ShrinkToFit` par défaut, `Natural`, `Fit`. `setZoomFactor(float)`, `setForegroundColor(QColor)`. La taille suit la police du label. |
| Alignement | `setAlignment(Qt.AlignmentFlag)` : `AlignCenter` par défaut. `AlignBaseline` aligne la formule sur le texte d'un `QLabel` voisin. |
| Formule invalide | `setErrorMode(QLatexLabel.ErrorMode)` : `Message` par défaut, `Raw` (la source brute), `HideAndReport`, `Hide`. `errorString()` garde le message de MathJax. |
| Export | À l'état `Ready` : `saveSvg(path)`, `svgData()`, `copySvg()`, `mathML()`, `copyMathML()`, `copyLatex()`. Le menu contextuel offre les mêmes actions. |
| Signaux | `latexChanged(str)`, `renderStateChanged(RenderState)`, `renderStarted()`, `renderFinished()`, `renderFailed(str)`, `errorChanged(str)`, et un signal par réglage (`scaleModeChanged`…) |
| Moteur | `QMathJaxRenderer` : MathJax dans une page QtWebEngine invisible, sans réseau. Tous les labels partagent celui de `defaultLatexRenderer()`. Un autre moteur dérive de `QAbstractLatexRenderer` et se donne par `setRenderer`. |

```python
label = QLatexLabel(r"f(x) = \sin x")
label.renderFinished.connect(lambda: label.saveSvg("derivee.svg"))
label.setLatex(r"f'(x) = \cos x")
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_latex_label-dark.svg">
  <img src="uml/q_latex_label-light.svg" alt="Diagramme UML de QLatexLabel, de QAbstractLatexRenderer et de QMathJaxRenderer">
</picture>

## Documentation détaillée

- [`QLatexLabel`](../../../../docs/qlatexlabel.html)
- [`QMathJaxRenderer`](../../../../docs/qmathjaxrenderer.html)
- [`QAbstractLatexRenderer`](../../../../docs/qabstractlatexrenderer.html)
