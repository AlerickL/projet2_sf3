# Pendule

Une ou deux masses ponctuelles, reliées par des tiges rigides sans masse de
2 m et accrochées à un pivot fixe. Le mouvement reste plan. Chaque masse ne
subit que deux sortes de forces : son poids et la force des tiges qui la
touchent. La deuxième loi de Newton fait bouger le pendule, à condition de
connaître la tension de chaque tige à chaque instant.

## Le modèle

| Symbole | Grandeur | Unité |
| :---: | :--- | :---: |
| N | nombre de masses, 1 ou 2 | — |
| ℓ | longueur de chaque tige, 2 m | m |
| mᵢ | masse du nœud i | kg |
| rᵢ, vᵢ | position et vitesse du nœud i, depuis le pivot | m, m/s |
| uᵢ | vecteur unitaire de la tige i, vers le nœud i | — |
| Tᵢ | tension de la tige i : positive quand elle tire | N |
| g | accélération de la pesanteur, vers le bas | m/s² |

Au départ, chaque tige est inclinée de son angle θᵢ, depuis la verticale
descendante, et le pendule est lâché au repos.

## Les forces

| Masse | Poids | Tige du dessus | Tige du dessous | Deuxième loi |
| :---: | :---: | :---: | :---: | :--- |
| m₁ | m₁ g | − T₁ u₁ | + T₂ u₂ | m₁ a₁ = m₁ g − T₁ u₁ + T₂ u₂ |
| m₂ | m₂ g | − T₂ u₂ | aucune | m₂ a₂ = m₂ g − T₂ u₂ |

Une tige tire ses deux bouts l'un vers l'autre, avec la même tension : c'est
la troisième loi. Une tige rigide n'a pas de loi de force. Sa tension est
celle qui garde sa longueur.

## Les tensions

Avec une masse, la longueur constante donne directement :

> T₁ = m₁ (g · u₁ + |v₁|² / ℓ)

Avec deux masses, chaque tension dépend de l'autre. On pose
c = u₁ · u₂, b₁ = g · u₁ + |v₁|² / ℓ et b₂ = |v₂ − v₁|² / ℓ. Le calcul part
du bout libre :

1. **Remontée.** La tige 2 donne T₂ en fonction de T₁ :
   T₂ = α T₁ + β, avec α = c m₂ / (m₁ + m₂) et β = m₁ m₂ b₂ / (m₁ + m₂).
2. **Au pivot.** Le pivot ne bouge pas : T₁ = (m₁ b₁ + c β) / (1 − c α).
3. **Descente.** T₂ = α T₁ + β.

Les deux tensions viennent du même état : elles appartiennent au même
instant. Les forces donnent ensuite les accélérations, aᵢ = ΣFᵢ / mᵢ.

## L'intégrateur

Runge-Kutta 4, au pas fixe de 2 ms. Chaque pas évalue quatre fois les
accélérations, et refait chaque fois la remontée et la descente. La tension
dépend des vitesses. Une méthode qui calcule la force avec une vitesse
d'un autre instant dérive.

| Deux masses de 1 kg lâchées à 120°, 9,81 m/s², sur 20 s, sans la correction des longueurs | Écart d'énergie | Écart de longueur des tiges |
| :--- | :---: | :---: |
| Runge-Kutta 4, pas de 2 ms | 0,00014 % | 3·10⁻⁶ m |
| Verlet-vitesse, vitesse prédite v + h·a, pas de 1 ms | 2,7 % | 8·10⁻² m |
| Verlet-vitesse, vitesse prédite v + h·a, pas de 2 ms | 8,5 % | 3·10⁻¹ m |

## La dérive des longueurs

Les tensions fixent la dérivée seconde de chaque longueur, pas la longueur
elle-même. Aucune force ne corrige l'erreur que l'intégrateur fait à chaque
pas : laissées à elles-mêmes, les tiges raccourcissent. Le plus souvent,
lentement. Mais une masse légère qui retient une masse lourde, sous une
forte gravité, fouette vite, et la dérive s'emballe. Une tige finit par
devenir presque nulle. Son vecteur unitaire et le terme |v|²/ℓ divisent
alors par presque zéro, les nombres débordent, et la simulation donne NaN.

