# Modèle de physique du projet volaille atrabilaire

Le projet porte sur la simulation d'oiseau projeté sur des structures. Nous cherchons à observer plusieurs choses. Premièrement, nous voulons voire la physique des projectiles lancé à partir d'un élastique. Secondement, nous nous intéressons à la physique des objets solides. Troisièmement, nous analysons la physique des collisions.

Plusieurs choses peuvent varier dans la simulation. Pour ce qui est des constantes dans le milieu de la simulation, il y a la constante gravitationnelle et la densité de l'air. Pour le vent, il y a sa norme et sa force. Pour l'oiseau, il y a son taux de graisse, son rayon et sa restitution. Il est à noter que le taux de graisse est en réalité la masse volumique. Le slingshot a pour sa part une constante de rappel, une distance à partir du centre et une hauteur. Le bâtiment possède une constante de rappel, un amortissement, la masse des points qui le composent et un coefficient de restitution. Le sol possède une friction statistique et une friction cinétique. Le pas de temps peut également être changé.

## I. Le problème
### Système
Le système contient un slingshot, un oiseau et un bâtiment lui-même composé de masses ponctuels reliés par des ressorts.

### État
L'état est composé des positions, vitesses, masse et forces appliquées sur chaque objet de la simulation, donc la volaille (*aka* l'oiseau) et le bâtiment:


|Notation | Sens | Unité SI |
| :--- | :--- | :--- |
| $$\vec{x}_v$$ | Position du centre de la volaille | $m$
| $$h_v$$ | Hauteur de la volaille | $m$
| $$\vec{v}_v$$ | Vitesse de la volaille | $m/s$
| $$\sum\vec{F}_v$$ | La somme des forces appliquées sur la volaille | $N$ 
| $$\vec{a}_v$$ | L'accélération de l'oiseau | $m/s^2$
| $$m_v$$ | La masse de la volaille | $kg$
| $$x_b = \{\vec{x}_i\}$$ | Positions de tous les points dans le bâtiment | $m$
| $$v_b = \{\vec{v}_i\}$$ | Vitesses de tous les points dans le bâtiment | $m/s$
| $$\sum{F_b} = \{\sum\vec{F}_i\}$$ | La somme des forces appliquées sur chaque point du bâtiment | $N$
| $$\Delta x_b = \{\Delta x_i\}$$ | Étirements de chaque liaison dans le bâtiment | $m$
| $$S_l = \{S_i\}$$ | La surface des liens par rapport au vent\* | $m^2$
| $$K_v$$ | Énergie cinétique de la volaille | $J$
| $$U_{gv}$$ | Énergie potentielle gravitationelle de la volaille | $J$
| $$E_v$$ | Énergie totale de la volaille | $J$

*\* : Dans la version finale du projet, la surface est plutôt une constante assignée à chaque point du bâtiment.*

## II. Les hypothèses
Nous approximons le slingshot comme un ressort. Nous considérons que nous pouvons le faire, car un slingshot est élastique.

Nous approximons le bâtiment comme un ensemble de masses ponctuelles connectées par des ressorts. De cette façon, l'objet peut subir des coups et subir des déformations complexees.

Nous approximons l'oiseau comme une boule avec une densité constante. Comme ça, les collisions sur le plan de la simulation, son volume et sa masse sont faciles à calculer.

Hypothèse| Justification| Ce qu'elle exclut| Domaine de validité
|:--- |:--- |:--- |:--- |
| Le slingshot est un ressort avec une longueur de repos nulle.| Le slingshot agit comme un ressort qui tire jusqu'à ce qu'il atteint sa longueur initiale (0m). | Les physiques d'un élastique qui arrête de tirer lorsqu'il atteint sa longueur de repos. | Ne marche que si on considère que le ressort n'a pas de longueur où il est incompressible. Il n'est pas un ressort avec une longueur minimale physique. |
| Le bâtiment est un ensemble de masses ponctuelles connectées par des ressorts. | L'approximation permet de faire subir au bâtiment des collisions, des bris et des déformations. | Nous ne pouvons pas appliquer la physique des objets rigides. | Ne marche que si on considère le bâtiment comme étant dense en certains points et que les liens entre eux sont idépendants. |
| Les liens du bâtiment sont des ressorts amortis | Afin que les liaisons entre les points du bâtiment soient stables, elles doivent être amorties, sinon le bâtiment subit des oscillations | Une simulation où la stabilisation des ressorts proviendrait des forces externes, comme en vraie vie. | Ces forces externes peuvent être approximées grâce à un amortissement basé sur la vitesse relative des deux points.
| L'oiseau est une boule avec une densité constante | Il est plus facile de calculer le volume, l'aire, la masse et les collisions. | Une forme plus détaillée qui décrit un oiseau plus réaliste. | On peut ignorer les imperfections sur la surface de l'oiseau lorsqu'il ne comporte pas un relief trop extrême. Heureusement, les volailles atrabilaires sont obèses et leurs ailes ne sont pas assez développées pour se séparer de leurs corps.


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

