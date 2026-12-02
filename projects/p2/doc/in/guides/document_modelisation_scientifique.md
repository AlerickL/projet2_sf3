<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

<a id="home"></a>

# Le document de modélisation scientifique

Un document de modélisation scientifique **décrit** un phénomène du monde réel par des lois et des équations, **avant** qu'il soit simulé.

Il part du phénomène, pas d'une fonction. Il choisit ce qu'il en garde, dit d'où vient chaque loi et prévoit comment contrôler le calcul et le modèle. Il ne contient pas de code : le calcul d'un pas s'écrit en équations et en étapes. Les rappels de physique ajoutent souvent une section « En code » ; un document de modélisation s'arrête aux étapes.

Les rappels de physique suivants sont des documents de ce genre : « Le pendule à n pivots par la somme des forces », la série « Le feu d'artifice » (le tir et l'éclatement, l'air, la lumière), la série « Le maillage par la somme des forces », « Champs gravitationnels et électriques » et « Intégration temporelle du mouvement ». Ce guide en tire la structure à rebours. Il suit le format du guide du [document de modélisation mathématique](document_modelisation_mathematique.md).

## 1. En quoi consiste le document

Le document répond à cinq questions :
- quoi : le phénomène, le système étudié et son état ;
- sous quelles hypothèses : ce que le modèle garde du phénomène, et ce qu'il laisse de côté ;
- par quelles lois : les équations, leur origine et leur passage à l'évolution de l'état ;
- comment calculer : la méthode numérique et le pas de temps, justifiés ;
- comment contrôler : la vérification du calcul et la validation du modèle.

| Terme | Sens |
| :--- | :--- |
| **État** | les grandeurs qui suffisent, avec les lois, à déterminer l'évolution du système : la position et la vitesse de chaque masse |
| **Paramètre** | une grandeur fixée avant le calcul et constante pendant : une masse, un coefficient, le pas de temps $\Delta t$, l'état initial |
| **Grandeur observée** | une grandeur calculée à partir de l'état, pour être montrée ou contrôlée : l'énergie, une tension, une période |
| **Témoin** | un cas dont le résultat est connu d'avance, auquel on compare le calcul : une solution exacte, une grandeur conservée, un bilan |
| **Grandeur de contrôle** | un témoin suivi pendant tout le calcul : une grandeur dont l'évolution est connue d'avance, comme l'énergie totale, constante sans frottement |
| **Vérification** | le jugement du calcul : résout-il bien les équations du modèle ? |
| **Validation** | le jugement du modèle : représente-t-il bien le phénomène ? |

Le document diffère du document mathématique sur quatre points :

| Aspect | Document mathématique | Document scientifique |
| :--- | :--- | :--- |
| Objet | une fonction ou un calcul | un phénomène et le système qui le porte |
| Unités | aucune : des nombres purs | une unité et un ordre de grandeur pour chaque grandeur |
| Point de départ | des définitions | des lois et des hypothèses |
| Contrôle | des valeurs exactes, des cas qui redonnent un résultat connu | la vérification du calcul, puis la validation du modèle |