Après chaque pas, la simulation remet donc chaque tige à ℓ, du pivot vers le
bout. Chaque masse est replacée sur la droite de sa tige, à ℓ de la masse du
dessus, déjà corrigée. La composante de sa vitesse relative le long de la
tige, ((vᵢ − vᵢ₋₁) · uᵢ) uᵢ, est retirée. Les forces du pas ne changent pas.
Deux masses lâchées au repos à 120° et 120°, pas de 2 ms :

| Masses et gravité | Temps simulé | Sans correction : écart de la tige 2 | Sans correction : écart d'énergie | Avec correction : écart d'énergie |
| :--- | :---: | :---: | :---: | :---: |
| 1 kg, 1 kg, 9,81 m/s², le départ | 20 s | 0,003 mm | 0,00014 % | 0,000001 % |
| 1 kg, 1 kg, 9,81 m/s² | 10 min | 7,4 mm | 0,27 % | 0,000017 % |
| 0,5 kg, 5 kg, 30 m/s², le pire cas des bornes des masses et de la gravité | 30 s | 80 cm | 51 % | 0,25 % |
| 0,5 kg, 5 kg, 30 m/s² | 1 min | NaN à 32 s | NaN à 32 s | 0,58 % |

Chaque écart est le plus grand depuis le départ. Juste avant le NaN, la
tige 2 ne mesure plus que 4 cm. Avec la correction, les longueurs restent
à ℓ aux arrondis près.

La correction a un coût. La vitesse retirée ne vient d'aucune force
calculée. Elle équivaut à une petite impulsion le long de la tige, sur la
seule masse du dessous, de l'ordre de l'erreur de l'intégrateur sur un pas.
Aucune flèche ne la montre. L'écart de longueur, nul par construction, ne
juge plus la simulation : l'énergie reste le seul contrôle.

## Les bornes des masses

Dans le panneau, chaque masse va de 0,5 à 5 kg : le rapport m₂/m₁ ne
dépasse pas 10. Au-delà, le pas de 2 ms ne suit plus. Une masse légère,
coincée entre le pivot et une masse lourde, subit d'énormes accélérations.
Quand les deux tiges s'alignent, c = 1, et le dénominateur 1 − c α des
tensions tombe à m₁ / (m₁ + m₂). La correction des longueurs retire alors
l'erreur sous forme d'énergie. Deux masses lâchées au repos à 120° et 120°,
pas de 2 ms, avec la correction :

| m₂/m₁ | Masses et gravité | Temps simulé | Écart d'énergie |
| :---: | :--- | :---: | :---: |
| 1 | 1 kg, 1 kg, 30 m/s² | 60 s | − 0,00003 % |
| 10 | 0,5 kg, 5 kg, 9,81 m/s² | 60 s | − 0,016 % |
| 10 | 0,5 kg, 5 kg, 30 m/s² | 60 s | − 0,58 % |
| 100 | 0,1 kg, 10 kg, 9,81 m/s² | 5 s | − 32 % |
| 100 | 0,1 kg, 10 kg, 9,81 m/s² | 60 s | − 80 % |

Le pire cas des bornes part presque debout : 0,5 kg et 5 kg sous 30 m/s²,
lâchées à 179° et 179°, perdent 1,1 % de leur énergie en 60 s. Le modèle
applique les mêmes bornes : `PendulumParameters` refuse toute autre masse.

## L'énergie

- Énergie cinétique : Ec = ½ Σ mᵢ |vᵢ|².
- Énergie potentielle : Ep = Σ mᵢ g hᵢ, où hᵢ est la hauteur du nœud i
  au-dessus de sa position au repos. Ep est nulle quand le pendule pend
  immobile.
- Énergie mécanique : E = Ec + Ep. Sans frottement, elle se conserve : une
  courbe E plate dit que le calcul est juste.

