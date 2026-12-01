"""Cadre UML : des diagrammes de classes décrits comme des données, dessinés en SVG et en PNG.

Un diagramme se décrit en Python : ses classes, en extrait, rangée par
rangée ; ses relations ; les cadres de ses paquets. Le cadre le met en
page, mesure son texte avec les polices du poste et le dessine en SVG,
dans une variante claire et une variante sombre, puis en tire des PNG.
Les diagrammes ne sont jamais réduits : tous leurs textes ont la même
taille à l'écran.

Le cadre ne connaît aucun sujet. La couleur d'une classe vient de son
thème, et l'appelant donne la palette de ses thèmes : sa couleur claire,
sa couleur sombre et son libellé dans la légende. Deux thèmes existent
toujours : un thème neutre, gris, et le thème des classes d'une autre
bibliothèque, en simple contour pointillé.

Deux couches, nommées comme les modules de Qt :

- ``gui`` : le modèle (``UmlClass``, ``UmlEdge``, ``UmlPackage``,
  ``UmlDiagram``, ``UmlTheme``) et le dessin en SVG (``draw_svg``). Elle
  importe ``QtGui`` pour mesurer le texte ;
- ``widgets`` : les fichiers d'un diagramme, SVG et PNG, dans un dossier
  donné (``write_diagram``). Le rendu des PNG passe par ``QtSvg``.

Le paquet ``uml`` lui-même ne réexporte rien : importer la couche ``gui``
ne charge pas ``QtSvg``. Deux lignes suffisent : ::

    from edustem.pyside6.uml.gui import UmlClass, UmlDiagram, UmlEdge, UmlPackage, UmlTheme
    from edustem.pyside6.uml.widgets import offscreen_application, write_diagram

La notation, le style et l'usage sont décrits dans le skill
``uml-diagrams`` du dépôt.
"""