Pour les ressorts composés 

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
- $\vec{V}$ est la vitesse relative au vent et $V$ est sa norme
- $S$ est la surface de référence, normale à la vitesse relative (en $m^2$)
- $C_x$ est le coefficient de trainée de l'objet (pas d'unité)

D'ailleurs
$$\vec{V} = \vec{v}_{vent} - \vec{v}_{objet}$$

Naturellement, le vent sera appliqué, car la la vitesse relative sera nulle que lorsque $\vec{v}_{vent} = \vec{v}_{objet}$. La trainée sera alors appliquée afin que $\vec{V} \to \vec{0}$, donc que ${\vec{v}_{objet} \to \vec{v}_{vent}}$.

On peut aussi observer que la trainée est proportionelle à la vitesse relative, au carré. Cela implique qu'un objet doublant sa vitesse relative, sera freiné quatre fois plus par l'air.

La surface normale de la volaille est décrite comme:
$$S_v = {4\pi {r_v}^2 \over 2} = {2 \pi {r_v}^2}$$

La surface normale d'un mur composé des points $\vec{p}_a$ et $\vec{p}_b$ est décrite comme:
$$S_{ab} = |(\vec{p}_a - \vec{p}_a) \cdot \hat{V}| \times L$$
où $L$ correspond à la largeur (dans la troisième dimension) du mur.

**Il est importante de noter que nous n'avons pas implémenté ces dernières formules de surface. Nous utilisons plutôt une constante pour les deux types d'objetSimule.**

### Collision
Une collision implique deux objets qui sont superposés. Dans une simulation idéale, aucun objet devrait être superposé à un autre. Cependant, puisque nous travaillons avec une simulation à étapes discrètes, nous ne pouvons pas détecter les collisions exactement au moment où elles adviennent. Alors, nous devons compenser pour le fait que ces objets soient légèrement inter-imbriqués.

Voici les informations nécessaires pour résoudre une collision entre deux objets, $a$ et $b$, en assumant qu'ils n'ont pas de rotation:
- Soit $\hat{n}$, la normale unitaire de la collision. Elle correspond à la normale de la surface de $b$ qui a touché $a$.
- Soit $p$, la pénétration des deux objets. $p > 0$ si les objets sont inter-imbriqués.
- Soient $m_a$ et $m_b$, masses des deux objets.
- Soient $\vec{x}_a$ et $\vec{x}_b$, positions des deux objets.
- Soient $\vec{v}_a$ et $\vec{v}_b$, vitesses des deux objets.
- Soient $e_a$ et $e_b$, restitutions de collision des deux objets.

Avant de rentrer dans les détails de la résolution, nous devons définir ce qu'est une *impulsion*. Une impulsion est une force appliquée quasi-instantanément. Cependant, comme notre simulation a un pas de temps définit et qui est grand relativement à une valeur infinitesimale, nous approximons cette impulsion en la définissant comme un changement instantané de vitesse:
$$\vec{I} = m\Delta\vec{v}$$
et que 
$$\sum{\vec{I}} = m\Delta\vec{v}$$

Cette formule provient de la première loi de Newton, si l'on considère que $\Delta\vec{v} = \vec{a}\Delta t$.

La raison pourquoi nous utilisons des impulsions au lieu de forces est qu'elles permettent d'appliquer un changement de vitesse $\Delta v$ directement et instantanément.

