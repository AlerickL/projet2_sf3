# Modèle du projet "Volaille atrabilaire"

## Concept de la simulation
La simulation du projet consiste d'un "*slingshot*" simplifié, un oiseau assez rond pour être simulé comme une balle et un bâtiment composé d'une structure de masses ponctuelles reliées par des "murs".

**Le but de la simulation sera de lancer des oiseaux avec un *slingshot* dans un bâtiment afin d'observer les déformations et bris structurels conséquents aux chocs.**

Les oiseaux lancés précédemment ne seront plus pris en compte après le lancer du prochain oiseau.

## Description générale des composantes de la simulation

### Oiseaux
Un oiseau dans la simulation seront considérés comme des *balles* (disques à densité constante) pour simplifier les calculs. Un oiseau a une position, vitesse, accélération, rayon et masse. Le rayon et la masse pourront être modifiés par l'utilisateur. Comme l'oiseau est un disque parfait, il n'aura pas d'orientation.

### Slingshot
Le "*slingshot*" est simplement un systême composé d'un point fixe (*base*) et d'un ressort auquel nous attachons le prochain oiseau. Le slingshot a les paramètres suivants:
- La constante de rappel $k$.
- La distance entre l'oiseau et la balle $\Delta s$. Ce paramètre agit comme un contrôle de la propulsion appliquée à l'oiseau.
- L'angle $\theta$ (*en degrés*) du *Sud* &rarr; *Ouest* de l'oiseau par rapport à la base.

Le slingshot relache l'oiseau lorsque l'oiseau atteint la position de la base, où le ressort ne peut plus appliquer une force. Alors, avant d'avoir atteint ce point, seule la force de rappel du ressort (*et peut être une force de friction*) est appliquée sur l'oiseau.

### Bâtiment
- Le bâtiment est un ensemble de masses ponctuelles qui sont reliées par des "murs" très minces. Ces murs sont des ressorts amortis avec une constante de rappel haute (*configurable*).
- Les "murs" auront des limites phyisiques (*configurables*) et pourront se briser / séparer si ces limites sont dépassées.
- Les bâtiments pourront rentrer en collision avec leurs propres murs.
- L'oiseau pourra entrer en collision avec les murs.
- Le bâtiment utilisé dans la simulation peut être choisi depuis une liste prédéfinie de constructions enregistrés dans des fichiers.

### Sol
Le sol dans la simulation sera une simple surface plane horizontale.
La simulation ne comporte pas de plafond ou de murs externes.

### Modificateurs
La simulation sans ce que nous désignons comme modificateurs, serait une simulation trop simple et peu modifiable. Or, nous proposons une solution en forme de modules individuels qui peuvent appliquer chacun un comportement un peu plus compliqué à celle-ci. Par exemple, nous pouvons définir un *modificateur* qui applique une friction de l'air à tous les objets simulés. Ces modifications seront basées sur un système modulaire et permissif en expansion. Finalement, les modificateurs auront des paramètres ajustables pour l'utilisateur, afin de les rendre plus *cool* encore.

Voici une liste de modificateurs proposés:
- Force gravitationelle
    - La constante d'accélération gravitationelle $g$ sera modifiable.

- Friction normale
    - C'est la friction appliquée par un mouvement tangeant à une surface sur laquelle l'oiseau subit une force normale.
    - La constante de friction statique $\mu_s$ et de friction cinétique $\mu_c$ seront modifiables.

- Friction de l'air
    - La densité et viscosité de l'air pourra être modifié pour ajuster son intensité.

- Vent
    - Applique simplement une force constante dans une direction proportionelle à la surface de l'oiseau. Comme l'oiseau est une balle, cette surface serait égale à la moitié de sa circonférence peut importe la direction, donc $\pi r$.
    - La direction et le module de la force (*en $N$*) seront des paramètres modifiables.

- Flottaison
    - Applique une force de flottaison sur l'oiseau selon son volume submergé. Ce volume sera calculable à l'aide d'intégrale définies.
    - Applique une force de flottaison aux masses ponctuelles du bâtiment afin
    - Le niveau vertical auquel la simulation sera submergé sera un paramètre modifiable.