Les outils mathématiques, comme une méthode d'intégration, viennent d'un document mathématique. Le document scientifique y renvoie sans les redémontrer, par exemple aux [Méthodes d'intégration temporelle](../rappels/phys_integration_temporelle.md).

Comme le document mathématique, il se lit à deux niveaux : le corps pour appliquer, les annexes pour justifier. Certains rappels de physique mettent cette justification dans une section « Les détails » plutôt qu'en annexe.

## 2. Structure

### Les sections

| Section | Contenu | Exemple dans les rappels |
| :--- | :--- | :--- |
| Titre | Le phénomène, nommé simplement. | « Le feu d'artifice : l'air » |
| Ouverture | Un ou deux paragraphes, sans titre : le phénomène, ce qu'on cherche à observer, ce qui peut varier. Au besoin, le tableau des notions mobilisées. | « Ce qui varie dans le problème : la loi de traînée et son coefficient, le diamètre des étoiles, le vent, la combustion, et le pas de calcul. » |
| I. Le problème | Le système : ce qui en fait partie, ce qui agit de l'extérieur. L'état. Le tableau de notation, avec les unités. | « Un pendule à plusieurs pivots est une chaîne : un point fixe, puis des masses reliées par des tiges rigides. » |
| II. Les hypothèses | Chaque simplification, sa justification, ce qu'elle exclut et le domaine où elle vaut. | une tige « rigide, de masse négligeable » (pendule, §I.1) ; la loi de traînée choisie par le nombre de Reynolds (l'air, §I.1) |
| III. Le modèle | Les lois, chacune avec son origine, puis les équations d'évolution de l'état, en temps continu. Pour un équilibre, le système d'équations à résoudre. | la tension « se déduit de la longueur » (pendule, §I.2) |
| IV. La résolution numérique | La méthode retenue ; le calcul d'un pas, écrit pour ce problème et découpé en étapes ; les échelles de temps ; le choix du pas de temps et sa stabilité. Les compromis entre précision, coût du calcul et temps réel. Les valeurs par défaut du pas $\Delta t$ et de la configuration du moteur (vitesse, tic), justifiées, et les cadences du calcul qui en découlent. | « Un pas de calcul » (pendule, §I.3) ; « Le pas de temps » (l'air, §III.1) |
| V. Les paramètres et les grandeurs observées | Chaque paramètre : symbole, unité, valeur de référence, domaine, effet. Pour un *paramètre d'entrée*, ses bornes et sa valeur par défaut dans le logiciel. L'état initial du scénario de référence. Chaque grandeur observée : son calcul, ce qu'elle montre. | la synthèse des paramètres de l'air : $C_d$, $d$, $\vec{w}$, $t_b$, $\Delta t$ |
| VI. La vérification et la validation | Les témoins du calcul, dont la grandeur de contrôle, puis la comparaison au phénomène réel et ce qui explique les écarts. | « Vérifier, puis juger » (le drapeau, §V) ; « Le frottement » (pendule, §III.5) |
| VII. Conclusion | Un à trois paragraphes : ce que le modèle explique, ses limites. | « L'éclatement partage, l'air sépare. » |
| Annexes, au besoin | Les démonstrations qui couperaient le fil du corps. | « Les forces qui dépendent de la vitesse », annexe A d'« Intégration temporelle du mouvement » |
| Références | La source de chaque loi, de chaque valeur mesurée et de chaque méthode. Les usages de l'intelligence artificielle, déclarés selon les [mises en garde](../informations/mises_en_garde_ia.md#déclarer-un-usage). | les articles cités en fin de chaque rappel |

Les sections principales sont numérotées en chiffres romains, les sous-sections en chiffres arabes.

Les rappels ne suivent pas ce plan à la lettre : ils répartissent les hypothèses, les paramètres et les vérifications au fil du texte. Le document de modélisation les rassemble, pour qu'on les trouve et qu'on les contrôle.

Quand le phénomène se construit par cas de plus en plus riches, la variante **progression** reprend les sections III à VI pour chaque cas, chacun s'appuyant sur le précédent. Le pendule passe ainsi d'un pivot à deux, puis à n. Un phénomène riche se découpe aussi en documents successifs : la série du feu d'artifice traite le tir et l'éclatement, puis l'air, puis la lumière. Les liens entre ces fichiers suivent les règles du [document de modélisation mathématique](document_modelisation_mathematique.md#le-découpage-en-plusieurs-fichiers).

### Les tableaux récurrents

| Tableau | Colonnes | Exemple de ligne |
| :--- | :--- | :--- |
| Notions mobilisées | Source, Notions, Statut | mécanique ; poids, tension, deuxième loi de Newton ; prérequis |
| Notation | Notation, Sens, Unité SI | $T$ ; tension de la tige, positive quand la tige tire ; N |
| Hypothèses | Hypothèse, Justification, Ce qu'elle exclut, Domaine de validité | tige de masse négligeable ; elle pèse peu devant la masse qu'elle porte ; l'inertie de la tige ; masse de la tige très inférieure à celle de la masse |
| Étapes d'un pas | Étape, Calcul, Utilise | 2 ; $T = m\,(\vec{g} \cdot \vec{u} + \lVert \vec{v} \rVert^2 / l)$ ; $\vec{u}$ et la vitesse |
| Paramètres | Symbole, Unité, Valeur de référence, Domaine, Effet | $C_d$ de la bombe ; sans unité ; $0{,}3$ ; $0{,}2$ à $0{,}47$ ; la vitesse terminale varie comme $1/\sqrt{C_d}$ |
| Grandeurs observées | Grandeur, Calcul, Ce qu'elle montre | énergie totale ; $K + U$, à partir des positions et des vitesses ; constante en l'absence de frottement, donc témoin |
| Témoins | Témoin, Ce qui doit coïncider, Résultat | pendule simple lâché à $90°$ ; la tension simulée et $3mg\cos\theta$ ; $3{,}00\,mg$ au point bas |
| Effets absents | Effet réel, Ce qu'il fait, Dans le modèle | frottement dans les articulations ; dissipe l'énergie à chaque pliage ; absent |

Les tableaux des hypothèses, des paramètres et des grandeurs observées rassemblent ce que les rappels disent au fil du texte. Dans le tableau de notation, l'unité remplace la précision du document mathématique.

## 3. Lignes directrices