Finalement, une collision engendre deux réponses chez les deux objets:
- Un déplacement inversement proportionel à la masse pour résoudre l'imbrication des deux objets.
- Une impulsion inversement proportionelle à la masse et proportionelle à la restitution pour résoudre la vitesse de rapprochement relatif des deux objets.

#### Déplacement
Soient $\Delta \vec{x}_a$ et $\Delta \vec{x}_b$, les déplacements appliqués aux deux objets, inversement proportionels à la masse des objets respectifs.
$$\Delta \vec{x} = p\hat{n}(m_a + m_b)$$
$$\Delta \vec{x}_a = {\Delta \vec{x} \over m_a}$$
$$\Delta \vec{x}_b = -{\Delta \vec{x} \over m_b}$$

Notez que nous multiplions $\Delta x$ par $(m_a + m_b)$ afin de *normaliser la répartition du déplacement*. C'est-à-dire le répartir de manière qu'il n'y ait aucune perte ou augmentation de celui-ci globalement.

Géométriquement, le déplacement sert seulement d'éloigner les deux objets juste assez pour qu'ils ne se touchent plus, avec la normale et la pénétration. Pour appliquer le déplacement, il faut simplement l'ajouter à la position des objets.

*Il est important de savoir que dans le cas de collision entre la volaille et un mur, nous appliquons le déplacement sur la volaille seulement, car selon nos observations, déplacer les points du bâtiment le rend instable.*

#### Impulsion
Avant d'appliquer une impulsion sur les objets, il faut d'abord déterminer si les objets se rapprochent ou s'éloignent. Si les objets se rapprochent, ils vont rentrer en collision encore à la prochaine étape de simulation. Alors, il faut les faire rebondir entre eux selon la normale de collision $\hat{n}$. Cependant, si les objets se séparent déjà sans intervention, il n'est pas nécessaire d'appliquer une impulsion pour changer leur trajectoire.

Soit $v_s$, la vitesse de séparation des objets. Si $v_s < 0$, les objets se rapprochent. On ignore alors les $v_s > 0$.

$$v_s = (\vec{v}_a - \vec{v}_b) \cdot \hat{n}$$

Puis, nous devons trouver la nouvelle vitesse de séparation à imposer pour que les deux objets rebondissent, proportionellement à leur restitution et inversement proportionellement à leur masse. L'objet le plus léger a moins d'inertie, alors il rebondira plus que l'objet le plus lourd si les deux ont une retitution égale.

Soit $v'_{sa}$ et $v'_{sb}$, la nouvelle vitesse de séparation désirée pour l'objet $a$ et $b$.

$$
v'_s = \begin{cases}
    {-v_s(m_a + m_b) \over e_a + e_b}, &\quad\text{si $e_a + e_b \neq 0$}\\
    {0}, &\quad\text{sinon}
\end{cases}
$$
$$v'_{sa} = {v'_s e_a \over m_a}$$
$$v'_{sb} = {v'_s e_b \over m_b}$$

Comme le déplacement, il faut aussi *normaliser* la vitesse de séparation en multipliant par $(m_a + m_b)$ et en divisant par $(e_a + e_b)$ si $e_a + e_b \neq 0$.

Ensuite, nous devons trouver le $\Delta v$ (variation de vitesse) nécessaire pour obtenir la vitesse de séparation désirée chez les deux objets.

$$\Delta v_a = v_{sa}' - v_s$$
$$\Delta v_b = v_{sb}' - v_s$$

Pour avoir l'impulsion de chaque objet:
$$\vec{I}_a = \Delta v_a\hat{n} \times m_a$$
$$\vec{I}_b = -\Delta v_b\hat{n} \times m_b$$

Par contre, lors de l'application de l'impulsion, $m_a$ et $m_b$ seront annulés, donc pour appliquer plus efficacement l'impulsion, nous pouvons faire ceci:
$$\vec{v}' = \vec{v} \pm {\Delta v \hat{n} \times m \over m} = \vec{v} \pm {\Delta v\hat{n}}$$
$$\rarr \vec{v}'_a = \vec{v}_a + \Delta v_a\hat{n}$$
$$\rarr \vec{v}'_b = \vec{v}_b - \Delta v_b\hat{n}$$

