<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

# Projet 2 - Guide de préparation pour la simulation de physique à sujet ouvert

Ce document présente les étapes de préparation pour la validation de la simulation personnalisée du projet 2.

## Objectifs

- [ ] Une simulation de physique **pas à pas** <br> Présente un état, des lois d'évolution, un pas de temps. 
- [ ] Une physique **tirée de vos cours** <br> Des notions vues à ce moment de votre DEC, dans les cours de physique suivis ou en cours. 
- [ ] Des **paramètres d'entrée** riches <br> Des paramètres permettent à l'utilisateur de régler la simulation. Un changement s'applique avec ou sans réinitialisation de la simulation, selon le paramètre.
- [ ] Une **rétroaction visuelle** riche pendant la simulation <br> Une rétroaction dynamique riche permet de comprendre ce qui se passe. Elle est composée de sections distinctes :
    - un graphique représentant la simulation elle-même, réalisé avec `QPainter`
    - au moins deux graphiques techniques représentant des grandeurs physiques de la simulation (ex: énergie, vitesse, etc.) réalisés avec `PyQtGraph`

Une infrastructure logicielle est fournie et gère le contrôle de la simulation (démarrer, suspendre, avancer d'un pas, réinitialiser). 

## Exigences propres au sujet libre

- [ ] Physique fondée sur les acquis. <br> Chaque notion utilisée vient d'un cours suivi ou en cours actuel. Des extensions simples aux notions de base sont permises, voire même attendues. Rappelez-vous que ce n'est pas l'enseignant d'informatique qui règle vos problèmes de science, c'est vous les experts! 
- [ ] Hors des acquis de 4e session <br> Vous ne pouvez pas aborder des notions d'ondes, d'optique ondulatoire, d'oscillateur harmonique résolu, de probabilités comme fondement.
- [ ] Pas à pas obligatoire, pas une simulation symbolique précalculée <br> L'état avance par un pas de temps. Une trajectoire tirée d'une formule ne sert qu'à prédire à côté de la simulation pour des questions de validation ou de comparaison.
- [ ] Difficulté <br> Plusieurs degrés de liberté ou plusieurs éléments en interaction. Des lois, des contraintes ou des couplages non triviaux.
- [ ] Taille <br> Le sujet est réalisable dans le temps alloué, selon la taille de l'équipe.
- [ ] Paramètres d'entrée <br> Votre simulation doit avoir au moins cinq paramètres d'entrée, chacun avec un effet visible sur ce qui se passe. Trois sont des paramètres du modèle, qui changent réellement le comportement observé. Un est un paramètre de l'affichage, et le dernier est au choix. Un réglage cosmétique, comme une couleur, ne compte pas.
- [ ] Rétroaction visuelle <br> 
    - une image créée avec `QPainter` représentant la simulation elle-même avec des marqueurs visuels (vecteurs, couleurs, etc.) liés à une grandeur physique.
    - au moins deux graphiques techniques créés avec `PyQtGraph` représentant des grandeurs physiques de la simulation

## Avant de proposer

- [ ] Vous avez déjà réfléchi à la physique du projet. Vous avez établi quelques idées et identifié au moins :
    - un phénomène physique à simuler
    - les éléments impliqués
    - les lois qui font évoluer l'état
    - les paramètres à régler, avec leurs unités
    - le dessin représentant le phénomène physique
    - les graphiques techniques à produire et les grandeurs physiques à représenter
    - le niveau visé dans chaque dimension de l'envergure (feuille « Envergure » du [classeur des grilles d'évaluation](../../out/final/grilles_evaluation.xlsx))
- [ ] Vous savez décrire le noyau du modèle en cinq lignes.
- [ ] Vous avez quelques croquis esquissés représentant les paramètres d'entrée, le dessin de la simulation et les graphiques des grandeurs physiques (document préliminaire ou *brainstorm* sur les maquettes finales à produire plus tard).
- [ ] Chacun de vous peut expliquer le projet sans les autres. On insiste sur cette partie.

## La fiche de validation

Vous présentez votre sujet dans la *fiche de validation*. Son gabarit est fourni : [`doc/out/des/fiche_validation.md`](../../out/des/fiche_validation.md). Vous la remplissez avant la rencontre avec l'enseignant. Elle reste ensuite dans la remise finale. Elle contient :

- [ ] Un titre court.
- [ ] Les noms des membres.
- [ ] La description des points de la section « Avant de proposer », sur une à deux pages.
- [ ] Les formules du modèle : lois d'évolution, état, pas d'intégration. Une demi-page.
- [ ] Vos croquis des rétroactions visuelles : la scène, les paramètres, les mesures affichées.
- [ ] Pour chaque condition d'acceptation de l'énoncé, une ligne qui dit comment le sujet la remplit.
- [ ] Le niveau visé dans chaque dimension de l'envergure.

## Rencontre avec l'enseignant

Lorsque vous êtes prêts et que tous les membres de l'équipe sont d'accord sur le projet, vous devez rencontrer l'enseignant pour soumettre votre projet. L'enseignant approuve ou demande un ajustement que vous devrez soumettre de nouveau. Il peut aussi rendre une cote provisoire de l'envergure, d'après les niveaux visés.

Le sujet doit être accepté au plus tard à la 2<sup>e</sup> semaine. La programmation ne commence qu'après son acceptation.
