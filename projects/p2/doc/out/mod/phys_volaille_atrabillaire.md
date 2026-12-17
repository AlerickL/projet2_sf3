# Volaille Atrabillaire

Le projet porte sur la simulation d'oiseau projeté sur des structures. Nous cherchons à observer plusieurs choses. Premièrement, nous voulons voire la physique des projectiles lancé à partir d'un élastique. Secondement, nous nous intéressons à la physique des objets solides. Troisièmement, nous analysons la physique des collisions.

Plusieurs choses peuvent varier dans la simulation. Pour ce qui est des constantes dans le milieu de la simulation, il y a la constante gravitationnelle et la densité de l'air. Pour le vent, il y a sa norme et sa force. Pour l'oiseau, il y a son taux de graisse, son rayon et sa restitution. Il est à noter que le taux de graisse est en réalité la masse volumique. Le slingshot a pour sa part une constante de rappel, une distance à partir du centre et une hauteur. le bâtiment possède une constante de rappel, un amortissement, la masse des points qui le composent et un coefficient de restitution. Le sol possède une friction statistique et une friction cinétique. Le pas de temps peut également être changé.

## I. Le problème

|Notation | Sens | Unité SI |
| :--- | :--- | :--- |
| $$g$$ | La constante gravitationnelle, elle est dirigé vers le bas lorsqu'elle est positive | $$m/s^2$$
| $$t_{v}$$ | Le taux de graisse de la volaille. C'est en réalité sa masse volumique | $$kg / m^3$$|
| $$r_{v}$$ | Le rayon de la volaille | $$m$$|
| $$t_{v}$$ | Le taux de graisse de la volaille. C'est en réalité sa masse volumique | $$kg / m^3$$|
| $$e_{v}$$ | Le coefficient de restitution de la volaille | $$ aucun $$|
| $$k_{s}$$ | La constante de rappel du slingshot | $$N/m $$|
| $$d_{s}$$ | La distance entre le centre et le slingshot  | $$m $$|
| $$h_{s}$$ | La hauteur du slingshot | $$m $$|
| $$k_{b}$$ | La constante de rappel du bâtiment, c'est celle entre les points qui le compose | $$N/m $$|
| $$m_{b}$$ | La masse des points qui composent, c'est celle entre les points qui le compose | $$N/m $$|

## II. Les hypothèses

## III. Le modèle

## IV. La résolution numérique

## V. Les paramètres et les grandeurs observées

## VI. La vérification et la validation

## VII. Conclusion
