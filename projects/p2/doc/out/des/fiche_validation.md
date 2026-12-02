
<style>
  .reponse-etudiant {
    border: 1px solid #804020;
    background-color: #80808020;
    padding: 15px 30px;
    border-radius: 5px;
  }
</style>

<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

# Fiche de validation

### 420-SF3 Projet 2 - Simulab

<br>
<br>

## Directives pour remplir la fiche

Cette fiche présente le sujet que votre équipe propose à l'enseignant. Elle se remplit avant la rencontre de validation, à partir du guide [Préparation d'un sujet ouvert](../../in/guides/preparation_sujet_ouvert_simulation.md). Voici les directives importantes :
- La fiche tient en deux pages environ. Les réponses sont **techniques**, **précises** et **concises**.
- Chaque section **doit** être complétée, en équipe.
- Les croquis sont des fichiers image déposés dans le dossier `doc/out/assets/`, puis insérés ici. Des croquis faits à la main et photographiés sont acceptés.
- La programmation ne commence qu'après l'acceptation du sujet. Si l'enseignant demande un ajustement, la fiche est corrigée et présentée de nouveau.
- La fiche reste dans la remise finale, dans la version acceptée par l'enseignant.
- Vos réponses vont exclusivement dans les boîtes de réponse, comme au rapport final. Vous **ne devez pas** supprimer ces boîtes ni modifier le reste du document. Pour les retrouver, recherchez `reponse-etudiant`.

<br>
<br>

## Identification

<div class="reponse-etudiant">

- Titre court du sujet : ...
- Membres de l'équipe :
    - Nom, Prénom [matricule] de l'étudiant 1
    - Nom, Prénom [matricule] de l'étudiant 2
    - ...

</div>

<br>
<br>

## Le phénomène

Décrivez le phénomène physique à simuler et les éléments qui y participent. Dites ce que l'utilisateur pourra y observer.

<div class="reponse-etudiant">

- Phénomène : ...
- Éléments simulés : ...
- Ce que l'utilisateur observe : ...

</div>

## Le modèle

Donnez l'état de la simulation et les lois qui le font évoluer. Écrivez les formules du modèle : les lois d'évolution, l'état et le calcul d'un pas d'intégration, sur une demi-page environ. Terminez par le noyau du modèle, décrit en cinq lignes au plus.

<div class="reponse-etudiant">

- État : ...
- Lois d'évolution : ...
- Calcul d'un pas : ...
- Noyau du modèle, en cinq lignes :
    1. ...

</div>

## Les paramètres d'entrée

Donnez au moins cinq *paramètres d'entrée* : trois du modèle, un de l'affichage et un au choix de l'équipe. Pour une grandeur, donnez son symbole et son unité. Un réglage cosmétique, comme une couleur, ne compte pas, ni le pas de temps, ni la configuration du moteur.

<div class="reponse-etudiant">

| Sorte | Paramètre | Symbole | Unité | Effet attendu |
| :--- | :--- | :---: | :---: | :--- |
| Modèle | ... | ... | ... | ... |
| Modèle | ... | ... | ... | ... |
| Modèle | ... | ... | ... | ... |
| Affichage | ... | ... | ... | ... |
| Au choix | ... | ... | ... | ... |

</div>

## La rétroaction visuelle

Insérez vos croquis : la vue dessinée avec `QPainter` et ses marqueurs, les graphiques `PyQtGraph` et leurs grandeurs, les valeurs affichées. Pour chaque marqueur et chaque graphique, nommez la grandeur physique qu'il montre.

<div class="reponse-etudiant">

- Vue et marqueurs : ...
- Graphique 1 : ...
- Graphique 2 : ...
- Valeurs affichées, s'il y a lieu : ...

Croquis : ...

</div>

## Les conditions d'acceptation

Pour chaque condition d'acceptation de l'énoncé (section III), dites en une ligne comment votre sujet la remplit.

<div class="reponse-etudiant">

| Condition d'acceptation | Comment le sujet la remplit |
| :--- | :--- |
| Pertinence | ... |
| Physique acquise | ... |
| Sujets exclus | ... |
| Pas à pas | ... |
| Difficulté | ... |
| Paramètres | ... |
| Observabilité | ... |
| Taille | ... |
| Angle distinct | ... |

</div>

## Le niveau visé de l'envergure

Pour chaque dimension de l'envergure (feuille « Envergure » du [classeur des grilles d'évaluation](../final/grilles_evaluation.xlsx)), donnez le niveau visé, de $0$ à $3$, et ce qui le fera atteindre dans votre simulation.

<div class="reponse-etudiant">

| Dimension | Niveau visé | Ce qui le fera atteindre |
| :--- | :---: | :--- |
| D1. Modèle physique | ... | ... |
| D2. Résolution numérique | ... | ... |
| D3. Interaction | ... | ... |
| D4. Paramètres d'entrée | ... | ... |
| D5. Rétroaction visuelle | ... | ... |
| D6. Graphiques de sortie | ... | ... |
| D7. Originalité | ... | ... |

</div>

<br>
<br>

## Suivi de la validation

Notez chaque rencontre avec l'enseignant : sa date, sa décision et les ajustements demandés. Notez aussi la cote provisoire de l'envergure, si l'enseignant en rend une.

<div class="reponse-etudiant">

- Rencontre 1 :
    - Date : ...
    - Décision : sujet accepté, ou ajustement demandé
    - Ajustements demandés : ...
- ...
- Cote provisoire de l'envergure, s'il y a lieu : ...

</div>
