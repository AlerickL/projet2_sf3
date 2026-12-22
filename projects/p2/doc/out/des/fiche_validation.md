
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

- Titre court du sujet : Volaille Atrabilaire
- Membres de l'équipe :
    - Laurin Ruiz, William [2565025] 
    - Langlois, Alérick [2546596]
    - Delcourt, Arthur [2541195]

</div>

<br>
<br>

## Le phénomène

Décrivez le phénomène physique à simuler et les éléments qui y participent. Dites ce que l'utilisateur pourra y observer.

<div class="reponse-etudiant">

- Phénomène : Projeter de volaille sur des structures
- Éléments simulés : La gravité, des projectiles, des collisions, des structures
- Ce que l'utilisateur observe : il observe un oiseau qui collisionne avec une structure qui est une collision de masses pocntuelles.

</div>

## Le modèle

Donnez l'état de la simulation et les lois qui le font évoluer. Écrivez les formules du modèle : les lois d'évolution, l'état et le calcul d'un pas d'intégration, sur une demi-page environ. Terminez par le noyau du modèle, décrit en cinq lignes au plus.

<div class="reponse-etudiant">

- État : L'état de la simulation consiste des positions, vitesses et des sommes des forces appliqués sur l'oiseau et le bâtiment. Chacun agit comme un objet indépendant.
- Lois d'évolution : On utilise les équations de Newton et l'intégration selon la méthode d'Euler-Cromer (semi-implicite). On cherche à résoudre une équation différentielle trop complexe pour la résoudre analytiquement.
- Calcul d'un pas : On utilise l'intégration d'Euler semi-implicite. On calcule d'abord les forces, puis les collisions, puis on applique l'accélération et finalement la vitesse selon la nouvelle accélération.
- Noyau du modèle, en cinq lignes :
    1. Des objets simulés avec chacun leurs propres positions, vitesses et somme des forces appliquées
    1. Des "modificateurs", qui appliquent des forces sur tous les objets simulés
    1. L'application des liens du bâtiment avec des ressorts amortis
    1. Des détections de collisions *objet-sol* et *oiseau-mur*, puis leurs applications

</div>

## Les paramètres d'entrée

Donnez au moins cinq *paramètres d'entrée* : trois du modèle, un de l'affichage et un au choix de l'équipe. Pour une grandeur, donnez son symbole et son unité. Un réglage cosmétique, comme une couleur, ne compte pas, ni le pas de temps, ni la configuration du moteur.

<div class="reponse-etudiant">

| Sorte | Paramètre | Symbole | Unité | Effet attendu |
| :--- | :--- | :---: | :---: | :--- |
| Modèle | gravité| $$g$$ | $$m/s^2$$| Les objets simulés déscendrons |
| Modèle | constante de rappel du slinghot| $$k_s$$ | $$N/m$$ | Propulse l'oiseau quand il est dans le slingshot |
| Modèle | constante de rappel du bâtiment | $$k_b$$| $$N/m$$ | Maintient les masses ponctuelles qui composent le bâtiment ensemble|
| Affichage | Zoom |  |  | Zoom l'écran de la situation |
| Modèle | coefficient de restitution de l'oiseau | $$e$$ |$$aucune$$ | Détermine l'élasticité de l'oiseau dans ses collisions|

</div>

## La rétroaction visuelle

Insérez vos croquis : la vue dessinée avec `QPainter` et ses marqueurs, les graphiques `PyQtGraph` et leurs grandeurs, les valeurs affichées. Pour chaque marqueur et chaque graphique, nommez la grandeur physique qu'il montre.

<div class="reponse-etudiant">

- Vue et marqueurs : Montre l'oiseau, les masses ponctuelles du bâtiment, les élastiques entre eux, le sol, le slingshot et le vecteur vitesse (optionel)
- Graphique 1 : L'énergie cinétique, l'énergie potentiel et l'énergie total
- Graphique 2 : la hauteur à partir du sol de l'oiseau et la distance à l'origine de l'oiseau

</div>

## Les conditions d'acceptation

Pour chaque condition d'acceptation de l'énoncé (section III), dites en une ligne comment votre sujet la remplit.

<div class="reponse-etudiant">

| Condition d'acceptation | Comment le sujet la remplit |
| :--- | :--- |
| Pertinence | La situation n'a pas de solution analytique |
| Physique acquise | La collision et la gravité |
| Sujets exclus | La physique des matériaux avancé |
| Pas à pas | Chaque force est déterminé à chaque pas |
| Difficulté | Il faut approfondir les physiques de collision et de bâtiment |
| Paramètres | Un très grand nombre de paramètre possible pour chaque élément de la situation |
| Observabilité | Il est possible de voir l'oiseau et sa collision avec les bâtiments  |
| Taille | C'est un gros projet avec plusieurs objets à simuler qui ont chacun leurs particularités. De plus, ils intéragissent entre eux par des collisions |
| Angle distinct | Il y a la physique des projectiles, la physique des matériaux et la physique des collisions |

</div>

## Le niveau visé de l'envergure

Pour chaque dimension de l'envergure (feuille « Envergure » du [classeur des grilles d'évaluation](../final/grilles_evaluation.xlsx)), donnez le niveau visé, de $0$ à $3$, et ce qui le fera atteindre dans votre simulation.

<div class="reponse-etudiant">

| Dimension | Niveau visé | Ce qui le fera atteindre |
| :--- | :---: | :--- |
| D1. Modèle physique | 3 | Le modèle physique prend en compte beaucoup d'éléments différents et développe la matière pour ce qui est des collisions|
| D2. Résolution numérique | 2 | Nous avons un résolution numérique convenable (Euler-Crown) |
| D3. Interaction | 2 | Nous avons beaucoup de paramètres qui permettent de contrôler beacuoup de chose dans la situation, mais il est impossible d'interragir avec ça souris. |
| D4. Paramètres d'entrée | 3 | Il a beacoup de paramètre |
| D5. Rétroaction visuelle | 2 | On est capable de voir la réaction des changements des paramètre |
| D6. Graphiques de sortie | 3 | il y a plusieurs fichié png chargeable et il y a un zoom adaptable |
| D7. Originalité | 2 | C'est une simulation mêlant plusieurs aspects, mais il est fortement inspiré de la franchise Angry Bird |

</div>

<br>
<br>

## Suivi de la validation

Notez chaque rencontre avec l'enseignant : sa date, sa décision et les ajustements demandés. Notez aussi la cote provisoire de l'envergure, si l'enseignant en rend une.

<div class="reponse-etudiant">

Nous n'avons pas pris de notes sur quand nous avons rencontré l'enseignant. Cependant, il peut se rappeler que nous l'avons parlé plusieurs fois durant le cours du projet 2.

</div>
