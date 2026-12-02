<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

<a id="home"></a>

# Le document de modélisation mathématique

Un document de modélisation mathématique **décrit** un problème en langage mathématique **avant** qu'il soit programmé.

Il ne contient ni code, ni classes, ni interface. Il ne refait pas non plus un cours : une notion acquise s'y rappelle en une phrase et une formule.

## 1. En quoi consiste le document

Le document répond à trois questions :
- quoi : le problème, en une phrase, et les grandeurs qu'il met en jeu ;
- avec quoi : les formules qui lient ces grandeurs, et les paramètres qui les font varier ;
- comment contrôler : les valeurs exactes auxquelles comparer les valeurs approchées, et les cas qui redonnent un résultat connu.

Il se lit à deux niveaux :

| Niveau | Contenu | Objectif |
| :--- | :--- | :--- |
| **Le&nbsp;corps** | Les définitions, les formules prêtes à appliquer, les paramètres et leurs effets, les cas qui redonnent un résultat connu. | Mode application : tout ce qu'il faut pour concevoir et coder. |
| **Les&nbsp;annexes** | Les démonstrations, en annexes A, B, … | Mode justification : d'où vient chaque formule. |

Une démonstration va en annexe dès qu'elle couperait le fil du corps. Le corps y renvoie par un lien, à l'endroit où la formule est énoncée.

## 2. Structure

### Les sections

| Section | Contenu | Exemple dans les rappels |
| :--- | :--- | :--- |
| Titre | Le sujet, nommé simplement. | « Transformation canonique d'une fonction » |
| Ouverture | Un ou deux paragraphes, sans titre : pourquoi le sujet compte, ce qui peut varier dans le problème. | les rappels de dérivée, d'intégration et de transformation |
| I. Rappel des fondamentaux | Le problème en une phrase, puis la formule centrale, le principe de calcul et le renvoi au lexique. | « Le problème de la dérivée numérique est d'approximer la pente $m$ d'une fonction en un point d'intérêt […] » |
| II. Paramètres de configuration | « Une … est entièrement définie par les paramètres suivants : », puis une sous-section par paramètre. Le paramètre 1 est toujours l'objet étudié, la fonction. | $f$, $\delta_x$, $s_x$, $\delta_y$, $s_y$ pour la transformation canonique |
| III. Consolidation mathématique (facultative) | Ce que le modèle permet de résoudre, de simplifier ou de regrouper, quand c'est pertinent : forme résolue ou simplifiée, effet de chaque paramètre sur un résultat, effet sur l'erreur. Le corps donne les formules ; les démonstrations vont en annexe. | les sections « La dérivée » et « L'intégrale » des résultats de la transformation canonique, démontrées en annexes A et B |
| IV. Conclusion | Un à trois paragraphes : ce que les paramètres contrôlent, le compromis qu'ils règlent. Puis la synthèse des paramètres. | « un arbitrage entre la précision et le coût de calcul » (intégration) |
| Annexes | Les démonstrations. | annexes A et B des résultats de la transformation canonique |

Les sections principales sont numérotées en chiffres romains, les sous-sections en chiffres arabes.

Quand le sujet est une collection de cas comparables plutôt qu'un calcul à paramètres, la variante **catalogue** remplace les sections II et suivantes : une section par cas, numérotée en chiffres arabes, avec les mêmes rubriques dans le même ordre. Le [catalogue de fonctions](../../../../p1/doc/in/rappels/math_fonctions_suggerees.md) en est l'exemple : figure, domaines (paramètres de forme compris), effet de chaque paramètre de forme, équation, dérivée, intégrale.

### Le découpage en plusieurs fichiers

Une partie devient un fichier séparé quand elle sert plusieurs documents, ou quand sa longueur noierait le document principal.

| Partie | Quand en faire un fichier | Exemple |
| :--- | :--- | :--- |
| Notations communes | elles servent plusieurs documents | le [lexique](../../../../p1/doc/in/rappels/math_lexique.md) |
| Consolidation mathématique | elle est longue, ou ses démonstrations le sont | les [résultats de la transformation canonique](../../../../p1/doc/in/rappels/math_transformation_canonique_resultats.md) |
| Collection de cas | elle sert de référence à plusieurs analyses | le [catalogue de fonctions](../../../../p1/doc/in/rappels/math_fonctions_suggerees.md) |

Chaque fichier garde l'en-tête et un titre, et se lit seul. Les liens suivent quatre règles :