#### Détails d'implémentation
Dans la simulation, le sol a un coefficient de restituion de $1$, pour permettre un rebondissement entièrement élastique pour $e_v = 1$. De plus, le sol, ayant une masse infinie, subit ni un déplacement, ni une impulsion. L'entiereté du déplacement est alors consacré à l'autre objet à l'étude. La friction est aussi appliquée sur les objets en collision avec le sol.

#### Détection des collisions
Pour la détection des collisions, consultez le document
[Détection des collisions](./detection_collision.md).

### L'énergie totale du système

L'énergie cinétique et potentielle de la volaille sont évalués. Nous partons de la formule : 
$$ K = \frac{1}{2}mv^2 $$
,$$ U_g = mgh $$
et $$ E = K + U_g $$
Nous remplaçons les valeurs par les caractéristiques de la volaille. Nous obtenons :
$$ K_v = \frac{1}{2}m_vv_v^2$$
,$$ {U_g}_v = m_vgh_v$$
et $$ E_v = K_v + {U_g}_v $$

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
|2 | $$ \sum{\vec{F}} \mathrel{+}= -mg \hat{j} $$ | Applique la gravité | $\sum{\vec{F}}$, masse $m$ et gravité $g$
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
|Témoins| Ce qui doit coincider | Résultat| Comparaison | Explication |
|:--- |:--- |:--- |:--- |:--- |
|La volaille avec une restitution de 1 et qui rebondit sur le sol|La variation d'énergie totale (On s'attend à ce que ce soit constant)|Oscille et diminue légèrement au cours du temps. Ça diminue environ de 0.096% par seconde (ça oscille, mais ça finit par diminuer avec le temps) |Dans la réalité, l'énergie de la volaille est parfaitement constante. Ce n'est pas le cas dans notre simulation. |Notre méthode d'intégration numérique créer une légère erreur à chaque étape. Celle-ci s'accumule et se répercute dans l'évaluation de l'énergie du système. C'est pour cela que cela oscille légèrement avec le temps (surestime puis sous-estime en boucle).|
|La volaille à ras du sol est lancé sur le bâtiment avec les deux ayant une restitution nulle. Le rayon de la volaille est de 2|Les deux énergies totales (celle de l'anlayse et celle numérique) doivent devenir nul. |L'énergie total st de 1.73 |Il y a une légère variation entre les deux, de 1.73 J|Nous ne faisons qu'une approximation numérique de la collision, donc il y aura toujours une légère erreur.|


## VII. Conclusion
Le modèle explique bien les collisions entre un objet circulaire et un segement. Il explique bien également l'application de la gravité et de la friction. Les lois du vent et du ressort amortie sont des approximations pratiques de phénomènes physique très complexes. La méthode d'intégration numérique utilisé amène certaines erreur, notamment pour ce qui est de la conservation de l'énergie totale.
## Référence

### Collision

- **Collision entre deux segments:**  
[Intersection point of two lines (2 dimensions) - Paul Bourke, 1989](https://web.archive.org/web/20060911055655/http://local.wasp.uwa.edu.au/%7Epbourke/geometry/lineline2d/)

- **Collision entre cercle et segment**  
*avec mouvement*  
[Circle-Line Collision Tutorial ](https://ericleong.me/research/circle-line/#the-closest-point-on-a-line-to-a-point-algorithm)


- **Résolution de collision entre masses ponctuelles**  
[Collisions of Point Masses in Two Dimensions - Andrew Morrison](https://phys.libretexts.org/Courses/Joliet_Junior_College/JJC_-_PHYS_110/College_Physics_for_Health_Professions/08%3A_Linear_Momentum_and_Collisions/8.07%3A_Collisions_of_Point_Masses_in_Two_Dimensions)

- **Résolution de contacts entre masses ponctuelles**  
*Game physics engine development* -- *Ian Millington*, Chapitre 7 (*page 103*)


### Modificateurs

- **Trainée**  
[Trainée - Wikipedia](https://fr.wikipedia.org/wiki/Tra%C3%AEn%C3%A9e)

- **Gravitation**
[Gravitation - Wikipedia](https://fr.wikipedia.org/wiki/Gravitation)

- **Amortissement physique**
[Amortissement physique - wikipedia](https://fr.wikipedia.org/wiki/Amortissement_physique)