## Ce qu'on observe

- **Le repos.** Pendu immobile, la tige 1 porte les deux masses,
  T₁ = (m₁ + m₂) g, et la tige 2 une seule, T₂ = m₂ g. La somme des forces
  est nulle sur chaque masse.
- **Le pendule simple.** Lâchée au repos à 90°, une masse seule a une
  tension T = 3 m g cos θ : nulle aux deux extrémités, 3 m g au point bas.
- **La somme des forces.** Elle n'est pas dirigée vers le pivot. Sa part le
  long de la tige courbe la trajectoire, sa part perpendiculaire accélère la
  masse.
- **La compression.** Une tige peut pousser : sa tension devient négative.
  Seule une tige rigide le permet, jamais une corde.
- **Le chaos.** Avec deux masses, la trajectoire de la dernière ne se répète
  jamais.

## Les réglages

| Groupe | Réglage | Effet d'un changement |
| :--- | :--- | :--- |
| Pendule | N, θ₁, θ₂, m₁, m₂ | réinitialise la simulation ; θ₂ et m₂ sont grisés à une masse ; chaque masse va de 0,5 à 5 kg |
| Pendule | g | s'applique en direct |
| Affichage | trace | dessine le chemin de la dernière masse, sur 2 s |
| Affichage | forces | dessine, sur chaque masse, le poids, la force de chaque tige et leur somme ; les tiges s'affinent derrière les flèches, les masses s'estompent, sans changer de taille |

Un réglage qui réinitialise arrête la simulation et la ramène à son état
initial. En marche, ces réglages sont grisés.

Les flèches des forces partent de la masse sur laquelle la force s'exerce.
Elles sont proportionnelles aux forces : le poids de toutes les masses, sous
g = 9,81 m/s², mesure la moitié d'une tige. Cette échelle est fixe pour un
jeu de masses, quelle que soit la gravité choisie. La flèche ΣF est la vraie
somme des forces : les flèches d'une masse, mises bout à bout, mènent au
bout de ΣF. La portée du pendule tendu occupe un peu moins de la moitié du
plus petit côté de la vue. Le pendule garde sa taille, forces montrées ou
non. La vue ne réserve pas de marge
aux flèches : le poids de la dernière masse, au point bas, ou une très
grande tension peut sortir du cadre.

Avec les forces, la vue montre aussi trois blocs, un par coin.

| Place | Contenu |
| :--- | :--- |
| en haut à gauche | le tableau des forces : une ligne par masse, une case par force, P, T₁, T₂ et ΣF, avec sa norme et son orientation |
| en bas à gauche | la légende : une ligne par couleur |
| en bas à droite | l'échelle, un segment d'une force ronde, 1, 2 ou 5 × 10ᵏ N, avec sa valeur ; dessous, un petit système d'axes, x vers la droite et y vers le haut |

Le système d'axes donne la convention des angles. Au bout de chaque
demi-axe, son angle : 0° en bas, 90° à droite, 180° en haut, −90° à gauche.
Un quart de cercle fléché, de 0° vers 90°, montre le sens positif.

Dans le tableau, T₁ est la force de la tige du pivot, T₂ celle de la tige 2.
L'orientation se mesure depuis la verticale descendante, dans le sens
trigonométrique, comme les angles θ : le poids est à 0°. Chaque valeur
garde sa place d'une image à l'autre.

## Les graphiques

- Énergies Ec, Ep et E en fonction du temps.
- Tensions T₁ et T₂ en fonction du temps ; T₂ seulement à deux masses.
- La simulation garde ses 2 048 derniers pas dans un historique, que porte
  chaque instantané. Les graphiques et la trace y prennent chaque pas.
- Une courbe garde au plus 1 000 points. Dès le 500ᵉ échantillon, état
  initial compris, soit environ 1 s simulée, chaque paire de points couvre
  un bloc de pas : sa plus petite et sa plus grande valeur. Aucun pic ne se
  perd.
- Une réinitialisation vide les graphiques.
