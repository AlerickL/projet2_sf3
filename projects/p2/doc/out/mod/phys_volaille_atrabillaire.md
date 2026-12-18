# Volaille Atrabilaire

Le projet porte sur la simulation d'oiseau projeté sur des structures. Nous cherchons à observer plusieurs choses. Premièrement, nous voulons voire la physique des projectiles lancé à partir d'un élastique. Secondement, nous nous intéressons à la physique des objets solides. Troisièmement, nous analysons la physique des collisions.

Plusieurs choses peuvent varier dans la simulation. Pour ce qui est des constantes dans le milieu de la simulation, il y a la constante gravitationnelle et la densité de l'air. Pour le vent, il y a sa norme et sa force. Pour l'oiseau, il y a son taux de graisse, son rayon et sa restitution. Il est à noter que le taux de graisse est en réalité la masse volumique. Le slingshot a pour sa part une constante de rappel, une distance à partir du centre et une hauteur. le bâtiment possède une constante de rappel, un amortissement, la masse des points qui le composent et un coefficient de restitution. Le sol possède une friction statistique et une friction cinétique. Le pas de temps peut également être changé.

## I. Le problème
### Système
Le système contient un slingshot, un oiseau et un bâtiment lui-même composé de masses ponctuels reliés par des ressorts.
### État
L'état est composé de la masse de l'oiseau, de la masse des points du bâtiment, de la vitesse de la volaille, de la vitesse de chaque masses ponctuels qui composent le bâtiment et des paramètres physiques de la simulation. Ces paramètres sont présenté dans le tableau suivant : 



|Notation | Sens | Unité SI |
| :--- | :--- | :--- |
| $$g$$ | La constante gravitationnelle, elle est dirigé vers le bas lorsqu'elle est positive | $$m/s^2$$
| $$t_{v}$$ | Le taux de graisse de la volaille. C'est en réalité sa masse volumique | $$kg / m^3$$|
| $$r_{v}$$ | Le rayon de la volaille | $$m$$|
| $$t_{v}$$ | Le taux de graisse de la volaille. C'est en réalité sa masse volumique | $$kg / m^3$$|
| $$e_{v}$$ | Le coefficient de restitution de la volaille | $$ aucune $$|
| $$k_{s}$$ | La constante de rappel du slingshot | $$N/m $$|
| $$d_{s}$$ | La distance entre le centre et le slingshot  | $$m $$|
| $$h_{s}$$ | La hauteur du slingshot | $$m $$|
| $$k_{b}$$ | La constante de rappel du bâtiment, c'est celle entre les points qui le compose | $$N/m $$|
| $$m_{b}$$ | La masse des points qui composent le bâtiment | $$kg$$|
| $$e_{b}$$ | Le coefficient de restitution du bâtiment | $$ aucune $$|
| $$\mu_{s}$$ | Le coefficient de friction statique du sol | $$ aucune $$|
| $$\mu_{c}$$ | Le coefficient de friction cinétique du sol | $$ aucune $$|


## II. Les hypothèses
Nous approximons le slingshot comme un ressort. Nous considérons que nous pouvons le faire, car un slingshot est élastique.à
Nous approximons le bâtiment comme un ensemble de masses ponctuelles connectées par des ressorts. De cette façon, l'objet peut subir des coups.

## III. Le modèle

### La loi de Hook

Nous utilisons la loi de Hook :
$$ - k\Delta{x} = F_{rappel} $$
Dans plusiques contextes.
Pour le bâtiment, nous utilisons : 
$$ - k_{b}\Delta{\vec{x}} = \vec{F}_{rappel}$$
Où la force est-celle entre deux masses ponctuelles. La variation de position est celle entre la longueur originelle et la nouvelle.
Pour la projection de l'oiseau par le slingshot, nous utilisons : 
$$ - k_{s}\Delta{\vec{x}} = \vec{F}_{rappel}$$
Où la force est-celle que fait subir le slinghot à l'oiseau. Elle ne s'applique qu'à l'oiseau. La variation de position est celle entre le haut du slingshot et l'oiseau

### La loi de gravitation universelle

Nous dérivons de la loi de gravitation universelle une formule pour appliquer la gravité dans la simulation
La loi est la suivante : 
$$ F_g = \frac{Gm_1m_2}{d} $$
Nous avons considéré seulement la force gravitationnelle que les objets de la simulation subissent de la planète. Nous avons réunit plusieurs termes ensemble pour obtenir une nouvelle formule :
$$ F_g = mg $$
Où g est la constante gravitationnelle mis par défaut à 9,8. Nous avons :
$$ g = \frac{Gm_2}{d} $$

Nous appliquons la formule pour les masses ponctuelles et la volaille. 
Pour le bâtiment, nous utilisons : 
$$ F_{g} = m_bg $$
Pour l'oiseau, nous utilisons :
$$ F_{g} = m_vg $$
Où la masse de la volaille est déterminé par la formule :
$$ m_v = V_vt_v $$
Où le volume de la volaille est déterminé par la formule :
$$ V_v = \frac{4\pi  r_v^3}{3} $$

### L'énergie total du système

L'énergie mécanique et potentiel de la volaille sont évalués. Nous partons de la formule : 
$$ K = \frac{1}{2}mv^2$$ ,  $$ U_g = mgh$$ et $$ E = K + U_g $$
Nous remplaçons les valeurs par les caractéristiques de la volaille. Nous obtenons :
$$ K_v = \frac{1}{2}m_vv_v^2$$ ,  $$ {U_g}_v = m_vgh_v$$ et $$ E_v = K_v + {U_g}_v $$


## IV. La résolution numérique

## V. Les paramètres et les grandeurs observées
Symbole| Unité| Valeur de référence| Domaine| Effet
| :--- | :--- | :--- | :--- | :--- |
| $$g$$ | $$m/s^2$$ | $$9.8$$ | -50 à 50 | modifie de sa grandeur l'accélération verticale  
| $$t_{v}$$ | $$kg / m^3$$| $$1$$ | 0.01 à 10 | Se multiplie au volume pour donner la masse de l'oiseau
| $$r_{v}$$ |  $$m$$| $$1 $$| 0.3 à 2 | Permet de calculer le volume de l'oiseau
| $$e_{v}$$ |  $$ aucune $$|$$ 0.5 $$| 0 à 1 | 
| $$k_{s}$$ |  $$N/m $$|$$10$$|0.01 à 200 | Ajoute de l'accélération à l'oiseau
| $$d_{s}$$  | $$m $$| $$5$$ | 1 à 15 | Modifie la trajectoire de l'oiseau dans le slingshot
| $$h_{s}$$ |$$m $$| $$3.5$$| 2 à 15 | Modifie la trajectoire de l'oiseau dans le slingshot
| $$k_{b}$$ |  $$N/m $$|$$ 200$$ | 0 à 500 | Modifie l'élasticité du bâtiment
| $$m_{b}$$ | $$kg$$| $$1 $$| 0.5 à 10 | Modifie la masse total du bâtiment
| $$e_{b}$$ |  $$ aucune $$| $$0.05$$ | 0 à 1 
| $$\mu_{s}$$ | $$ aucune $$| $$0.54$$ | 0 à 10 | 
| $$\mu_{c}$$  | $$ aucune $$| $$0.32$$ | 0 à 10
## VI. La vérification et la validation

## VII. Conclusion