| Ligne directrice | Mise en pratique |
| :--- | :--- |
| Donner une unité à chaque grandeur <br> *éviter le nombre nu* | Chaque grandeur a son unité SI au premier emploi, dans le tableau de notation. Chaque équation est homogène : chacun de ses termes a la même unité, ce qui se vérifie avant tout calcul. Des unités réduites, où l'on pose par exemple $G = 1$, sont permises si elles sont dites, avec le retour aux unités SI. |
| Situer chaque valeur <br> *éviter la valeur sans source ni ordre de grandeur* | Une constante mesurée a sa source et ses conditions : la masse volumique de l'air, $1{,}2$ kg/m³ à $20$ °C au niveau de la mer. Une valeur choisie pour illustrer est dite telle : « valeur choisie pour l'illustration et non mesurée sur une chaîne réelle ». Les grandeurs qui en découlent, comme une vitesse terminale ou une période, donnent l'ordre de grandeur du phénomène. |
| Dire d'où vient chaque loi <br> *éviter la formule tombée du ciel* | En mécanique, une force vient d'une loi fondamentale (la gravitation), d'une loi empirique (le ressort de Hooke, la traînée quadratique avec son coefficient mesuré et sa source) ou d'une contrainte. Une tige rigide n'a pas de loi de force : sa tension se déduit de la condition qui garde sa longueur. |
| Borner chaque hypothèse <br> *éviter l'hypothèse sans domaine* | Chaque hypothèse dit quand elle cesse de valoir, si possible par un nombre. La période $2\pi\sqrt{l/g}$ ne vaut qu'aux petits angles : lâché à $90°$, le pendule de $1$ m a une période de $2{,}37$ s, et non de $2{,}01$ s. La traînée est linéaire sous un nombre de Reynolds d'environ $1$, quadratique au-delà d'environ $10^3$, ni l'une ni l'autre entre les deux. |
| Écrire le modèle comme l'évolution d'un état <br> *éviter les équations sans ordre de calcul* | Quand le phénomène évolue dans le temps, nommer l'état, puis écrire sa dérivée en fonction de l'état : $d\vec{r}/dt = \vec{v}$ et $d\vec{v}/dt = \vec{a}(\vec{r}, \vec{v}, t)$. Un équilibre, comme un pont chargé, s'écrit plutôt comme un système d'équations. Le calcul d'un pas part de l'état à l'instant $t$ : toutes ses étapes, sauf la dernière, le lisent sans le modifier. |
| Respecter les échelles de temps <br> *éviter le pas choisi au hasard* | Une **échelle de temps** est la durée sur laquelle un processus change notablement une grandeur : une période, une durée d'amortissement $\tau$. Le pas de temps reste petit devant la plus courte, ou la méthode la contourne. Sur $dv/dt = -v/\tau$, Euler explicite explose si $\Delta t > 2\tau$, change le signe de $v$ à chaque pas si $\Delta t > \tau$, et n'est précis que si $\Delta t \ll \tau$. La stabilité et l'ordre des méthodes sont rappelés dans [Méthodes d'intégration temporelle](../rappels/phys_integration_temporelle.md). |
| Vérifier le calcul <br> *éviter une simulation jugée à l'œil* | Prévoir des témoins : un cas limite à solution exacte, une grandeur conservée, un bilan d'énergie, l'ordre mesuré quand le pas de temps diminue. Le pendule se juge par la longueur de chaque tige et par l'énergie totale. |
| Valider le modèle <br> *éviter de confondre erreur de calcul et limite du modèle* | Comparer le modèle au phénomène : une valeur observée, un ordre de grandeur publié, un comportement connu. La période de la Lune, calculée à $27{,}5$ jours, est observée à $27{,}3$ jours. Une fois le calcul vérifié, un écart qui persiste quand le pas de temps diminue, sur une grandeur qui converge comme l'énergie ou une période, vient du modèle. Une vraie chaîne se calme en quelques secondes ; la chaîne simulée sans frottement s'agite sans fin, quel que soit le pas. Le tableau des effets absents nomme ce que le modèle ignore. |
| Suivre les lignes directrices du document mathématique <br> *éviter deux normes pour deux documents voisins* | Définir avant d'employer, un terme par concept, montrer le calcul par étapes, prévoir le contrôle, renvoyer plutôt que recopier, tableau pour le structuré, écrire sobrement : ces [lignes directrices](document_modelisation_mathematique.md#3-lignes-directrices) valent aussi ici. |

## Bilan

Un bon document de modélisation scientifique est une **référence** : il dit ce que le modèle garde du phénomène, d'où vient chaque loi et dans quel domaine le modèle vaut. C'est aussi un **outil de conception** : son état devient les données du code, ses étapes celles du calcul d'un pas, ses paramètres les réglages du logiciel, et ses témoins les tests.

[↩️](#home)