| Règle | Mise en pratique |
| :--- | :--- |
| Lien relatif | le chemin part du fichier courant, `math_lexique.md` ou `../rappels/math_lexique.md`, jamais un chemin absolu |
| Titre comme texte du lien | « [Transformation canonique d'une fonction](…) », jamais « ici » ni « le document 2 » |
| Lien au point d'usage | le lien est posé là où la notion sert : la section I renvoie au lexique, la conclusion de la transformation renvoie à ses résultats |
| Lien dans les deux sens | le fichier séparé renvoie à son document principal dès son ouverture ; une ancre vise une section précise, comme `#annexe-a1` pour une démonstration |

Le contenu vit dans un seul fichier. Les autres y renvoient sans le recopier.

### La sous-section d'un paramètre

| Élément | Forme | Exemple |
| :--- | :--- | :--- |
| Titre | le symbole, puis le nom | « 3. $s_x$ : l'échelle horizontale » |
| Rôle | une phrase : ce que le paramètre fait | « Étire ou resserre la courbe le long de l'axe des $x$ » |
| Au besoin, valeur neutre | la valeur qui annule son effet, s'il en a une | « La valeur neutre est $s_x = 1$. » |
| Au besoin, tableau des éléments | ce qui le définit : domaine, formules | le point d'évaluation $x_i^* = x_i + \alpha h$ |
| Au besoin, tableau des valeurs | chaque valeur caractéristique et son effet, valeur interdite comprise | les valeurs de $s_x$ : neutre, dilatation, contraction, réflexion, interdit |

### Les tableaux récurrents

| Tableau | Colonnes | Rôle |
| :--- | :--- | :--- |
| Notation | Notation, Terme, Précision | définir chaque symbole une fois, avant usage |
| Éléments | Élément, Description | ce qui définit un paramètre ou une analyse |
| Valeurs | Valeur de X, Nom de l'effet ou de la méthode, Description | les valeurs caractéristiques d'un paramètre |
| Effets | Paramètre, Effet sur … | l'effet de chaque paramètre sur un résultat |
| Comparaison | une colonne par cas | des cas décrits par les mêmes attributs (sinus, cosinus, tangente) |
| Synthèse | Paramètre, Description | en conclusion, une ligne par paramètre, avec sa valeur neutre s'il en a une |

## 3. Lignes directrices

| Ligne directrice | Mise en pratique |
| :--- | :--- |
| Définir avant d'employer <br> *éviter le symbole qui surgit dans une formule* | Chaque symbole est défini à son premier emploi, dans le texte ou dans un tableau de notation. Les notations communes à plusieurs documents vivent dans un lexique partagé. |
| Un terme par concept <br> *éviter les synonymes alternés* | Un concept garde le même nom partout : « valeur approchée », jamais tantôt « estimation ». Deux mots désignent deux concepts : la fonction $f$ et sa courbe, l'ensemble des points $(x, f(x))$. Un accent garde un seul sens : le chapeau, $\widehat{v}$, marque la valeur approchée. |
| Séparer les paramètres de forme de la position et de la taille <br> *éviter le paramètre qui ne change pas l'allure* | Un paramètre de forme change l'allure de la courbe. Une translation ou une échelle la déplace ou la redimensionne seulement : elle relève de la transformation canonique. |
| Nommer la valeur neutre et la valeur interdite <br> *éviter le domaine implicite* | Si un paramètre a une valeur neutre, la dire. Toute valeur interdite est dite avec sa raison : $s_x = 0$ divise par zéro ; les bornes d'intégration de la tangente doivent appartenir à la même branche. |
| Montrer le calcul par étapes <br> *éviter la formule d'un seul bloc* | Nommer chaque étape de $x$ à $y$ avant de donner la formule composée. La transformation canonique écrit $x \to u \to v \to y$ : une transformation avant la fonction, la fonction, une transformation après. |
| Prévoir le contrôle <br> *éviter une valeur approchée sans valeur exacte à comparer* | Donner les valeurs exactes et les erreurs qui mesurent l'écart, l'erreur absolue $E_a$ et l'erreur relative $E_r$ du lexique. Donner un cas qui redonne un résultat connu : $p = 0$ redonne le sinus ; le cosinus est un sinus décalé. Quand un résultat s'obtient de deux façons, montrer qu'elles coïncident. |
| Renvoyer plutôt que recopier <br> *éviter le document qui refait le cours* | Une notion acquise se rappelle en une phrase et une formule. Une formule nouvelle est démontrée en annexe, ou présentée comme connue avec sa source. |
| Tableau pour le structuré, prose pour le raisonnement <br> *éviter les énumérations déguisées en phrases* | Paramètres, cas, valeurs et comparaisons vont en tableau. Les phrases portent le raisonnement : pourquoi, d'où vient, ce qu'il faut en retenir. |
| Écrire sobrement <br> *éviter les phrases longues et les incises* | Phrases courtes, une idée par phrase. Formules en LaTeX : `$...$` dans le texte, `$$...$$` hors texte. |

## Bilan

Un bon document de modélisation est une **référence** : il se lit seul, définit tout ce qu'il emploie et dit d'où vient chaque formule. C'est aussi un **outil de conception** : ses paramètres deviennent les réglages du logiciel, ses étapes de calcul celles du code, et ses valeurs exactes ses tests.

[↩️](#home)
