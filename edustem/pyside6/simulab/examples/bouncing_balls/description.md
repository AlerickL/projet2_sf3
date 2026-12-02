# Balles qui rebondissent

Des balles tombent sous la pesanteur dans une boîte carrée de 5 m de côté.
Elles rebondissent sans perte sur les parois, mais ne se touchent pas entre
elles : chaque balle est indépendante des autres.

Ce panneau enveloppe l'exemple du moteur de simulation d'edustem
(`edustem.pyside6.simulab.examples.bouncing_balls`). La simulation et la
vue viennent de l'exemple, sans copie.

## La simulation

- Chaque balle a un rayon de 5 cm et une masse de 1 kg.
- La pesanteur vaut 9,81 m/s², vers le bas.
- Le pas de temps vaut 1 ms. Chaque pas applique la méthode d'Euler
  semi-implicite : la vitesse change d'abord, puis la position avance avec
  la nouvelle vitesse.
- Les positions et les vitesses initiales sont tirées au hasard, avec une
  graine fixe. Une réinitialisation refait donc toujours le même tirage.
- Le moteur tique à 125 Hz, le tic que propose la simulation : elle avance
  en temps réel.

## Le réglage

| Réglage | Valeurs | Effet | En marche |
| :--- | :--- | :--- | :--- |
| Nombre de balles | de 0 à 5000 | recrée l'état initial et remet l'horloge à zéro | grisé |

Une valeur tapée s'applique à la touche Entrée ou quand la boîte perd le
focus. Le pas de temps, la graine du tirage et le côté de la boîte n'ont pas
de réglage : seul un fichier d'expérience les change. La pesanteur est fixée
par la simulation.

## Les mesures

| Mesure | Source |
| :--- | :--- |
| Balles | le nombre de balles du dernier instantané |
| Énergie | l'énergie mécanique totale, cinétique et potentielle, en joules |
| Échelle | l'échelle du dessin, en pixels par mètre |

Sans frottement, l'énergie devrait rester constante. Elle varie pourtant un
peu : le calcul avance par pas finis, et cette variation mesure son erreur.

## Les exportations

- **État** : une ligne par balle, avec sa position `x`, `y` (m) et sa
  vitesse `vx`, `vy` (m/s).
- **Images** : la vue, sous le nom `view`.
- **Paramètres** : le fichier de l'expérience porte les quatre paramètres de
  la simulation, `count` (le nombre de balles), `dt` (le pas de temps, en s),
  `seed` (la graine) et `boxSize` (le côté de la boîte, en m).
