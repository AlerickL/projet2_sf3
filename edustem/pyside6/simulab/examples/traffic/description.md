# Le trafic sur une route circulaire

Des voitures roulent sur un anneau, sans entrée ni sortie. Aucun obstacle,
aucun accident. Des bouchons apparaissent pourtant, puis se résorbent, puis
réapparaissent ailleurs.

## Le modèle

Le modèle est celui de Nagel et Schreckenberg (1992). La route est découpée
en cases de 7,5 m. Une case contient au plus une voiture. Le temps avance
par pas d'une seconde. À chaque pas, toutes les voitures appliquent les
mêmes règles, en même temps :

| Règle | Effet |
| :--- | :--- |
| 1. Accélérer | La vitesse augmente d'une case par pas, jusqu'à la vitesse maximale. |
| 2. Freiner | La vitesse ne dépasse pas le nombre de cases libres devant : aucune voiture ne touche celle qui la précède. |
| 3. Ralentir au hasard | Avec la probabilité de ralentir, une voiture qui roule perd une case par pas. |
| 4. Avancer | La voiture avance de sa vitesse, autour de l'anneau. |

La règle 3 fait naître les bouchons. Une voiture ralentit sans raison. Celle
qui la suit freine, puis la suivante, et le ralentissement se propage vers
l'arrière. Le hasard suit une graine fixe : après une réinitialisation, la
même suite de pas se rejoue.

## Un modèle discret

Tout est entier dans ce modèle. Une position est une case, une vitesse est
un nombre de cases par pas, et le temps est un nombre de pas. Une voiture
ne glisse pas d'une case à l'autre : à chaque pas, elle saute d'un coup de
toute sa vitesse. On n'attend donc pas des voitures un mouvement continu,
comme dans le monde réel. La règle 4 s'écrit :

> xᵢ(n + 1) = (xᵢ(n) + vᵢ(n + 1)) mod L

Ici, n est le numéro du pas, xᵢ la case de la voiture i, vᵢ sa vitesse en
cases par pas, et L = 400 le nombre de cases de l'anneau. Le pas de temps
Δt n'apparaît pas dans cette règle, ni dans les trois autres. Il sert
seulement à passer aux unités physiques :

> t = n Δt   et   vitesse (m/s) = vᵢ × 7,5 m / Δt

Changer Δt ne changerait donc aucune trajectoire. Seuls changeraient le
temps affiché et les vitesses en km/h. Un modèle continu, comme celui des
balles, calcule au contraire x(t + Δt) ≈ x(t) + v(t) Δt : Δt entre alors
dans le calcul et en fixe l'erreur.

La valeur de Δt n'est pas arbitraire pour autant. Le panneau de contrôle
l'affiche comme pas de temps : 1000 ms, soit 1 s, l'ordre du temps de
réaction d'un conducteur. Avec des cases de 7,5 m, une case par pas vaut
alors 27 km/h. Par la règle 2, chaque voiture a devant elle au moins la
distance qu'elle parcourt en un pas, soit en une seconde.

## La vue

À gauche, l'anneau. Chaque voiture est un disque, coloré selon sa vitesse,
du rouge (à l'arrêt) au vert (à la vitesse maximale).

À droite, le diagramme espace-temps des 300 derniers pas. Une colonne par
case, un rang par pas, le temps qui descend. Une voiture trace une ligne qui
descend vers la droite. Plus elle roule vite, plus la ligne penche. Un
bouchon est une bande rouge, où les lignes deviennent verticales. La bande
remonte vers la gauche avec le temps : les voitures sortent du bouchon par
l'avant, et d'autres y entrent par l'arrière.

## Les réglages

| Réglage | Intervalle | Au départ | Effet |
| :--- | :--- | :--- | :--- |
| Nombre de voitures | 0 à la longueur de l'anneau (400) | 80 | Relance la simulation : les voitures repartent arrêtées, régulièrement espacées. |
| Vitesse maximale | 1 à 9 cases par seconde | 5 (135 km/h) | S'applique au pas suivant, sans relance. |
| Probabilité de ralentir | 0 à 1 | 0,25 | S'applique au pas suivant, sans relance. |

Une case par seconde vaut 27 km/h. L'anneau compte 400 cases, soit 3 km.
La longueur de l'anneau et la graine du hasard n'ont pas de réglage : seul
un fichier d'expérience les change.

En marche, le nombre de voitures est grisé : le changer arrêterait la
simulation et la ramènerait à son état initial. Les deux autres réglages
restent actifs. Après une erreur, tous les réglages sont grisés jusqu'à la
réinitialisation.

## Les mesures

Le panneau affiche en continu le nombre de voitures, leur vitesse
moyenne en km/h et le nombre de voitures arrêtées.

## Quelques observations

- Avec une probabilité de ralentir nulle dès le départ, toutes les voitures
  gardent le même écart et la même vitesse : aucun bouchon ne naît.
- Avec peu de voitures, les bouchons restent rares et se dissolvent vite.
  Avec beaucoup de voitures, il y en a toujours au moins un sur l'anneau.

## Exportations

- **État** : une ligne par voiture, avec son rang (`car`), sa case
  (`position`), sa vitesse en cases par pas (`speed`) et le nombre de cases
  libres devant elle (`gap`).
- **Images** : la vue, sous le nom `view`.
- **Paramètres** : le fichier de l'expérience porte les cinq paramètres de
  la simulation, `count`, `roadLength`, `maxSpeed`, `slowdown` et `seed`.

## Origine

La simulation et la vue sont celles de l'exemple du trafic du moteur de
simulation d'edustem (`edustem.pyside6.simulab.examples.traffic`). Le
panneau les importe sans les copier.
