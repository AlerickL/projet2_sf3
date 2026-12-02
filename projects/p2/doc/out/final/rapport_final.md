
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

- Nom, Prénom [matricule] de l'étudiant 1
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

Liste des exigences partiellement fonctionnelles ou non fonctionnelles :
- Titre 1 :
    - Description :
    - Raison principale :
- Titre 2 :
    - Description :
    - Raison principale :
- ...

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
1. ...
1. ...
1. ...
1. Écarts entre la conception initiale et le logiciel remis :
    - Écart 1 : ... Raison : ...
    - Écart 2 : ... Raison : ...
    - ...

Usage de l'IA, s'il y a lieu : outil et date ; demande faite ; partie touchée ; ce que vous avez retenu.

</div>

### Paramètre d'entrée au choix

Parmi les cinq *paramètres d'entrée*, un est laissé au choix de l'équipe. Répondez aux questions suivantes :
1. Quel paramètre avez-vous choisi, et quel effet observable a-t-il sur la simulation ?
1. Que fait-il comprendre du phénomène que les autres paramètres ne montrent pas ?

<div class="reponse-etudiant">

Réponse aux questions sur le paramètre au choix :
1. Paramètre : ... Effet observable : ...
1. ...

Usage de l'IA, s'il y a lieu : outil et date ; demande faite ; partie touchée ; ce que vous avez retenu.

</div>

### Intégration numérique, configuration du moteur et validation du modèle

La simulation n'a de valeur que si son résultat est juste et qu'elle tient le temps réel. Répondez aux questions suivantes :
1. Quelle méthode d'intégration avez-vous retenue ? Pourquoi celle-ci plutôt qu'une autre ?
1. Quel pas $\Delta t$ avez-vous retenu par défaut, et comment l'avez-vous choisi (stabilité, précision, temps réel) ?
1. Quelles valeurs par défaut votre simulation propose-t-elle pour la configuration du moteur : la vitesse et le tic ? Avec ces réglages, quelles charge et vitesse effective le panneau de contrôle affiche-t-il ? Ces mesures montrent-elles que le défaut du moteur pour le flux et la livraison convient à votre simulation ? Nommez un ajustement que ces mesures vous ont fait faire.
1. Quels mécanismes avez-vous mis en place pour valider le modèle (tests, cas limites, grandeurs conservées, comparaison à une solution connue, etc.) ? Pour chacun, indiquez ce qu'il vérifie et où il se trouve dans le projet.

<div class="reponse-etudiant">

Réponse aux questions sur l'intégration, la configuration du moteur et la validation :
1. Méthode d'intégration : ... Raison : ...
1. Pas $\Delta t$ par défaut : ... Choix : ...
1. Configuration du moteur par défaut :
    - Vitesse : ... Tic : ...
    - Charge mesurée : ... Vitesse effective : ...
    - Défaut du flux et de la livraison : convient ou non, et pourquoi : ...
    - Ajustement fait : ...
1. Mécanismes de validation :
    - Mécanisme 1 : ... Ce qu'il vérifie : ... Emplacement : ...
    - Mécanisme 2 : ... Ce qu'il vérifie : ... Emplacement : ...
    - ...

Usage de l'IA, s'il y a lieu : outil et date ; demande faite ; partie touchée ; ce que vous avez retenu.

</div>

### Vectorisation du calcul

Le calcul d'un pas doit être vectorisé avec `NumPy` autant que possible. Répondez aux questions suivantes :
1. Nommez un calcul de votre pas que vous avez vectorisé. Sur quels tableaux opère-t-il (forme et contenu), et quelle boucle Python remplace-t-il ?
1. Reste-t-il une boucle Python dans le calcul d'un pas ? Si oui, pourquoi ne peut-elle pas être vectorisée ?

<div class="reponse-etudiant">

Réponse aux questions sur la vectorisation :
1. Calcul vectorisé : ... Emplacement : ... Tableaux : ... Boucle remplacée : ...
1. ...

Usage de l'IA, s'il y a lieu : outil et date ; demande faite ; partie touchée ; ce que vous avez retenu.

</div>

### Structures de données

Outre l'utilisation de `NumPy` pour les calculs numériques, identifiez une structure de données que vous avez utilisée dans votre projet. Attention, on désire que votre choix soit pertinent dans le contexte du projet. Répondez aux questions suivantes :
1. Quelle structure de données avez-vous choisie ?
1. Dans quel contexte l'avez-vous utilisée ?
1. Pourquoi cette structure de données est-elle pertinente dans le contexte du projet et pourquoi l'avez-vous retenue plutôt qu'une autre ?

<div class="reponse-etudiant">

Réponse aux questions sur les structures de données :
1. ...
1. ...
1. ...

Usage de l'IA, s'il y a lieu : outil et date ; demande faite ; partie touchée ; ce que vous avez retenu.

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
    - Encapsulation : ...
    - Héritage : ...
    - Polymorphisme : ...
1. Modélisation de la classe abstraite `QSimulationPanel` :
    1. Avantage 1 : ...
    1. Avantage 2 : ...
    1. Inconvénient : ... 
1. Utilité du polymorphisme : ...

Usage de l'IA, s'il y a lieu : outil et date ; demande faite ; partie touchée ; ce que vous avez retenu.

</div>

### Interprétation du mandat

Le mandat du projet présente volontairement quelques zones d'ombre que votre équipe devait interpréter. Autrement dit, certaines informations sont implicites et requièrent soit une discussion avec l'enseignant précisant les détails manquants, soit une prise de décisions éclairées au sein de l'équipe. Répondez aux questions suivantes :
1. Nommez au moins une zone d'ombre que vous avez identifiée dans le mandat. Attention, il doit s'agir d'une zone d'ombre **significative** qui a eu un impact sur la modélisation ou la réalisation du projet.
1. Quelle décision a été prise par votre équipe concernant cette zone d'ombre et pourquoi ?

<div class="reponse-etudiant">

Réponse aux questions sur l'interprétation du mandat :
1. Zone d'ombre identifiée : ...
1. Décision prise et raison : ...

Usage de l'IA, s'il y a lieu : outil et date ; demande faite ; partie touchée ; ce que vous avez retenu.

</div>

### Points bonis

Pour chaque ajout présenté pour des points bonis, indiquez ce qu'il est, où il se trouve (fichiers, classes), pourquoi il a été fait et ce qu'il apporte de fondamentalement nouveau. Si vous n'en présentez aucun, indiquez simplement : `Aucun ajout présenté`.

<div class="reponse-etudiant">

Ajouts présentés pour des points bonis :
- Ajout 1 (boni visé : ...) :
    - Ce qu'il est : ...
    - Emplacement : ...
    - Raison : ...
    - Ce qu'il apporte de nouveau : ...
    - Usage de l'IA, s'il y a lieu : outil et date ; demande faite ; partie touchée ; ce que vous avez retenu.
- ...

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
- Prénom et nom de l'étudiant 1
    1. ...
    1. ...
    1. ...
    1. ...
- Prénom et nom de l'étudiant 2
    1. ...
    1. ...
    1. ...
    1. ...
- ...

</div>

<br>
<br>

## Apport des membres
N'oubliez pas que vous devez **obligatoirement** remplir en équipe la feuille « Identification » du classeur des grilles d'évaluation, [`doc/out/final/grilles_evaluation.xlsx`](./grilles_evaluation.xlsx) : le projet, les membres et l'apport de chacun.