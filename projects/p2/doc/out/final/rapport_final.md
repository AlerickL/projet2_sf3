
<style>
  .reponse-etudiant {
    border: 1px solid #804020;
    background-color: #80808020;
    padding: 15px 30px;
    border-radius: 5px;
  }
</style>

<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

# Rapport

### 420-SF3 Projet 2 - Simulab

<br>
<br>

## Directives pour remplir le rapport

Voici les directives importantes pour la rédaction de votre rapport :
- Il est **très important** de comprendre que **toutes** vos réponses **doivent** être **techniques**, **précises** et **concises**. Évitez les généralités, les phrases vagues et les discours philosophiques.
- Sauf pour la section `Évaluation individuelle`, vous devez répondre aux questions en équipe.
- Chaque section **doit** être complétée.
- Tout usage de l'intelligence artificielle se déclare, selon les [mises en garde](../../in/informations/mises_en_garde_ia.md#déclarer-un-usage). Il se déclare dans la boîte de réponse de la section qui traite de la partie touchée, à la ligne `Usage de l'IA`, ou dans la section `Points bonis` pour un ajout présenté. Un usage qui touche la modélisation se déclare dans les références du document de modélisation.
- Votre rapport consiste à remplir **ce** document `markdown` en insérant vos réponses exclusivement dans les sections encadrées par une boîte de réponse (comme ci-dessous). 

    <div class="reponse-etudiant">

    Contenu de votre réponse. 

    Si votre réponse nécessite des instructions `markdown`, vous devez laisser une ligne vide après la balise `<div>` et avant la balise `</div>`. C'est le cas ici à cause des caractères *apostrophe inversée* `` ` `` (ou *backtick* en anglais).

    Cette section **ne doit pas** être modifiée ou supprimée.

    </div>

- Vous **ne devez pas** : 
    - supprimer ces boîtes de réponse;
    - modifier le reste du document.
- Pour retrouver rapidement ces sections, recherchez `reponse-etudiant`.

<br>
<br>

## Identification des membres de l'équipe

<div class="reponse-etudiant">

- Langlois, Alérick [2546596]
- Nom, Prénom [matricule] de l'étudiant 2
- Pignon, François [12345678]
- ...
- mettre le nom de tous les étudiants et retirer cette ligne

</div>

<br>
<br>

## Respect des exigences

Identifiez quelles sont les exigences du projet qui sont partiellement ou aucunement fonctionnelles. Pour chaque exigence, indiquez :
- un titre
- une courte description de l'exigence
- la raison principale pour laquelle l'exigence n'est pas (ou partiellement) fonctionnelle

Si toutes les exigences sont fonctionnelles, indiquez simplement : `Toutes les exigences sont fonctionnelles`.

<div class="reponse-etudiant">
Toutes les exigences sont fonctionnelles
</div>

<br>
<br>

## Discussions techniques

### Conception et modélisation

La réalisation du projet repose sur une première étape consistant à rédiger un document de modélisation et à faire une conception préliminaire basée sur un diagramme de classes UML et une maquette de l'interface utilisateur avant même le début du développement. Dans ce contexte, répondez aux questions suivantes :
1. En quoi le document de modélisation a-t-il guidé l'écriture du modèle ? Donnez un exemple précis.
1. De votre point de vue, quelle a été l'utilité du diagramme de classes UML dans le cadre de ce projet ?
1. En quoi la réalisation de la maquette de l'interface utilisateur a-t-elle été pertinente ?
1. Nommez les principaux écarts entre votre conception initiale (maquette et diagramme de classes) et le logiciel remis, et donnez la raison de chacun.

<div class="reponse-etudiant">

