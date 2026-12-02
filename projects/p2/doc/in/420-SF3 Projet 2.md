
<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

# 420-SF3 Projet 2

<a id="home"></a>
## Simulation physique par intégration temporelle

#### Table des matières
- [I. Introduction](#i-introduction)
- [II. Objectifs spécifiques du projet](#ii-objectifs-spécifiques-du-projet)
- [III. Le sujet](#iii-le-sujet)
- [IV. Spécifications fonctionnelles](#iv-spécifications-fonctionnelles)
- [V. Exigences de qualité](#v-exigences-de-qualité)
- [VI. Contraintes et livrables](#vi-contraintes-et-livrables)
- [VII. Évaluation](#vii-évaluation)
- [Annexe 1 - Références](#annexe-1-references)
- [Annexe 2 - Notes techniques](#annexe-2-notes-techniques)

## I. Introduction

Ce projet consiste à modéliser un phénomène physique, puis à le simuler en temps réel par intégration temporelle. La simulation prend place dans l'application Simulab, disponible dans `edustem` : votre équipe y ajoute le panneau de la simulation produite.

Ce projet est le deuxième du cours 420-SF3-RM et vaut pour 20 % de la note finale. Il constitue aussi la base de connaissances du deuxième examen.

L'objectif principal est de démontrer la maîtrise de toute la chaîne d'une simulation : le modèle physique, sa résolution numérique, son implémentation (vectorisée autant que possible) et sa présentation interactive.

Le projet est exigeant. La modélisation y pèse autant que le code, que ce soit pour les considérations scientifiques ou pour la qualité de la programmation. L'originalité du sujet et l'ambition de l'équipe sont récompensées par l'envergure du projet.

Finalement, l'apprentissage du moteur de simulation Simulab est un défi en soi : il faut comprendre son fonctionnement et ses réglages pour produire une simulation fluide, stable et en temps réel.

[↩️](#home)

## II. Objectifs spécifiques du projet

On divise les objectifs du projet en trois catégories : les objectifs fonctionnels, les objectifs de qualité et la démonstration de la compréhension. Les deux premières portent sur le logiciel remis. La troisième porte sur l'équipe : elle doit montrer qu'elle comprend ce qu'elle a modélisé, conçu et programmé.

### A. Objectifs fonctionnels

1. Le logiciel **simule** un phénomène physique, choisi par l'équipe et validé par l'enseignant ([section III](#iii-le-sujet)).
2. La simulation avance par **intégration temporelle** : l'état au temps $t + \Delta t$ se calcule à partir de l'état au temps $t$.
3. La simulation est présentée dans un **panneau de Simulab** : des paramètres d'entrée, une vue et des graphiques, décrits par les [spécifications fonctionnelles](#iv-spécifications-fonctionnelles).

### B. Objectifs de qualité

La note finale tient compte de la rigueur scientifique de la simulation et de la qualité du code, selon ces aspects :
- **justesse** du modèle physique et de sa résolution numérique,
- **séparation** stricte du modèle et de l'interface graphique,
- respect de l'infrastructure de **Simulab** et de ses constituants : `Simulation`, `QSimulationView`, `QSimulationPanel`, `step()`, `frozenState()`, etc.,
- **équilibre** des réglages par défaut : la simulation reste fluide, stable, en *temps réel*, avec une interface utilisateur qui reste réactive,
- utilisation juste de `NumPy` : `ndarray` et **vectorisation** de tous les calculs sur les objets simulés (lorsqu'il existe une solution vectorisée raisonnablement possible, une implémentation non vectorisée est pénalisée, sauf justification),
- utilisation juste des concepts de Qt :
  - widgets personnalisés, signaux et slots, widgets personnalisés par assemblage, ...
  - `QPainter` : dessins adaptés aux besoins et considérations de performance,
  - `PyQtGraph` : graphiques encapsulés, éléments mis à jour plutôt que recréés et considérations pour la performance,
- qualité de la programmation **orientée objet** et des **structures de données**,
- **qualité** générale du code : respect des conventions de codage, lisibilité, documentation, citation des sources.

### C. Démonstration de la compréhension

Un logiciel qui fonctionne ne suffit pas : l'équipe démontre qu'elle comprend ce qui s'y passe. On veut voir :
- un document de modélisation scientifique, produit en amont : le phénomène, ses hypothèses, ses équations et la méthode d'intégration retenue ;
- des documents de conception logicielle : une maquette du panneau et un diagramme UML du modèle (pas de l'interface utilisateur) ;
- une bonne compréhension du moteur Simulab :
  - par son interface de programmation : le contrat `Simulation`, la vue, le panneau et ce que chacun attend de l'autre ;
  - par son fonctionnement interne : la simulation tourne dans son propre fil, l'affichage reçoit des états figés (`frozenState()`), et le pas $\Delta t$ du problème et la [configuration du moteur](#configuration) (vitesse, tic, flux, livraison) se règlent indépendamment ; cette configuration fixe les cadences du calcul et de la livraison ;
- des choix justifiés : la méthode d'intégration et le pas $\Delta t$ (stabilité, précision), les réglages par défaut, le paramètre au choix de l'équipe ;
- une vérification du modèle : des cas dont le résultat est connu (cas limites, grandeurs conservées) confirment que la simulation est juste ;
- la capacité de chaque membre à expliquer et modifier n'importe quelle partie du code, selon les [mises en garde sur l'intelligence artificielle](./informations/mises_en_garde_ia.md).

[↩️](#home)

## III. Le sujet

### Choisir et faire valider le sujet

Chaque équipe propose le phénomène physique qu'elle simulera. Un sujet est accepté s'il remplit ces conditions :

| Condition d'acceptation | Ce qui est attendu |
| :--- | :--- |
| Pertinence | un phénomène de physique dont l'état évolue selon des équations différentielles, au niveau collégial |
| Physique acquise | des notions vues par les étudiants à ce moment du DEC, dans les cours de physique suivis ou en cours ; des extensions simples sont permises et attendues |
| Sujets exclus | les ondes, l'optique ondulatoire, l'oscillateur harmonique résolu, les probabilités comme fondement |
| Pas à pas | un état qui avance par un pas de temps ; une formule précalculée sert seulement à valider ou à comparer |
| Difficulté | plusieurs degrés de liberté ou plusieurs éléments en interaction ; lois, contraintes ou couplages non triviaux |
| Paramètres | au moins cinq [*paramètres d'entrée*](#parametres), dont trois du modèle qui changent réellement le comportement observé |
| Observabilité | la [vue](#vue) `QPainter`, avec des marqueurs liés à une grandeur physique, et les [graphiques](#graphiques-specifications) `PyQtGraph` permettent de voir ce que le modèle prédit |
| Taille | réalisable dans le temps alloué, selon la taille de l'équipe |
| Angle distinct | un phénomène déjà choisi par une autre équipe reste permis si les lois, les paramètres ou les observations diffèrent ; l'enseignant en juge à la validation |

Avant de proposer son sujet, l'équipe a déterminé :
- le phénomène et les éléments simulés
- les lois qui font évoluer l'état
- les paramètres d'entrée ainsi que leurs unités
- le dessin de la vue et les graphiques.

Elle sait décrire le noyau du modèle en cinq lignes. Chaque membre peut expliquer le projet sans les autres.

L'équipe doit rencontrer l'enseignant pour la validation et/ou l'ajustement du projet. Le sujet est accepté au plus tard à la 2<sup>e</sup> semaine. Avant cette rencontre, l'équipe remplit la [fiche de validation](../out/des/fiche_validation.md) selon son gabarit : le phénomène et ses éléments, les lois et le noyau du modèle, les *paramètres d'entrée*, les croquis de la vue et des graphiques, le respect des conditions d'acceptation et le niveau visé dans chaque dimension de l'[envergure](#lenvergure-du-projet). Le [guide de préparation d'un sujet ouvert](./guides/preparation_sujet_ouvert_simulation.md) détaille ce qu'il faut avoir établi (section [« Avant de proposer »](./guides/preparation_sujet_ouvert_simulation.md#avant-de-proposer)), ce qu'il faut remettre et le déroulement de la rencontre. La fiche reste dans la remise, à `doc/out/des/fiche_validation.md`, dans la version acceptée par l'enseignant.

> **Note** : L'enseignant présentera quelques suggestions de projets en classe.

### L'envergure du projet

Les sujets de simulation sont libres : ainsi, deux projets bien réalisés peuvent avoir une ambition très différente, des niveaux d'implémentation variés et une note finale différente. L'**envergure** évalue cette ambition, c'est-à-dire ce que le projet accomplit réellement, dimension par dimension. Les autres grilles d'évaluation mesurent la qualité d'exécution.

La feuille « Envergure » du [classeur des grilles d'évaluation](../out/final/grilles_evaluation.xlsx) donne les repères de chaque niveau et la pondération de chaque dimension. C'est elle qu'on consulte pour déclarer les niveaux visés dans la fiche de validation. Au bas, les simulations fournies avec le projet sont cotées en exemple.

| Règle | Application |
| :--- | :--- |
| Sept dimensions | D1 le modèle physique ; D2 la résolution numérique ; D3 l'interaction ; D4 les *paramètres d'entrée* ; D5 la rétroaction visuelle ; D6 les graphiques de sortie ; D7 l'originalité <br> <br> Chacune est cotée de $0$ à $3$, selon ses repères de niveau, et pèse selon sa pondération |
| Seul le réalisé compte | la cote se fixe sur le logiciel remis et le document de modélisation ; un niveau visé n'est reconnu que s'il fonctionne dans le logiciel remis, avec ses réglages par défaut, et s'il est expliqué dans le document de modélisation |
| Choisir ses forces | le résultat entier ne demande pas d'exceller partout : l'équipe peut viser haut dans quelques dimensions et rester modeste ailleurs |
| L'ambition croît avec l'équipe | plus l'équipe est nombreuse, plus l'ambition attendue pour le résultat entier est grande ; la feuille « Envergure » en tient compte par un seuil propre à la taille de l'équipe |
| Cote provisoire | à la validation du sujet, l'équipe déclare son niveau visé dans chaque dimension ; l'enseignant peut alors rendre une cote provisoire, notée dans la fiche |

[↩️](#home)

## IV. Spécifications fonctionnelles

Les spécifications fonctionnelles décrivent ce que fait le logiciel du point de vue de l'utilisateur : ce qu'il règle, ce qu'il déclenche et ce qu'il observe. Elles ne disent pas comment le programmer mais plutôt à quoi s'attendre du logiciel par son comportement.

<a id="panneau"></a>
### Le panneau

Le panneau de l'équipe occupe un onglet de Simulab. La simulation y avance pas à pas, en temps réel, conformément au document de modélisation. Le panneau de contrôle de Simulab la lance, la suspend et la réinitialise. Le panneau de l'équipe réunit :
- les intrants :
  - les *paramètres d'entrée*, au moins cinq : trois du modèle, un de l'affichage, un au choix,
  - les valeurs initiales de l'état, s'il y a lieu.
- les extrants :
  - la vue de la simulation,
  - les graphiques, au moins deux,
  - les valeurs numériques utiles à l'observation, s'il y a lieu.
- les actions :
  - tout changement d'un intrant s'applique à la simulation, avec ou sans réinitialisation selon le paramètre,
  - la commande *Rétablir les valeurs par défaut* de Simulab rétablit les *paramètres d'entrée* ; le panneau les affiche aussitôt dans ses widgets, par `showParameters`,
  - le bouton « Détails… » de Simulab affiche la description du phénomène et de ses paramètres, écrite par l'équipe ; le panneau en fournit le texte, par `description`.

Le panneau n'ajoute aucun bouton pour ces deux dernières actions : Simulab les fournit.

L'étape [« Un panneau de Simulab »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-11) (`edustem/pyside6/simulab/explainer/explainer.html`) de la page Simulab montre comment construire le panneau et l'ajouter à Simulab. Le guide de [maquettage](./guides/maquettage_interface_graphique.md) aide à en planifier la disposition.

<a id="parametres"></a>
### Les paramètres d'entrée

Un *paramètre d'entrée* est un réglage que l'utilisateur change et qui modifie ce qu'il observe. Le panneau en offre au moins cinq, de trois sortes.

| Sorte | Nombre minimal | Ce qu'il règle |
| :--- | :---: | :--- |
| Paramètre du modèle | $3$ | une grandeur du phénomène, qui change le comportement observé : une constante physique, une condition initiale, un coefficient, un nombre d'éléments |
| Paramètre de l'affichage | $1$ | ce que la vue montre du phénomène : les vecteurs ou la trace, l'échelle des vecteurs, la grandeur qui colore la vue |
| Paramètre au choix | $1$ | un paramètre du modèle ou de l'affichage, choisi par l'équipe ; ce choix est justifié dans le rapport |

Ce nombre est un minimum : l'équipe peut en ajouter autant qu'elle le désire. Un réglage cosmétique (couleur, épaisseur d'un trait) ne compte pas comme paramètre d'entrée. Le pas de temps et la configuration du moteur ne comptent pas non plus parmi les cinq.

Chaque *paramètre d'entrée* se présente avec ces composants. Un paramètre qui n'est pas une grandeur, comme une case à cocher de l'affichage, n'a ni symbole, ni unité, ni bornes.

| Composant | Description |
| :--- | :--- |
| Nom et symbole | identiques à ceux du document de modélisation |
| Unité | SI, affichée avec la valeur |
| Bornes | valeurs minimale et maximale, justifiées dans le document de modélisation |
| Valeur par défaut | rétablie par la commande *Rétablir les valeurs par défaut* de Simulab ; la réinitialisation, elle, garde les valeurs actuelles |
| Info-bulle | une seule, écrite par la fonction `panelToolTip` de Simulab : le nom, une phrase sommaire, puis les bornes, l'unité et la valeur par défaut, lues du widget ; une description détaillée s'y ajoute au besoin |
| Application | avec ou sans réinitialisation de la simulation, selon le paramètre |

L'étape [« Régler en marche »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-6) (`edustem/pyside6/simulab/explainer/explainer.html`) de la page Simulab montre comment appliquer un changement de paramètre pendant la marche, avec ou sans réinitialisation.

<a id="vue"></a>
### La vue de la simulation

La vue, dessinée avec `QPainter`, montre en temps réel l'état de chaque instantané reçu. Le dessin s'adapte à la taille du widget et garde l'échelle et les proportions du phénomène. Des marqueurs (vecteurs, trajectoire, couleur) rendent visible une grandeur physique.

L'étape [« Dessiner l'état »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-5) (`edustem/pyside6/simulab/explainer/explainer.html`) de la page Simulab montre comment dessiner l'état reçu à l'échelle du widget.

<a id="graphiques-specifications"></a>
### Les graphiques de données

Au moins deux graphiques, produits avec `PyQtGraph`, tracent des grandeurs qui éclairent le phénomène : une énergie et sa dérive, une position selon le temps, un portrait de phase. Chacun a un titre, des axes avec leurs unités et une légende. Après une réinitialisation, ils repartent de l'état initial.

L'étape [« Tracer une courbe »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-7) (`edustem/pyside6/simulab/explainer/explainer.html`) de la page Simulab montre comment tracer une grandeur au fil de la simulation.

[↩️](#home)

## V. Exigences de qualité

Les exigences de qualité fixent à quel point le logiciel doit bien faire ce qu'il fait. Chaque qualité a son critère vérifiable. L'évaluation se fera avec les réglages par défaut du panneau de simulation. Le [pas de temps et la configuration du moteur](#configuration) décident du temps réel et de la fluidité.

| Qualité | Critère vérifiable |
| :--- | :--- |
| Temps réel | la vitesse $\times 1$ est tenue sans retard : la vitesse effective, lue dans le panneau de contrôle de Simulab, reste à $1$ |
| Fluidité | l'animation de la vue est fluide, sans saccade visible |
| Réactivité | l'interface répond aux réglages et aux boutons pendant la marche |
| Stabilité | la simulation ne diverge pas ; une grandeur conservée par le modèle, s'il y en a une, reste stable |
| Robustesse | le logiciel ne plante pas dans des conditions normales d'utilisation, ni lors de valeurs extrêmes permises des paramètres ; aucune saisie ne mène à une erreur ; les cas limites du modèle sont traités (division par zéro, valeurs non finies) |
| Cohérence | après une réinitialisation, la vue et les graphiques repartent de l'état initial |

[↩️](#home)

## VI. Contraintes et livrables

### A. Contraintes techniques

Les contraintes techniques fixent comment le logiciel doit être construit. Elles complètent les spécifications fonctionnelles, qui disent ce que le logiciel fait. Les technologies utilisées sont entièrement celles du projet 1. Le langage et les bibliothèques permis sont `Python`, `NumPy`, `PySide6`, `PyQtGraph` et `edustem` ; toute autre bibliothèque est interdite. L'infrastructure de Simulab doit être respectée et utilisée en conséquence.

#### Le modèle et le contrat `Simulation`

Le modèle est une classe qui dérive de `Simulation`, fournie par `edustem`. Le moteur de Simulab l'exécute dans un fil secondaire. Il l'avance pas à pas et livre ses instantanés à l'interface. Le contrat de `Simulation` impose quatre membres abstraits. Deux autres, `finished` et `engineConfig()`, se redéfinissent au besoin. Le constructeur de la simulation appelle d'abord `super().__init__(parameters)` : la base retient ainsi les paramètres, que rend `parameters()`.

| Membre | Rôle |
| :--- | :--- |
| `dt` | le pas de temps simulé, en secondes |
| `step()` | avance l'état de `dt` par la méthode d'intégration retenue |
| `reset()` | remet l'état à son point de départ |
| `finished` | vrai quand la simulation a atteint sa fin, s'il y en a une ; faux par défaut |
| `frozenState()` | rend une copie immuable de l'état, lue par l'interface |
| `engineConfig()` | propose la vitesse et le tic par défaut du moteur ; par défaut, un pas par tic, au plus vite |

Le modèle obéit à ces règles :
- il fait avancer l'état par intégration temporelle, selon une méthode choisie et justifiée ;
- son état figé est immuable ;
- il reste séparé de l'interface : encore une fois, il ne contient aucune importation de Qt ;
- il utilise `NumPy` pour sa représentation interne, là où c'est pertinent ;
- la vectorisation avec `NumPy` est la règle, partout où c'est possible et raisonnable pour le niveau du cours : toute boucle `for` sur les objets simulés est justifiée, et l'utilisation inappropriée de boucles `for` sera pénalisée.

La page Simulab présente ce contrat à l'étape [« Écrire la simulation et son test »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-2) (`edustem/pyside6/simulab/explainer/explainer.html`), comme le guide `learning_simulab.py`. La documentation d'`edustem` en donne la référence complète : le [contrat `Simulation`](../../../../edustem/docs/simulation.html) (`edustem/docs/simulation.html`). Pour les paramètres et l'état figé, l'[annexe 2](#note-parametres-etat) résume les règles sur les classes `PendulumParameters` et `PendulumState` du pendule (`model/pendulum/pendulum.py`). Les rubriques « Les paramètres » et « L'état figé » de ce contrat en sont la référence. Le rappel sur les [`dataclass`](./rappels/info_dataclass.md) présente le décorateur en général, hors de Simulab.

#### Les classes attendues

Le modèle compte au minimum la simulation, ses paramètres d'entrée, son état figé et les classes qui portent sa physique. L'interface compte la vue et le panneau. `<Nom>` est le nom thématique choisi par l'équipe pour représenter sa simulation. Le tableau donne les classes dans l'ordre où la [démarche](#demarche) les demande, avec l'étape correspondante. La troisième colonne donne, à titre de référence, leur équivalent dans l'exemple des balles, sous la forme `module.Classe.méthode` ; ses modules sont dans le dossier `edustem/pyside6/simulab/examples/bouncing_balls/`. Le pendule à un ou deux nœuds (`model/pendulum/`, `gui/pendulum/`) montre aussi chacune de ces classes, et l'organisation attendue.

| Classe | Hérite de ou décorée par | À redéfinir, avec sa référence dans les balles | Étape |
| :--- | :--- | :--- | :---: |
| les classes de la physique : éléments simulés, lois d'évolution, contraintes, intégrateur, selon le sujet | aucune base imposée ; `@dataclass` au besoin | aucun équivalent : la physique des balles tient dans `bouncing_balls.BouncingBalls.step` | 5 |
| `<Nom>Parameters`, les *paramètres d'entrée* du modèle ([annexe 2](#note-parametres-etat)) | `@dataclass(frozen=True)` | `bouncing_balls.BouncingBallsParameters` | 5 |
| `<Nom>History`, facultative : l'historique borné que lisent les graphiques | `@dataclass(frozen=True)` | aucun équivalent : les balles n'ont pas de graphique ; voir `pendulum.PendulumHistory` du pendule | 5 ou 8 |
| `<Nom>State`, l'état figé, que le moteur emballe dans ses instantanés (`Snapshot`) ([annexe 2](#note-parametres-etat)) | `@dataclass(frozen=True)` ; ses tableaux sont des copies en lecture seule (`frozenCopy`) | `bouncing_balls.BouncingBallsState` | 5 |
| `<Nom>`, la simulation | `Simulation[<Nom>State, <Nom>Parameters]` | `bouncing_balls.BouncingBalls.dt`, `.reset`, `.step`, `.frozenState` ; au besoin `.engineConfig`, la vitesse et le tic par défaut | 5 |
| `Q<Nom>View`, la vue, qui dessine avec `QPainter` ; elle ne calcule aucune physique : elle lit l'état figé | `QSimulationView[<Nom>State]` | `q_bouncing_balls_view.QBouncingBallsView.paintState` | 6, dessin à 7 |
| `Q<Nom>Panel`, le panneau ; une ligne dans `__main__.py` l'ajoute à Simulab | `QSimulationPanel[<Nom>]` | `q_bouncing_balls_panel.QBouncingBallsPanel.shortTitle`, `.longTitle`, `.summary`, `.description`, `.view`, `.updateSettings`, `.showParameters`, `.exportStateTable`, `.exportPlotTables`, `.exportImages` | 6, complété à 8 |

Chaque redéfinition porte `@override`, selon la [norme de codage](./informations/norme_de_codage.md). Le diagramme UML ne montre que les classes du modèle : la vue et le panneau n'y figurent pas. La page Simulab montre ces classes et leurs relations dans [« Le moteur en UML »](../../../../edustem/pyside6/simulab/explainer/explainer.html#uml) (`edustem/pyside6/simulab/explainer/explainer.html`). La documentation d'`edustem` décrit [`QSimulationView`](../../../../edustem/docs/qsimulationview.html) (`edustem/docs/qsimulationview.html`) et [`QSimulationPanel`](../../../../edustem/docs/qsimulationpanel.html) (`edustem/docs/qsimulationpanel.html`).

#### Les graphiques

**Aucun graphique n'affiche plus de 1000 points de données.** L'historique est donc borné : tampon circulaire, fenêtre glissante ou sous-échantillonnage. Les graphiques reçoivent des `ndarray`. Leurs éléments sont créés une fois, puis mis à jour par `setData`.

<a id="configuration"></a>
#### Le pas de temps et la configuration du moteur

Le pas de temps $\Delta t$ appartient au problème : la simulation le fixe par `dt`. Le moteur a ses propres réglages, la *configuration du moteur* (`EngineConfig`) : la vitesse, le tic, le flux et la livraison. Le tic et la livraison fixent les *cadences* du moteur : le nombre de tics et de livraisons par seconde. Le panneau de contrôle de Simulab permet de les changer en marche.

Votre simulation propose la vitesse et le tic par défaut, par `engineConfig()`. Le flux et la livraison gardent le défaut du moteur : votre équipe vérifie, par une mesure de charge, que ce défaut convient à sa simulation. On s'attend à un bel équilibre : au démarrage, la simulation est stable, fluide et tenue en temps réel, et l'interface reste réactive.

| Réglage | Ce qu'il règle | Défaut fixé par | Critère d'une bonne valeur par défaut |
| :--- | :--- | :--- | :--- |
| Pas de temps $\Delta t$ | le temps simulé par pas | la simulation, `dt` | stable et assez précis pour la méthode d'intégration retenue |
| Vitesse | les secondes simulées par seconde réelle | la simulation, `engineConfig()` | $1$ : le temps réel, tenu sans retard |
| Tic | la période des tics de calcul ; chaque tic calcule les pas dus au temps écoulé | la simulation, `engineConfig()` | assez de pas par seconde pour la vitesse visée, sans saturer le fil du moteur |
| Flux | la façon dont l'interface obtient ses instantanés | le moteur | défaut gardé ; la charge mesurée confirme qu'il convient aux graphiques |
| Livraison | la période qui sépare deux instantanés livrés | le moteur | défaut gardé ; la charge mesurée confirme qu'il convient à la vue |

Le document de modélisation justifie le pas, la vitesse et le tic, dans sa section « IV. La résolution numérique ». Le rapport donne la charge et la vitesse effective mesurées, et dit si le défaut du flux et de la livraison convient.

La page Simulab fait sentir l'effet de chaque réglage sur les cadences dans [« Sentir les cadences »](../../../../edustem/pyside6/simulab/explainer/explainer.html#cadences) (`edustem/pyside6/simulab/explainer/explainer.html`), un laboratoire interactif. Elle montre comment la simulation propose sa configuration à l'étape [« Configurer le moteur »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-10) (`edustem/pyside6/simulab/explainer/explainer.html`).

#### Les règles de réalisation

- Le code suit la [norme de codage](./informations/norme_de_codage.md) : la norme Qt pour les classes dérivées de Qt et pour tout ce qui dépend de Simulab, le modèle compris (la simulation, son état figé, ses paramètres et leurs aides dédiées) ; PEP 8 pour le reste. La [section 3.4](./informations/norme_de_codage.md#34-bibliothèque-simulab) de la norme en précise la portée.
- L'interface est conçue en code, avec des *layouts* adaptatifs.
- Les composants communiquent par signaux et slots.

### B. Contraintes de gestion de projet

Le projet se fait en équipe de trois à cinq étudiants. La [programmation en binôme](./informations/programmation_binome.md) reste au premier plan : une équipe de trois ou de cinq forme un trio. Les permutations sont fréquentes. Les [mises en garde sur l'intelligence artificielle](./informations/mises_en_garde_ia.md) disent ce qui est permis et ce que chaque membre doit pouvoir expliquer.

<a id="demarche"></a>
#### Démarche de développement suggérée

Les étapes sont celles du projet 1, précédées de la validation du sujet. Elles suivent l'[approche recommandée de la page Simulab](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche) (`edustem/pyside6/simulab/explainer/explainer.html`), dont chaque lien de la liste montre une étape. Il est conseillé de suivre cette démarche et de développer les aspects l'un à la fois. Le logiciel grandit par versions qui tournent toujours : le modèle seul, puis un panneau minimal dans Simulab, qui grandit ensuite une fonction à la fois. Chaque étape se vérifie avant de passer à la suivante. Quand une étape l'exige, on revient en arrière plutôt que de contourner le problème.

La [feuille de route du projet](./feuille_de_route.md) donne cette démarche sur une page. Pour chaque semaine, elle montre les étapes, ce que chacune produit, ce qu'il faut lire et ce qu'il faut ouvrir dans la page Simulab. Elle sert de point d'entrée : gardez-la ouverte du début à la fin.

1. Préparer la proposition
   - former l'équipe ;
   - trouver un sujet qui intéresse tous les membres de l'équipe ;
   - vérifier qu'il respecte les [conditions d'acceptation](#choisir-et-faire-valider-le-sujet), puis déterminer ses lois, ses *paramètres d'entrée* et le niveau visé de l'[envergure](#lenvergure-du-projet), d'après les repères de la feuille « Envergure » du [classeur des grilles d'évaluation](../out/final/grilles_evaluation.xlsx) ;
   - remplir la [fiche de validation](../out/des/fiche_validation.md), selon le [guide de préparation](./guides/preparation_sujet_ouvert_simulation.md) ;
   - avant le prochain cours, revoir sérieusement la physique du sujet : les lois, les unités, les ordres de grandeur.
2. Faire adopter le sujet
   - le présenter à l'enseignant et l'ajuster jusqu'à son adoption ([« Définir le sujet »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-1) (`edustem/pyside6/simulab/explainer/explainer.html`)).
3. Modéliser
   - écrire les équations, choisir la méthode d'intégration et une grandeur de contrôle ;
   - commencer le [document de modélisation](#modelisation), selon son [guide](./guides/document_modelisation_scientifique.md).
4. Concevoir
   - dessiner le [diagramme UML](./guides/diagramme_classes_uml.md) du modèle et la [maquette](./guides/maquettage_interface_graphique.md) du panneau ;
   - conserver ces versions initiales : le rapport les compare au logiciel remis.
5. Réaliser le modèle seul, sans fenêtre
   - écrire la simulation et son état figé, en commençant par le cas le plus simple ([« Écrire la simulation et son test »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-2) (`edustem/pyside6/simulab/explainer/explainer.html`)) ;
   - tester un pas contre un calcul connu, puis suivre la grandeur de contrôle dans une boucle sans Qt ([« La faire tourner »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-3) (`edustem/pyside6/simulab/explainer/explainer.html`)) ;
   - vectoriser avec `NumPy` une fois le cas simple juste, puis refaire les tests.
6. Un panneau minimal dans Simulab
   - dériver le panneau de `QSimulationPanel` et la vue de `QSimulationView`, une vue qui ne dessine encore rien ; ajouter le panneau dans `__main__.py` : la simulation tourne déjà dans Simulab ([« Un panneau de Simulab »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-11) (`edustem/pyside6/simulab/explainer/explainer.html`)) ;
   - la page Simulab passe d'abord par une fenêtre qui réunit le moteur, le panneau de contrôle et la vue ([« Une fenêtre et le panneau »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-4) (`edustem/pyside6/simulab/explainer/explainer.html`)). Ici, aucune fenêtre : Simulab fournit le moteur et son contrôle.
7. Dessiner l'état
   - écrire le dessin de la vue, sans marqueur ([« Dessiner l'état »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-5) (`edustem/pyside6/simulab/explainer/explainer.html`)).
8. Enrichir, une fonction à la fois
   - ajouter les *paramètres d'entrée* et l'affichage des paramètres rétablis, `showParameters` ([« Régler en marche »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-6) (`edustem/pyside6/simulab/explainer/explainer.html`)), les marqueurs de la vue et les graphiques bornés à 1000 points ([« Tracer une courbe »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-7) (`edustem/pyside6/simulab/explainer/explainer.html`)). Le code que la page écrit dans la fenêtre va ici dans le panneau ;
   - revenir au modèle quand une fonction l'exige, avec ses tests et ses documents.
9. Vérifier et ajuster
   - traiter les erreurs et les cas limites ([« Les erreurs et l'arrêt »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-8) (`edustem/pyside6/simulab/explainer/explainer.html`)), puis vérifier le modèle par la grandeur de contrôle ([« Vérifier le modèle »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-9) (`edustem/pyside6/simulab/explainer/explainer.html`)) ;
   - choisir la vitesse et le tic par défaut d'après la charge et la vitesse effective, et vérifier que le défaut du flux et de la livraison convient ([« Configurer le moteur »](../../../../edustem/pyside6/simulab/explainer/explainer.html#approche-etape-10) (`edustem/pyside6/simulab/explainer/explainer.html`)), puis reprendre les [exigences de qualité](#v-exigences-de-qualité) avec ces réglages.
10. Finaliser les documents
    - compléter le document de modélisation, les versions finales du diagramme et de la maquette, et le `readme.md`.
11. Livrer
    - vérifier les [fichiers de la remise](#les-fichiers-de-la-remise) et rédiger le [rapport final](../out/final/rapport_final.md) ;
    - relire chaque grille du [classeur des grilles d'évaluation](../out/final/grilles_evaluation.xlsx) comme une liste de contrôle, avec les feuilles « Bonis » et « Pénalités », puis y déclarer l'apport de chaque membre (feuille « Identification »).

Le tableau suivant donne les étapes qui devraient idéalement être terminées à la fin de chaque semaine :

| Semaine | Étapes terminées |
| :--- | :--- |
| 1 | aucune : la présentation du projet occupe le cours ; l'étape 1 se fait avant le cours de la semaine 2 |
| 2 | 1 à 4 : le sujet est adopté, le modèle écrit en version de travail, la conception initiale dessinée |
| 3 | 5 et 6 : le modèle seul, testé, tourne dans un panneau minimal de Simulab |
| 4 | 7 et 8 : la vue dessine l'état, le panneau complet tourne dans Simulab |
| 5 | 9 à 11 : le logiciel est vérifié, les documents finalisés, le projet livré |

### C. Livrables

L'équipe remet le code de sa simulation et six documents.

| Livrable | Emplacement | Contenu |
| :--- | :--- | :--- |
| Code | `model/<nom>/`, `gui/<nom>/`, `__main__.py`, `readme.md` | la simulation, sa vue, son panneau et son ajout à Simulab |
| Fiche de validation | `doc/out/des/fiche_validation.md` | le sujet proposé et les niveaux visés de l'envergure, selon le gabarit fourni ([section III](#choisir-et-faire-valider-le-sujet)) |
| Modélisation | `doc/out/mod/phys_<nom>.md` | la [référence scientifique](#modelisation) de la simulation |
| Diagrammes UML | `doc/out/des/uml_modele.md` | le modèle seulement, version initiale et version finale |
| Maquettes | `doc/out/des/maquettes.md` | le panneau seulement, version initiale et version finale |
| Rapport final | `doc/out/final/rapport_final.md` | réponses aux questions du rapport |
| Apport des membres | `doc/out/final/grilles_evaluation.xlsx` | la feuille « Identification » du classeur, remplie en équipe : le projet, les membres et l'apport de chacun |

<a id="modelisation"></a>
#### Le document de modélisation

Le document `doc/out/mod/phys_<nom>.md` est la référence scientifique de la simulation. Il se lit seul. Il suit le plan du guide du [document de modélisation scientifique](./guides/document_modelisation_scientifique.md), qui explique comment rédiger chaque section, avec le contenu propre au projet. Les graphiques n'y sont pas exigés. Les équations, écrites proprement en LaTeX, y sont **obligatoires**.

| Section | Contenu attendu |
| :--- | :--- |
| I. Le problème | le phénomène, ce qu'on cherche à observer, le système et son état ; le tableau de notation : symboles, grandeurs et unités |
| II. Les hypothèses | les simplifications retenues, leur justification, ce qu'elles excluent et leur domaine de validité |
| III. Le modèle | les lois, chacune avec son origine et sa justification, puis les équations d'évolution de l'état |
| IV. La résolution numérique | la méthode retenue, le calcul d'un pas écrit pour ce problème, sa stabilité ; les compromis : pas de temps, précision, coût du calcul, temps réel ; les valeurs par défaut du pas, de la vitesse et du tic |
| V. Les paramètres et les grandeurs observées | les *paramètres d'entrée* : symbole, unité, bornes, valeur par défaut, effet ; ce que montrent la vue, chaque graphique et chaque valeur affichée |
| VI. La vérification et la validation | les témoins du calcul, dont la grandeur de contrôle ; la comparaison au phénomène réel |
| VII. Conclusion | ce que le modèle explique, ses limites |
| Références | toutes les sources, usages de l'intelligence artificielle compris, selon les [mises en garde](./informations/mises_en_garde_ia.md) |

#### Les documents de conception

Avant de programmer, l'équipe produit le diagramme de classes UML du modèle et la maquette du panneau. Ces documents évoluent ensuite ; leur version initiale est conservée. Les guides [diagramme de classes UML](./guides/diagramme_classes_uml.md) et [maquettage](./guides/maquettage_interface_graphique.md) expliquent comment les produire. Le diagramme montre au moins les [classes attendues](#les-classes-attendues) du modèle.

#### Le rapport final et l'apport des membres

Le rapport suit le gabarit fourni ([`doc/out/final/rapport_final.md`](../out/final/rapport_final.md)), comme au projet 1 : respect des exigences, discussions techniques (conception et modélisation, *paramètre d'entrée* au choix, intégration numérique, configuration du moteur et validation du modèle, vectorisation du calcul, structures de données, programmation orientée objet, interprétation du mandat), points bonis, s'il y a lieu, et évaluation individuelle.

L'apport des membres remplace l'autoévaluation d'équipe du projet 1. Il se déclare dans la feuille « Identification » du [classeur des grilles d'évaluation](../out/final/grilles_evaluation.xlsx). L'équipe y inscrit le projet et ses membres dès sa formation. À la remise, elle y répartit par consensus l'apport de chacun : la participation, la réalisation et l'impact. Chaque colonne totalise 100 %. Cette feuille est **obligatoire** : elle module la note de chaque membre ([section VII](#vii-évaluation)).

#### Les fichiers de la remise

```
projects/p2/
│
├── __main__.py                          À MODIFIER : deux lignes, l'importation et l'ajout de votre panneau
├── readme.md                            À MODIFIER : présentation, technologies, lancement, auteurs
│
├── model/<nom>/
│   ├── __init__.py                      À CRÉER
│   ├── <nom>.py                         À CRÉER : la simulation, son état figé et ses paramètres, sans Qt
│   └── tests/                           OPTIONNEL : les tests du modèle
│
├── gui/<nom>/
│   ├── __init__.py                      À CRÉER
│   ├── q_<nom>_view.py                  À CRÉER : la vue QPainter
│   ├── q_<nom>_panel.py                 À CRÉER : le panneau
│   └── tests/                           OPTIONNEL : les tests du panneau
│
└── doc/out/
    ├── assets/*.png                     À CRÉER : images des maquettes et des diagrammes UML
    ├── mod/phys_<nom>.md                À CRÉER : le document de modélisation
    ├── des/
    │   ├── fiche_validation.md          À MODIFIER : la fiche de validation du sujet
    │   ├── maquettes.md                 À MODIFIER : les maquettes du panneau
    │   └── uml_modele.md                À MODIFIER : les diagrammes UML du modèle
    └── final/
        ├── rapport_final.md             À MODIFIER : rapport final
        ├── grilles_evaluation.xlsx      À MODIFIER : feuille « Identification », le projet, les membres et leur apport
        └── commentaires_et_coquilles.md OPTIONNEL : commentaires sur le projet
```

Aucun autre fichier fourni ne doit être modifié, notamment l'exemple du pendule, le contenu de `doc/in/` et celui de `edustem/`. Le document [structure_projet](./informations/structure_projet.md) présente la structure complète.

[↩️](#home)

## VII. Évaluation

Le projet est noté avec le [classeur des grilles d'évaluation](../out/final/grilles_evaluation.xlsx). C'est lui qui fait foi : ses feuilles donnent les critères, les pondérations, les règles de calcul et les montants. Il compte douze feuilles :

1. **Identification** : le projet, les membres et l'apport de chacun, remplis par l'équipe.
2. **Spécifications** : ce que fait le logiciel, vu de l'utilisateur ([section IV](#iv-spécifications-fonctionnelles)).
3. **Qualité** : à quel point il le fait bien ([section V](#v-exigences-de-qualité)).
4. **Contraintes** : le respect des contraintes techniques et la qualité du code ([section VI.A](#a-contraintes-techniques)).
5. **Modélisation** : le document de modélisation ([section VI.C](#modelisation)).
6. **Conception** : le diagramme UML du modèle et la maquette du panneau.
7. **Rapport** : le rapport final, une partie d'équipe et une partie individuelle.
8. **Validation** : la fiche de validation et la remise.
9. **Envergure** : l'ambition réalisée, avec les simulations fournies cotées en exemple ([section III](#lenvergure-du-projet)).
10. **Bonis** : les points bonis offerts et ce que chacun doit démontrer.
11. **Pénalités** : les manquements graves (démarrage, remise non fonctionnelle, retard, langue, sujet non validé, IA) et leurs montants.
12. **Synthèse** : le poids de chaque grille et le calcul de la note de l'équipe et de chaque membre.

**Comprendre l'évaluation, c'est comprendre ce classeur.** Lisez chaque feuille, avec ses notes : une cellule marquée d'un triangle rouge porte une note, qui s'affiche au survol. Les notes expliquent le calcul de l'envergure, les conditions des points bonis et l'application des pénalités. Ouvrez le classeur à trois moments : à la formation de l'équipe (« Identification »), avant la validation du sujet (« Envergure ») et avant la remise, comme liste de contrôle (toutes les grilles, « Bonis » et « Pénalités »).

[↩️](#home)

## Annexes

<a id="annexe-1-references"></a>
### Annexe 1 - Références

- Démarche (dossier `doc/in/`) :
    - [feuille de route du projet](./feuille_de_route.md) : les étapes sur une page
- Page interactive Simulab (à ouvrir dans un navigateur) :
    - [Simulab](../../../../edustem/pyside6/simulab/explainer/explainer.html#accueil) (`edustem/pyside6/simulab/explainer/explainer.html`) : la prise en main et le comportement du moteur de simulation
- Guides interactifs (fichiers à la racine `sf3/`, voir le [`readme.md`](../../readme.md) du projet) :
    - `learning_simulab.py` : le moteur de simulation et Simulab
    - `learning_qpainter.py` : le dessin avec `QPainter`
    - `learning_pyqtgraph.py` : les graphiques avec PyQtGraph
- Documentation d'`edustem` (à ouvrir dans un navigateur) :
    - [vue d'ensemble de Simulab](../../../../edustem/docs/simulation_overview.html) (`edustem/docs/simulation_overview.html`)
    - [contrat `Simulation`](../../../../edustem/docs/simulation_contract.html) (`edustem/docs/simulation_contract.html`)
    - [`QSimulationView`](../../../../edustem/docs/qsimulationview.html) (`edustem/docs/qsimulationview.html`)
    - [`QSimulationPanel`](../../../../edustem/docs/qsimulationpanel.html) (`edustem/docs/qsimulationpanel.html`)
- Exemple complet (dossiers `model/pendulum/` et `gui/pendulum/`) :
    - le pendule à un ou deux nœuds : simulation, vue, panneau et tests
- Guides de production (dossier `doc/in/guides/`) :
    - [préparation du sujet](./guides/preparation_sujet_ouvert_simulation.md), [document de modélisation scientifique](./guides/document_modelisation_scientifique.md), [maquettage](./guides/maquettage_interface_graphique.md), [diagramme de classes UML](./guides/diagramme_classes_uml.md)
- Rappels (dossier `doc/in/rappels/`) :
    - [`dataclass`](./rappels/info_dataclass.md), [méthodes d'intégration temporelle](./rappels/phys_integration_temporelle.md)
- Informations générales (dossier `doc/in/informations/`) :
    - [structure du projet](./informations/structure_projet.md), [norme de codage](./informations/norme_de_codage.md), [programmation en binôme](./informations/programmation_binome.md), [intelligence artificielle](./informations/mises_en_garde_ia.md)
- Documentation officielle (en ligne) :
    - [Python](https://docs.python.org/3/), [PySide6](https://doc.qt.io/qtforpython/), [PyQtGraph](https://pyqtgraph.readthedocs.io/en/latest/), [NumPy](https://numpy.org/doc/)

[↩️](#home)

<a id="annexe-2-notes-techniques"></a>
### Annexe 2 - Notes techniques

Ce résumé suit l'exemple fourni du pendule (`model/pendulum/`, `gui/pendulum/`). Le code du pendule et la [documentation d'`edustem`](../../../../edustem/docs/simulation_overview.html) (`edustem/docs/simulation_overview.html`) donnent le détail.

#### Les étapes

| Étape de la [démarche](#demarche) | Ce qu'on écrit | Intention |
| :---: | :--- | :--- |
| 5 | les paramètres, l'état figé, puis la simulation et son test | une physique juste et vérifiée, avant toute fenêtre |
| 6 | une vue vide et un panneau minimal, ajouté par une ligne dans `__main__.py` | voir la simulation tourner dans Simulab au plus tôt |
| 7 | le dessin de la vue | montrer l'état, sans rien calculer |
| 8 | les réglages, les marqueurs et les graphiques | enrichir une fonction à la fois, sur une base qui marche |

<a id="note-parametres-etat"></a>
#### Les paramètres et l'état figé

La simulation tourne dans le fil du moteur, et la vue dessine dans celui de l'interface. Les deux classes qu'elles échangent sont donc immuables, `@dataclass(frozen=True)` : un fil les lit sans que l'autre les change. Extrait de `model/pendulum/pendulum.py` :

```python
@dataclass(frozen=True)
class PendulumParameters:
    """Les paramètres du pendule, que rend la méthode ``parameters`` de `Pendulum`. Unités du SI, angles en radians."""

    MaxGravity: ClassVar[float] = 30.0
    """La plus forte gravité, en mètres par seconde carrée."""

    nodeCount: int = field(default=2, metadata={"reset": True})
    """Le nombre de masses N, 1 ou 2. Le changer réinitialise la simulation."""
    # ... initialAngles and masses, also marked "reset"
    gravity: float = 9.81
    """L'accélération de la pesanteur g, en mètres par seconde carrée, de 0 à `MaxGravity`. En direct."""

    def __post_init__(self) -> None:
        if self.nodeCount not in (1, 2):
            raise ValueError(f"nodeCount must be 1 or 2, got {self.nodeCount!r}")
        if not 0.0 <= self.gravity <= self.MaxGravity:
            raise ValueError(f"gravity must be between 0 and {self.MaxGravity} m/s², got {self.gravity!r}")


@dataclass(frozen=True)
class PendulumState:
    """L'état figé du pendule, que rend la méthode ``frozenState`` de `Pendulum`."""

    position: np.ndarray
    """La position de chaque masse, en mètres, depuis le pivot, de forme (N, 2)."""
    velocity: np.ndarray
    """La vitesse de chaque masse, en mètres par seconde, de forme (N, 2)."""
    # ... the masses and the forces on each mass
    kinetic: float
    """L'énergie cinétique, en joules."""
    potential: float
    """L'énergie potentielle, en joules, nulle quand le pendule pend au repos."""
    history: PendulumHistory
    """Les derniers pas : la position de la dernière masse, les énergies et les tensions."""

    @property
    def energy(self) -> float:
        """L'énergie mécanique, cinétique et potentielle, en joules."""
        return self.kinetic + self.potential
```

- **Les paramètres** décrivent l'expérience que l'utilisateur règle.
  - Chaque champ a une valeur par défaut : `PendulumParameters()` est l'expérience de départ.
  - Un champ est un `bool`, un `int`, un `float`, un `str`, un `tuple` ou une énumération : l'expérience s'enregistre en JSON et doit en revenir identique.
  - Les bornes sont des constantes de classe (`ClassVar`). Le panneau les relit pour borner ses réglages.
  - `__post_init__()` refuse toute valeur hors du domaine, par `ValueError` : aucun paramètre invalide n'existe.
  - La marque `metadata={"reset": True}` fait repartir la simulation du début. Sans elle, le changement agit dès le pas suivant.
- **L'état figé** est une photo de la simulation à un instant, que la vue dessine.
  - `frozenState()` passe chaque tableau par `frozenCopy()` : `frozen=True` n'empêche pas d'écrire dans un tableau.
  - Il porte ce que `step()` calcule déjà. Une grandeur qui s'en déduit simplement est une propriété, comme `energy`.
- **L'historique**, `PendulumHistory`, est une pratique de qualité. Rangé dans l'état, il garde les derniers pas dans un tampon de taille fixe. La vue reçoit moins d'instantanés que la simulation ne fait de pas : ainsi, la trace et les graphiques n'en perdent aucun.
- Sous chaque champ, une chaîne de documentation donne l'unité et, pour un tableau, sa forme.

#### Les classes à écrire

| Classe du pendule | Hérite de ou décorée par | À redéfinir | Intention |
| :--- | :--- | :--- | :--- |
| `PendulumParameters` | `@dataclass(frozen=True)` | `__post_init__` | décrire l'expérience que l'utilisateur règle |
| `PendulumState` | `@dataclass(frozen=True)` | aucune | figer un instant, que la vue dessine sans risque |
| `PendulumHistory`, facultative | `@dataclass(frozen=True)` | aucune | garder les derniers pas pour la trace et les graphiques |
| `Pendulum` | `Simulation[PendulumState, PendulumParameters]` | `dt`, `reset`, `step`, `frozenState` ; au besoin `finished`, `engineConfig` | faire avancer la physique, sans rien savoir de l'interface |
| `QPendulumView` | `QSimulationView[PendulumState]` | `paintState` | dessiner l'état reçu, sans calculer |
| `QPendulumPanel` | `QSimulationPanel[Pendulum]` | `shortTitle`, `longTitle`, `summary`, `description`, `view`, `updateSettings`, `showParameters`, `exportStateTable`, `exportPlotTables`, `exportImages` ; au besoin `icon`, `exportedFilePrefix`, `exportView`, `importView` | réunir les réglages, la vue et les graphiques dans un onglet, et passer chaque réglage au moteur |

Chaque redéfinition porte `@override`. Dans les tests, Simulab vérifie le contrat : `checkSimulation()` pour la simulation (`model/pendulum/tests/`), `PanelTestCase` et sa méthode `assertFollowsContract()` pour le panneau (`gui/pendulum/tests/`).

#### Dans Simulab : où se programme ce qu'on voit

| Ce qu'on voit ou déclenche | Où ça se programme |
| :--- | :--- |
| le titre de l'onglet et de la fenêtre, l'infobulle de l'onglet, son icône | `QSimulationPanel.shortTitle`<br>`QSimulationPanel.longTitle`<br>`QSimulationPanel.icon` |
| la phrase en tête de l'onglet, le bouton *Détails…* et *Aide > Détails du panneau…* | `QSimulationPanel.summary`<br>`QSimulationPanel.description` |
| le dessin de la simulation | `QSimulationView.paintState` |
| *Démarrer*, *Suspendre*, *Un pas*, *Tic* | `Simulation.step`, au pas `Simulation.dt`<br>vitesse et tic par défaut : `Simulation.engineConfig` |
| *Réinitialiser* | `Simulation.reset` |
| l'arrêt automatique, en fin de simulation | `Simulation.finished` |
| un démarrage déclenché depuis le panneau, comme un tir | un slot du panneau qui appelle `QSimulationEngine.changeParameters`, `QSimulationEngine.reset` et `QSimulationEngine.start`<br>rubrique « Démarrer et arrêter depuis le panneau » de [`QSimulationPanel`](../../../../edustem/docs/qsimulationpanel.html) (`edustem/docs/qsimulationpanel.html`) |
| le moteur en erreur | une exception levée par `Simulation.step` |
| les réglages grisés | `QSimulationPanel.updateSettings` |
| une valeur refusée ; un réglage qui réinitialise ou non | `PendulumParameters.__post_init__`<br>la marque `reset` |
| un message dans la barre d'état | les signaux `QSimulationPanel.parameterChanged` et `QSimulationPanel.messageRequested` |
| *Édition > Rétablir les valeurs par défaut* | les valeurs par défaut de `PendulumParameters`, puis `QSimulationPanel.showParameters`<br>les options d'affichage : `QSimulationPanel.importView` |
| *Fichier > Exporter l'état*, *Exporter les données des graphiques*, *Exporter les images* ; *Édition > Copier l'image* | `QSimulationPanel.exportStateTable`<br>`QSimulationPanel.exportPlotTables`<br>`QSimulationPanel.exportImages`<br>le nom des fichiers : `QSimulationPanel.exportedFilePrefix` |
| *Fichier > Importer une expérience…*, *Exporter l'expérience…* | les champs de `PendulumParameters`<br>les options d'affichage : `QSimulationPanel.exportView`, `QSimulationPanel.importView`<br>les réglages à jour : `QSimulationPanel.showParameters` |
| *Simulation > Vérifier la simulation…* | `QSimulationPanel.checkSimulation`, comme le test du modèle |

#### Les signaux à émettre

Simulab gère déjà ses propres signaux : le moteur émet les siens, et la base du panneau les relie, notamment à `QSimulationPanel.showParameters` et à `QSimulationPanel.updateSettings`. Les signaux des widgets ajoutés au panneau, eux, se relient comme dans toute application Qt. Le contrat entre Simulab et la simulation en développement n'impose qu'une émission, `QSimulationPanel.parameterChanged` ; `QSimulationPanel.messageRequested` s'y ajoute au besoin.

| Signal | Quand l'émettre | Ce qu'on voit | Exemple dans le pendule |
| :--- | :--- | :--- | :--- |
| `QSimulationPanel.parameterChanged`<br>obligatoire, vérifié par `checkPanel` | dans le slot d'un réglage, juste après un appel réussi à `QSimulationEngine.changeParameters` | la barre d'état affiche le réglage et sa nouvelle valeur | `gui/pendulum/q_pendulum_panel.py`, ligne 818, méthode `__change` |
| `QSimulationPanel.messageRequested`<br>au besoin | quand le panneau a une phrase à dire à l'utilisateur, par exemple :<br>pourquoi une valeur est refusée<br>que la simulation est arrivée à sa fin | la barre d'état affiche la phrase | `gui/pendulum/q_pendulum_panel.py`, ligne 816, méthode `__change` : une valeur refusée |

[↩️](#home)
