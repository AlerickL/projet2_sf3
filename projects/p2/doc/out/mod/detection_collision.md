# Détection des collisions
Il y a deux types de collision possibles dans la simulation des volailles atrabilaires:
1. Les collisions *objet-sol*, où *objet* est soit une volaille ou un point du bâtiment.
2. Les collisions *oiseau-mur*, où *mur* désigne les liens entre les points du bâtiments.

## Collision objet-sol
Ce type de collision est le plus facile à détecter. Nous pouvons considérer l'objet comme un cercle et le sol comme une droite horizontale. Nous avons d'abord la hauteur $h_s$ du sol, puis la hauteur $h$ de l'objet.

$$h = y - r$$
où $r$ correspond au rayon de l'objet et $y$ correspond à la hauteur de son centre.

L'objet est en collision avec le sol si $h \leq h_s$.

$$p = h_s - h \quad et \quad \hat{n} = +\hat{j}$$

## Collision oiseau-mur
La collision entre un oiseau et un mur est simplement une collision entre un cercle et un segment de droite. Soient $C$, point au centre du cercle représentant l'oiseau, et $A$, $B$, points aux extrêmes du segment représentant le mur.

<div style="text-align:center">

<img src="../assets/CollisionCercleSegment.png" alt="isolated" width="300"/>

*Pour accéder à le graphique interactif: [GeoGebra - Collision Cercle-Segment](https://www.geogebra.org/calculator/uvfwxqxq)*
</div>

Pour trouver si le cercle est en intersection avec le segment, il faut d'abord trouver le point le plus proche au cercle sur le segment. Soient les vecteurs $\vec{AC}$ et $\vec{v} = \vec{AB}$, avec $\hat{v} = {\vec{v} \over ||\vec{v}||}$.

$$||\vec{u}|| = {\vec{AC} \cdot \hat{v}}$$

Puis, nous limitons la valeur de $||u||$ entre $[0,\ ||\vec{v}||]$ afin de s'assurer que le point le plus proche demeure dans le segment.

$$||\vec{u}|| = \begin{cases}
    0, &\quad\text{si $||\vec{u}|| < 0$} \\
    ||\vec{v}||, &\quad\text{si $||\vec{u}|| > ||\vec{v}||$} \\
    ||\vec{u}||, &\quad\text{sinon}
\end{cases}$$

$$\vec{u} = ||\vec{u}||\hat{v}$$

Ensuite, nous trouvons la distance entre le point le plus proche, qui est situé à $\vec{OA} + \vec{u}$, et le centre du cercle $C$. Nous pouvons utiliser $\vec{AC}$ et $\vec{u}$ pour le calculer plus facilement.

$$d = ||\vec{AC} - \vec{u}||$$

Maintenant, si $d < r$, avec $r$ comme le rayon du cercle, nous savons que le cercle est en intersection avec le segment.

$$p = r - d$$
et
$$\hat{n} = {\vec{AC} - \vec{u} \over d}$$