Réponse aux questions sur la conception et la modélisation :  
1. Les documents de modélisation de physique ont aidé, par exemple, l'écriture du modificateur Slingshot. Nous avons implémenté la loi de hooke (vectorisé) dans celui-ci.
1. Le diagramme UML a été utile pour mieux séparer le travail et être efficace. Tout le monde pouvait se concentrer sur sa partie, tout en faisant référence à d'autres méthodes dans d'autres classes. Sans UML, nous n'aurrions pas été capable de produire un prototype si rapidement. Par exemple, quelqu'un à pu s'occuper de l'application des modificateurs sur les objetSimule sans avoir du les programmer précédemment par lui-même, car il savait comment les position était supposément stocké (ndarray de 2 dimension).
1. Nous avons pu nous séparer le travail d'affichage. Soit, une personne a travaillé sur l'affichage de l'oiseau, et une autre sur l'affichage du Slingshot. Ensuite, nous avons fait les modifications nécessaires pour lier ces deux éléments visuels (l'élastique) sans problèmes vu que nos parties étaient cohérentes avec la maquette. En effet, nous avions le même système de référence.
1. Écarts entre la conception initiale et le logiciel remis :
    - Écart 1 : Classes de collision Raison : Nous n'avions pas envisagé que les collisions auraient demandé autant de code et de méthodes différentes. Nous avons donc décidé de créer des classes qui appliquent les collisions, un peu comme un pseudo-modificateur dépendant du contenu de notre objet d'InfoCollision.
    - Écart 2 : la classe ObjetSimule qui englobe ObjetPhysique Raison : Suite au changement du cher professeur de la logique des paramètres avec la dataclass VolailleParams, nous avons réalisé qu'en pratique, tout était un objet simulé, et que nous n'avions pas besoin d'objets sans paramètres ni modificateurs.



</div>

### Paramètre d'entrée au choix

Parmi les cinq *paramètres d'entrée*, un est laissé au choix de l'équipe. Répondez aux questions suivantes :
1. Quel paramètre avez-vous choisi, et quel effet observable a-t-il sur la simulation ?
1. Que fait-il comprendre du phénomène que les autres paramètres ne montrent pas ?

<div class="reponse-etudiant">

Réponse aux questions sur le paramètre au choix :
1. Paramètre : les paramètres du vent Effet observable : Ils viennent directement modifier un de nos modificateurs sur l'oiseau (la force du vent) et met à jour le dessin du vent.
1. Ce paramètre affiche le vecteur vent à côté pour que l'utilisateur puisse mieux visualiser la brise. Aussi, cela nous permet de comprendre comment bouge un projectile dans un milieu qui possède du vent (comme il en est dans la vrai vie pour les projectiles).


</div>

### Intégration numérique, configuration du moteur et validation du modèle

La simulation n'a de valeur que si son résultat est juste et qu'elle tient le temps réel. Répondez aux questions suivantes :
1. Quelle méthode d'intégration avez-vous retenue ? Pourquoi celle-ci plutôt qu'une autre ?
1. Quel pas $\Delta t$ avez-vous retenu par défaut, et comment l'avez-vous choisi (stabilité, précision, temps réel) ?
1. Quelles valeurs par défaut votre simulation propose-t-elle pour la configuration du moteur : la vitesse et le tic ? Avec ces réglages, quelles charge et vitesse effective le panneau de contrôle affiche-t-il ? Ces mesures montrent-elles que le défaut du moteur pour le flux et la livraison convient à votre simulation ? Nommez un ajustement que ces mesures vous ont fait faire.
1. Quels mécanismes avez-vous mis en place pour valider le modèle (tests, cas limites, grandeurs conservées, comparaison à une solution connue, etc.) ? Pour chacun, indiquez ce qu'il vérifie et où il se trouve dans le projet.

<div class="reponse-etudiant">

Réponse aux questions sur l'intégration, la configuration du moteur et la validation :
1. Méthode d'intégration : Euleur-Crown Raison : Elle est simple et donne de bons résultats 
1. Pas $\Delta t$ par défaut : 10 ms Choix : Ce pas est stable et permet à la simulation de fonctionner avec la vitesse de base. Par exemple, la volaille ne traverse normalement pas le mur.
1. Configuration du moteur par défaut :
    - Vitesse : x 1.00 Tic : 10 ms
    - Charge mesurée : 40% Vitesse effective : x 1.00
    - Défaut du flux et de la livraison : Convient, car la simulation roule sans problème
1. Mécanismes de validation :
    - Mécanisme 1 (comparaison avec une solution connue) : Vérification de la conservation de l'énergie. Ce qu'il vérifie : Vérifie que l'énergie totale (cinétique + potentielle) de l'oiseau est conservée Emplacement : Section 6 du document de modélisation.
    - Mécanisme 2 (comparaison avec une solution connue): Vérification du coefficient de restitution. Ce qu'il vérifie : L'oiseau perd tout son énergie lors des collisions. Emplacement : Section 6 du document de modélisation.
    - Mécanisme 3 (test) : On vérifie la validité de notre classe QVolailleParams avec la fonction construite par nous : check_parametre.

</div>

### Vectorisation du calcul

Le calcul d'un pas doit être vectorisé avec `NumPy` autant que possible. Répondez aux questions suivantes :
1. Nommez un calcul de votre pas que vous avez vectorisé. Sur quels tableaux opère-t-il (forme et contenu), et quelle boucle Python remplace-t-il ?
1. Reste-t-il une boucle Python dans le calcul d'un pas ? Si oui, pourquoi ne peut-elle pas être vectorisée ?

<div class="reponse-etudiant">

Réponse aux questions sur la vectorisation :
1. **Calcul vectorisé** : Le calcul du pas pour un objet (par exemple, la volaille atrabilaire) **Emplacement** : projects\p2\model\volaille_atrabilaire\objet_simule.py **Tableaux** : Les tableaux de 2 par n pour la vitesse, la position, et les forces. **Boucle remplacée** : Nous aurions premièrement besoin d'une liste d'objets simulés, puis d'utiliser un boucle for pour itérer chaque objet de la liste, accéder sa position, sa vitesse, ses forces, et les modifier.
1. Il reste la boucle python pour appliquer tous nos modificateurs différents. Celle-ci ne peut pas être remplacé par Numpy, car les opérations sont des appels de méthodes dans des objets différents, et non de simples opérations de matrices


</div>

### Structures de données

Outre l'utilisation de `NumPy` pour les calculs numériques, identifiez une structure de données que vous avez utilisée dans votre projet. Attention, on désire que votre choix soit pertinent dans le contexte du projet. Répondez aux questions suivantes :
1. Quelle structure de données avez-vous choisie ?
1. Dans quel contexte l'avez-vous utilisée ?
1. Pourquoi cette structure de données est-elle pertinente dans le contexte du projet et pourquoi l'avez-vous retenue plutôt qu'une autre ?

<div class="reponse-etudiant">

Réponse aux questions sur les structures de données :
1. La liste
1. Pour contenir nos modificateurs
1. Numpy n'était pas necéssaire, car aucun calcul n'est fait sur les modificateurs. Grâce à la liste, nous pouvons facilement ajouter ou retirer le modificateur vent


</div>

### Paradigme de programmation orientée objet

Dans le but de consolider vos compétences en programmation orientée objet (POO), ce projet met l'accent sur l'utilisation de ce paradigme. Répondez aux questions suivantes :
1. Dans le code que **vous** avez produit, nommez au moins un endroit où vous avez utilisé :
    - l'encapsulation
    - l'héritage
    - le polymorphisme
1. Nommez 2 avantages et 1 inconvénient de la modélisation proposée pour la classe abstraite `QSimulationPanel`.
1. Pourquoi le polymorphisme est-il particulièrement utile dans ce projet ?

<div class="reponse-etudiant">

Réponse aux questions sur la POO :
1. Utilisation des concepts de la POO dans le code produit :
    - Encapsulation : Les liens et les points dans la structure sont séparés et ne se connaisseront jamais, afin qu'ils soient indépendants. Grâce à cela, ils n'ont qu'à interagir entre eux depuis la structure parente. En plus, ils sont read-only, donc cela assure qu'un bâtiment restera lui-même, et ne sera pas modifié au milieu de la simulation, hors des opérations possibles.
    - Héritage : La classe modificateur permet de définir le patron de base (intéractions avec le reste du projet), pour tous les modificateurs du code, puis d'ajouter chaque loi dans son modificateur respectif. 
    - Polymorphisme : La classe ObjetSimule définit plusieurs types d'objets (oiseau et points) qui ont un comportement identique mais des utilités différentes.
1. Modélisation de la classe abstraite `QSimulationPanel` :
    1. Avantage 1 : l'implémantation facile des simulations dans l'application (onglets différents)
    1. Avantage 2 : La gestion de la charge du dessin, du calcul, et de l'affichage est gérée par QSimulationPanel.
    1. Inconvénient : Vu qu'un seul moteur est créé par QSimulationPanel, cette classe ne permet pas d'utiliser plusieurs fils pour le modèle de la simulation.
1. Utilité du polymorphisme : L'essence du moteur (soit, le step, les snapshots, etc.) est basé sur le polymorphisme. Les mêmes contrats pour la création d'une simulation sont utilisé pour toutes les simulations.

</div>

### Interprétation du mandat

Le mandat du projet présente volontairement quelques zones d'ombre que votre équipe devait interpréter. Autrement dit, certaines informations sont implicites et requièrent soit une discussion avec l'enseignant précisant les détails manquants, soit une prise de décisions éclairées au sein de l'équipe. Répondez aux questions suivantes :
1. Nommez au moins une zone d'ombre que vous avez identifiée dans le mandat. Attention, il doit s'agir d'une zone d'ombre **significative** qui a eu un impact sur la modélisation ou la réalisation du projet.
1. Quelle décision a été prise par votre équipe concernant cette zone d'ombre et pourquoi ?

<div class="reponse-etudiant">

Réponse aux questions sur l'interprétation du mandat :
1. Zone d'ombre identifiée : La gestion des paramètres.
1. Décision prise et raison : Nous avons décidé de créer notre propre classe volaille_params et de l'injecté dans le modèle, au lieu de gérer les paramètres à l'extérieur de celui-ci.


</div>

### Points bonis

Pour chaque ajout présenté pour des points bonis, indiquez ce qu'il est, où il se trouve (fichiers, classes), pourquoi il a été fait et ce qu'il apporte de fondamentalement nouveau. Si vous n'en présentez aucun, indiquez simplement : `Aucun ajout présenté`.

<div class="reponse-etudiant">

Ajouts présentés pour des points bonis :
- Système de caméra :
    - Caméra qui s'ajuste dynamiquement en fonction de la position de la volaille et de la structure.
    - projet2_sf3\projects\p2\gui\volaille_atrabilaire\q_volaille_vue.py
    - Permet de voir tous les éléments pertinents.
    - Sans caméra dynamique, la fenêtre aurait été trop petite pour certains cas de simulations (ex. grosse collision)

</div>

<br>
<br>

## Évaluation individuelle

Cette section décrit une contribution individuelle au projet par chaque membre de l'équipe selon son point de vue. Les sujets à couvrir sont :
1. nommez **la** tâche à laquelle vous avez contribué de la manière la plus significative
1. décrivez brièvement le défi le plus important de cette tâche et comment vous l'avez surmonté
1. selon vous, quelle est la partie la plus difficile de tout le projet en considérant uniquement les aspects techniques
1. selon vous, quelle est la partie la plus difficile de tout le projet en considérant exclusivement l'organisation du travail en équipe

<div class="reponse-etudiant">

Évaluation individuelle par étudiant :
- Alérick Langlois
    1. Nous avons fait beaucoup de pair programming, donc j'ai rarement programmé seul. Cependant, j'ai produit une bonne partie de la première version du modèle dans les premiers jours pour qu'on puisse avoir une base à améliorer. 
    1. La création et l'envoit du snapshot a été le plus difficile pour moi. J'ai dû passer un bon moment à analyser les autres simulations pour comprendre quoi faire.
    1. La compréhension, et non juste l'implémentation, du contrat de simulation. Soit, comprendre comment le moteur utilise l'information donnée pour fonctionner.
    1. S'assurer que tout le monde est sur la même page/ a la même compréhension du projet. Nous avons passé beaucoup de temps à essayer de comprendre le code des autres, et à expliquer notre propre code aux autres.
- William Laurin Ruiz
    1. Les physiques, car je me suis occupé seulement de la détection et l'application des collisions, en plus des modificateurs appliqués sur la simulation.
    1. Le défi le plus important était de faire des physiques qui étaient vraisemblables sans faire des calculs trop lourds ou compliqués. Un enjeu important était l'optimization des calculs vectorizés avec plusieurs objets en même temps. Les masques ont nécessité de longues périodes de pensée intense chez moi.
    1. Cependant, la tâche la plus difficile serait de calculer les collisions. Les collisions sont techniquement le sujet le plus compliqué du projet, car il y a plusieurs aspects à prendre en compte pour s'assurer que la simulation reste stable et énergétiquement constante. Non seulement cela, mais il y a avait peu de ressources sur lesquelles je pouvais me baser dessus, car elles proposaient toutes des version légèrement différentes de formules trop simples de collision.
    1. J'attribue le code le plus complexe que j'ai écrit à mon code numpy qui a servi à générer le bâtiment paramétriquement, puisqu'il est horriblement complexe et incompréhensible. Cependant, encore une fois, je crois que les collisions sont la partie la plus difficile en exécution et technicalité en général.
- Arthur Delcourt
    1. Ma contribution la plus importante est le commencement et l'avancement du document de modélisation de physique.
    1. Le plus grand défis était de comprendre certaines formulations du guide de création du modèle physique. Je l'ai surmonté en relisant le texte à plusieurs reprise et en débatant à propos de celui-ci avec mes autres collègues.
    1. Ce qui me semble la partie la plus difficile pour ce qui est des aspects techniques est la vectorisation. Plus spécifiquement, c'est le code relié aux collisions et aux bâtiments (la détection, la construction du bâtiment, etc...)
    1. Selon moi, la partie la plus difficile pour ce qui est du travail en équipe est de s'assurer que tout le monde comprennent la conception du projet. En effet, il m'a été personnellement difficile d'avancer autonomement à un certain moment ; je voulais commencer la classe d'application des collisions, mais je ne savais pas ce qu'étais supposé être la conception (le fait que je n'avais pas beaucoup d'expérience dans le calcul des collisions ne m'a pas aidé à me faire une idée claire de ce que je devais programmer). Il m'a fallut prendre du temps pour lire attentivement le code et ainsi régler cette lacune.
- ...

</div>

<br>
<br>

## Apport des membres
N'oubliez pas que vous devez **obligatoirement** remplir en équipe la feuille « Identification » du classeur des grilles d'évaluation, [`doc/out/final/grilles_evaluation.xlsx`](./grilles_evaluation.xlsx) : le projet, les membres et l'apport de chacun.
