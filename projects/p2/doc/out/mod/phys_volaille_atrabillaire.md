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
| $$e_{v}$$ | Le coefficient de restitution de la volaille | $$ aucune $$|
| $$k_{s}$$ | La constante de rappel du slingshot | $$N/m $$|
| $$d_{s}$$ | La distance entre le centre et le slingshot  | $$m $$|
| $$h_{s}$$ | La hauteur du slingshot | $$m $$|
| $$k_{b}$$ | La constante de rappel du bâtiment, c'est celle entre les points qui le compose | $$N/m $$|
| $$a_{b}$$ | La constante d'amortissement du bâtiment | $$ aucun $$ |
| $$m_{b}$$ | La masse des points qui composent le bâtiment | $$kg$$|
| $$e_{b}$$ | Le coefficient de restitution du bâtiment | $$ aucune $$|
| $$\mu_{s}$$ | Le coefficient de friction statique du sol | $$ aucune $$|
| $$\mu_{c}$$ | Le coefficient de friction cinétique du sol | $$ aucune $$|


## II. Les hypothèses
Nous approximons le slingshot comme un ressort. Nous considérons que nous pouvons le faire, car un slingshot est élastique.

Nous approximons le bâtiment comme un ensemble de masses ponctuelles connectées par des ressorts. De cette façon, l'objet peut subir des coups.

Nous approximons l'oiseau comme une boule avec une densité constante. Comme ça, les collisions sur le plan de la simulation, son volume et sa masse sont faciles à calculer.

Hypothèse| Justification| Ce qu'elle exclut| Domaine de validité
|:--- |:--- |:--- |:--- |
|le slingshot est un ressort|Les slingshots sont élastiques |||
|le bâtiment est un ensemble de masses ponctuelles connectées par des ressorts | L'approximation permet de faire subir au bâtiment des collisions | Nous ne pouvons pas appliquer la physique des objets solides||


## III. Le modèle

### La loi de Hooke

Nous utilisons la loi de Hooke :
$$ - k\Delta{x} = F_{rappel} $$
Dans plusiques contextes.
Pour le bâtiment, nous utilisons: 
$$ -k_{b}\Delta{\vec{x}} = \vec{F}_{rappel} $$
Où la force est-celle entre deux masses ponctuelles. La variation de position est celle entre la longueur originelle et la nouvelle.
Pour la projection de l'oiseau par le slingshot, nous utilisons : 
$$ - k_{s}\Delta{\vec{x}} = \vec{F}_{rappel}$$
Où la force est-celle que fait subir le slinghot à l'oiseau. La variation de position est celle entre le haut du slingshot et l'oiseau.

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

*D'ailleurs, le slingshot applique aussi une force opposée à $F_g$ lorsque l'oiseau est propulsé, afin d'assurer que la trajectoire de celui-ci est rectiligne.*

### Trainée et vent
La formule de la trainée (et du vent) est comme suit:
$$\vec{F}_x = {1\over2}\rho{SC_xV\vec{V}}$$
où
- $\rho$ est la densité de l'air (en $kg/m^3$)
- $\vec{V}$ est la vitesse relative au vent
- $S$ est la surface de référence, normale à la vitesse relative (en $m^2$)
- $C_x$ est le coefficient de trainée de l'objet (pas d'unité)

D'ailleurs
$$\vec{V} = \vec{v}_{vent} - \vec{v}_{objet}$$

On peut observer que la trainée est proportionelle à la vitesse relative au carré. Cela implique qu'un objet doublant sa vitesse relative, sera freiné quatre fois plus par l'air.

### Collision
Une collision implique deux objets qui sont superposés. Dans une simulation idéale, aucun objet devrait être superposé à un autre. Cependant, puisque nous travaillons avec un simulation à étapes discrètes, nous ne pouvons pas détecter les collisions exactement au moment où elles adviennent. Alors, nous devons compenser pour le fait que ces objets soient légèrement inter-imbriqués.

Voici les informations nécessaires pour résoudre une collision entre deux objets, en assumant qu'ils n'ont pas de rotation:
- Soit $\vec{n}$, la normale de la collision
- Soient $\vec{p}_a$ et $\vec{p}_b$, positions des 1 et 2
- Soient $\vec{v}_a$ et $\vec{v}_b$, vitesses des deux objets
- Soient $\vec{}$

### L'énergie totale du système

L'énergie cinétique et potentielle de la volaille sont évalués. Nous partons de la formule : 
$$ K = \frac{1}{2}mv^2$$, $$ U_g = mgh$$ et $$ E = K + U_g $$
Nous remplaçons les valeurs par les caractéristiques de la volaille. Nous obtenons :
$$ K_v = \frac{1}{2}m_vv_v^2$$ ,  $$ {U_g}_v = m_vgh_v$$ et $$ E_v = K_v + {U_g}_v $$

### Formule de l'évolution du temps continu

Nous utilisons la première loi de Newton :
$$ \sum{\vec{F}} = m\vec{a}$$
Nous faisons la somme de toutes les forces que nous avons calculés. Nous isolons l'accélération. Il reste à résoudre l'équation différentielle:
$$ \frac{d^2\vec{x}}{dt^2} = \vec{a} $$


## IV. La résolution numérique

Nous utilisons la méthode de résolution numérique de Euler-Cromer :
$$\vec{a} = {\sum\vec{F} \over m}$$
$$\vec{v}_{i+1} = \vec{v}_i + \vec{a} \Delta{t} \newline$$
$$\vec{x}_{i+1} = \vec{x}_i + \vec{v}_{i+1} \Delta{t}$$

