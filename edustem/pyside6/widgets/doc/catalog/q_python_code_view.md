<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

[Catalogue des widgets](README.md)

# `QPythonCodeView`

<img src="images/q_python_code_view.png" width="544" alt="QPythonCodeView">

Du code Python en lecture seule, coloré et numéroté, là où un `QPlainTextEdit` n'affiche que du texte brut. La vue convient aux extraits courts, montrés à côté de ce qu'ils produisent.

## Éléments importants

| Élément | Détail |
| :--- | :--- |
| Importation | `from edustem.pyside6.widgets.q_python_code_view import QPythonCodeView` |
| Construction | `QPythonCodeView(parent)`. Par mot-clé seulement : `showLineNumbers=False` retire les numéros de ligne, pour de bon. |
| Texte | `setPlainText(str)`, `toPlainText()`, hérités de `QPlainTextEdit` |
| Lecture seule | Le code se sélectionne et se copie, sans se modifier. `setReadOnly(False)` le rend modifiable ; la coloration suit la saisie. |
| Apparence | Thème sombre fixe, qui ne suit pas la palette. Police Consolas en 10 points. Les lignes ne sont jamais coupées : une longue ligne fait défiler la vue. |
| Classe utilitaire | `QPythonSyntaxHighlighter(document)` : la coloration de la vue. Elle colore aussi le document d'un autre widget de texte : `QPythonSyntaxHighlighter(editor.document())`. |

```python
view = QPythonCodeView()
view.setPlainText("print('Bonjour')")
```

## Interface publique

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="uml/q_python_code_view-dark.svg">
  <img src="uml/q_python_code_view-light.svg" alt="Diagramme UML de QPythonCodeView et de QPythonSyntaxHighlighter">
</picture>

## Documentation détaillée

- [`QPythonCodeView`](../../../../docs/qpythoncodeview.html)
- [`QPythonSyntaxHighlighter`](../../../../docs/qpythonsyntaxhighlighter.html)