Étape| Calcul | Action | Utilise
|:--- |:--- |:---|:---|
|1| $$ \sum{\vec{F}}= 0 $$ | Réinitialise la valeur de force pour pouvoir la recalculer | $\sum{\vec{F}}$, somme des forces
|2 | $$ \sum{\vec{F}} \mathrel{+}= -mg \vec{j} $$ | Applique la gravité | $\sum{\vec{F}}$, masse $m$ et gravité $g$
|3 | $$ \sum{\vec{F}} \mathrel{+}= -k\vec{x} $$| Applique le slingshot | $\sum{\vec{F}}$ et $k$, constante de rappel
|4 | $$\sum{\vec{F}} \mathrel{+}= {1\over2}\rho S C_x \vec{V}^2 $$ | Applique le vent et la trainée | $\sum{\vec{F}}$, densité de l'air $\rho$ et vitesse relative au vent $\vec{V}$<br>($S$ et $C_x$ sont constants)
|5 | $$ \frac{\sum{\vec{F}}}{m} = \vec{a}$$ | Trouve l'accélération | $\sum{\vec{F}}$, masse $m$ et accélération $\vec{a}$
|6 | $$ \vec{v} \mathrel{+}= \vec{a}\Delta{t} $$ | Trouve la vitesse à partir de l'accélération
|7 | $$ \vec{x} \mathrel{+}= \vec{v}\Delta{t} $$ | Trouve la position à partir de la vitesse

Nous avons choisis comme pas de temps par défaut 0.01 $s$

Notez que ces étapes de résolution numérique s'appliquent à tous les objets simulés, donc la volaille et les points qui composent bâtiment.

## V. Les paramètres et les grandeurs observées
### Les paramètres
Symbole | Nom | Unité| Valeur de référence| Domaine | Effet
| :--- | :--- | :--- | :--- | :--- | :--- |
| $$\Delta t$$ | Pas de temps | $$s$$ | $$0.01$$ | 0.001 à 0.1 | Augmente / diminue la précision de la simulation
| $$g$$ | Accélération gravitationelle | $$m/s^2$$ | $$9.8$$ | -50 à 50 | Applique une accélération verticale sur tout objet simulé
| $$\rho$$ | Densité de l'air | $$kg/m^3$$ | $$\approx0.123 $$| 0 à 2 | Contrôle l'épaisseur de l'air, donc la friction de l'air et la puissance du vent
| $$\vec{v}_{vent}$$ | Vitesse du vent | $$m/s$$ | $$0$$ | 0 à 100 (norme) | Décide à quelle vitesse l'air pousse sur tout objet simulé
| $$t_{v}$$ | "Taux de graisse", masse volumique de la volaille | $$kg / m^3$$ | $$1$$ | 0.01 à 10 | Se multiplie au volume pour donner la masse de la volaille
| $$r_{v}$$ | Rayon de la volaille | $$m$$ | $$1$$ | 0.3 à 2 | Permet de calculer le volume de l'oiseau et détecter les collisions
| $$e_{v}$$ | Resitution de la volaille | $$aucune$$ | $$ 0.5 $$ | 0 à 1 | Rend l'oiseau plus ou moins rebondissant
| $$k_{s}$$ | Constante de rappel du slingshot |  $$N/m$$ | $$10$$ | 0.01 à 200 | Augmente la vitesse  de l'oiseau après la propulsion du slingshot
| $$d_{s}$$ | Distance horizontale du slingshot à l'oiseau | $$m $$| $$5$$ | 1 à 15 | Modifie la trajectoire de l'oiseau dans le slingshot
| $$h_{s}$$ | Hauteur du slingshot |$$m $$| $$3.5$$| 2 à 15 | Modifie la trajectoire de l'oiseau dans le slingshot
| $$k_{b}$$ | Constante de rappel du bâtiment |  $$N/m $$|$$ 200$$ | 0 à 500 | Modifie l'élasticité du bâtiment
| $$a_{b}$$ | Constante d'amortissement du bâtiment | $$N{kg}/m $$| 1 | 0 à 50 | Stabilise les ressorts du bâtiment
| $$m_{b}$$ | Masse individuelle de chaque point dans le bâtiment | $$kg$$| $$1 $$| 0.5 à 10 | Modifie la masse totale du bâtiment
| $$e_{b}$$ | Restitution  |  $$ aucune $$| $$0.05$$ | 0 à 1 | Rend les collisions du bâtiment plus ou moins rebondissantes
| $$\mu_{s}$$ | Friction statique du sol | $$ aucune $$| $$0.54$$ | 0 à 10 | Fixe les objets sur le sol
| $$\mu_{c}$$ | Friction cinétique du sol | $$ aucune $$| $$0.32$$ | 0 à 10 | Ralentit les objets glissant sur le sol

### Les grandeurs observés
|Grandeur| Calcul| Ce qu'elle montre|
|:--- |:--- |:--- |
|Énergie cinétique | $$\frac{1}{2}mv_{v}^2$$ | L'énergie cinétique de l'oiseau
|Énergie potentielle  | $$m_vgh_{v}$$ | L'énergie potentielle de l'oiseau
|Énergie totale| $$K + U_g$$ | L'énergie totale de l'oiseau. Constant avant de toucher quelque chose. Sert de repère.
|Hauteur | $$ h_v $$ | Hauteur de l'oiseau
|Distance | $$ x_v $$ | Distance horizontale de l'oiseau sa position initiale

## VI. La vérification et la validation

## VII. Conclusion
