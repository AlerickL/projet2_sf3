<small>**C**égep du **V**ieux **M**ontréal&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;**S**ciences, **I**nformatique et **M**athématique</small><br><br>

# Structure de travail imposée

Tout le code du cours vit dans un seul dossier racine, `sf3`. Ce document en présente l'organisation pour le projet 2 : ce que chaque dossier contient, ce qui vous est fourni et ce que vous devez produire.

La structure repose sur quatre idées simples :
- le code **fourni** (`edustem`) est séparé du code que vous **écrivez** (`projects`);
- dans chaque projet, le **modèle** (`model`) est séparé de l'**interface graphique** (`gui`);
- dans chaque projet, les documents **reçus** (`doc/in`) sont séparés des documents **à produire** (`doc/out`);
- au projet 2, **Simulab** est fourni, dans `edustem` : le moteur de simulation et sa fenêtre à onglets, `QSimulabWindow`. Votre équipe y ajoute **sa** simulation, dans un onglet.

## 1. Vue d'ensemble

```
sf3/                                  racine : tout s'importe et se lance d'ici
│
├── p2_main.py                        lance le projet 2 : la fenêtre de Simulab
├── learning_qpainter.py              lance le guide interactif sur QPainter
├── learning_pyqtgraph.py             lance le guide interactif sur PyQtGraph
├── learning_simulab.py               lance le guide interactif sur Simulab
│
├── edustem/                          bibliothèque fournie par l'enseignant
│   ├── docs/                         documentation de la bibliothèque (ouvrir index.html)
│   ├── generic/                      outils génériques
│   ├── math/                         outils mathématiques
│   └── pyside6/                      outils et widgets Qt réutilisables
│       ├── core/                     classes de base sans widget : formats de nombres, traductions
│       ├── gui/                      outils de QtGui, sans widget : la police de Windows
│       ├── widgets/                  widgets réutilisables
│       │   ├── q_*.py                un widget par fichier
│       │   ├── demo/                 demo_q_*.py : une démonstration par widget
│       │   ├── doc/                  catalogue illustré des widgets
│       │   ├── assets/               ressources utilisées par les widgets
│       │   └── translations/         traduction française des widgets
│       ├── uml/                      dessin des diagrammes de classes UML des guides et du catalogue
│       ├── simulab/                  Simulab : le moteur de simulation et sa fenêtre à onglets
│       │   ├── core/                 le contrat d'une simulation, le moteur, le choix de la langue
│       │   ├── widgets/              la vue et le contrôle d'une simulation ; QSimulabWindow,
│       │   │   │                     ses onglets, la classe de base des panneaux et leur vérification
│       │   │   ├── demo/             une démonstration par widget, dont QSimulabWindow
│       │   │   └── assets/           l'icône de Simulab
│       │   ├── examples/             exemples complets : aiguille, balles, trafic ;
│       │   │                         les balles et le trafic avec leur panneau minimal
│       │   ├── translations/         traduction française de Simulab
│       │   └── explainer/            page web « Le moteur de simulation expliqué »
│       └── learning_app/             guides interactifs d'apprentissage
│           ├── common/               outils partagés par les guides
│           ├── demo/                 démonstrations des outils des guides
│           ├── assets/               images et données des guides
│           ├── qpainter/             guide sur QPainter
│           ├── pyqtgraph/            guide sur PyQtGraph
│           └── simulab/              guide sur Simulab : le moteur, puis QSimulabWindow
│
└── projects/                         vos projets de la session
    ├── common/                       code partagé entre vos projets
    └── p2/                           projet 2 (voir les détails ci-dessous)
```

## 2. Structure du projet 2

La fenêtre de Simulab, `QSimulabWindow`, a un onglet par simulation. La fenêtre, les onglets, le panneau de contrôle, la classe de base des panneaux et deux panneaux d'exemple sont fournis dans `edustem`. Un exemple complet, le pendule à un ou deux nœuds, est fourni dans `projects/p2` : il suit la structure que votre simulation doit suivre. Votre équipe ajoute **deux dossiers de même nom**, l'un dans `model`, l'autre dans `gui`, puis **deux lignes** dans `__main__.py` : l'importation de son panneau et son ajout à la fenêtre. Dans l'arbre ci-dessous, `<nom>` est le nom de votre simulation, en `snake_case` (par exemple `fireworks`).

```
projects/p2/
│
├── __init__.py                       déclare le dossier comme paquet Python
├── __main__.py                       point d'entrée : la langue et la liste des panneaux de Simulab
├── readme.md                         <<< documentation du projet
│
├── model/                            le modèle : calculs et données, sans Qt
│   ├── __init__.py                   déclare le dossier comme paquet Python
│   ├── common/                       OPTIONNEL : code physique partagé (intégrateurs, ...)
│   ├── pendulum/                     FOURNI : le modèle du pendule, exemple complet
│   └── <nom>/                        <<< pour chaque panneau de simulation ajouté au projet
│       ├── __init__.py               déclare le dossier comme paquet Python
│       ├── <nom>.py                  la simulation, son état figé et ses paramètres, selon la norme Qt de Simulab
│       └── tests/                    OPTIONNEL : les tests du modèle
│
├── gui/                              l'interface : les classes qui héritent de Qt
│   ├── __init__.py                   déclare le dossier comme paquet Python
│   ├── pendulum/                     FOURNI : le panneau, la vue et la traduction du pendule
│   └── <nom>/                        <<< pour chaque panneau de simulation ajouté au projet
│       ├── __init__.py               déclare le dossier comme paquet Python
│       ├── q_<nom>_view.py           la vue de la simulation, selon la norme Qt
│       ├── q_<nom>_panel.py          le panneau, qui dérive de QSimulationPanel
│       └── tests/                    OPTIONNEL : les tests du panneau
│
├── tests/                            OPTIONNEL : les tests de l'application entière
│
├── assets/                           OPTIONNEL : les ressources de votre panneau (images, ...)
│
└── doc/                              documentation du projet
    │
    ├── in/                           ce que vous RECEVEZ : à lire, SANS MODIFIER
    │   ├── 420-SF3 Projet 2.md       l'énoncé du projet
    │   ├── feuille_de_route.md       la démarche du projet sur une page
    │   ├── changements_simulab.md    les changements de Simulab depuis le kit du 2026-11-27
    │   ├── assets/                   images utilisées par l'énoncé et les rappels
    │   ├── guides/                   démarches : sujet, modélisation, maquettage, diagramme de classes
    │   ├── informations/             règles : norme de codage, binôme, IA, structure
    │   └── rappels/                  notions à revoir pour le projet
    │
    └── out/                          ce que vous PRODUISEZ
        ├── assets/                   images utilisées par vos documents
        │   └── *.png                 <<< images des maquettes et des diagrammes UML
        ├── mod/                      modélisation : mathématiques et sciences
        │   └── phys_<nom>.md         <<< le document de modélisation
        ├── des/                      conception : fiche de validation, maquettes, diagrammes UML
        │   ├── fiche_validation.md   <<< la fiche de validation du sujet
        │   ├── maquettes.md          <<< assemblage de toutes les maquettes de votre panneau
        │   └── uml_modele.md         <<< assemblage de tous les diagrammes UML du modèle
        ├── final/                    remise : rapport final, grilles d'évaluation
        │   ├── grilles_evaluation.xlsx <<< le classeur des grilles : identification et apport des membres
        │   ├── rapport_final.md      <<< le rapport final
        │   └── commentaires_et_coquilles.md  OPTIONNEL : commentaires sur le projet
        └── work/                     OPTIONNEL : documents de travail,
                                                  sources des diagrammes et autres
```

À la racine du projet, `__main__.py` est le seul fichier de code. Il fixe la langue de l'interface, crée l'application, la fenêtre, puis ajoute chaque panneau. C'est la seule liste des panneaux : l'ordre des lignes est l'ordre des onglets. Deux lignes en commentaire y montrent où ajouter les vôtres : l'importation et l'ajout du panneau. Tout le reste de votre code se répartit entre `model/<nom>/` et `gui/<nom>/`.

Les panneaux fournis servent d'exemples. Les balles et le trafic sont des panneaux minimaux : ils n'offrent que l'essentiel. Chacun est rangé à côté de son exemple, dans `edustem/pyside6/simulab/examples/`. Le guide `learning_simulab.py` les présente au chapitre 4, puis montre un panneau complet, qui se sert de tout ce que la classe de base permet. Le pendule, à un ou deux nœuds, est l'exemple complet du projet : son modèle est dans `model/pendulum/`, son panneau, sa vue et sa traduction dans `gui/pendulum/`, chacun avec ses tests. Il montre, dans `projects/p2`, l'organisation attendue de votre simulation. Comme tout fichier marqué FOURNI, il se lit et se lance, mais ne se modifie pas.

### Les fichiers `_info.md`

Chaque sous-dossier de `doc/out` contient un fichier `_info.md`. **Lisez-le avant d'y déposer quoi que ce soit** : il précise la nature des documents attendus dans ce dossier, et où placer leurs images. Ces fichiers font partie de la structure imposée : on ne les supprime pas et on ne les modifie pas.

Le tableau suivant en donne un aperçu. Les fichiers `_info.md` restent la référence.

| Dossier | Contenu attendu |
| :--- | :--- |
| `doc/out/mod/` | Analyse mathématique et scientifique, formulation des équations, hypothèses, justification des modèles. |
| `doc/out/des/` | Fiche de validation du sujet, `fiche_validation.md`, remplie avant la rencontre de validation. Documents `maquettes.md` et `uml_modele.md`, qui assemblent les maquettes de votre panneau et les diagrammes de classes UML du modèle, en version initiale et en version finale. Spécifications, scénarios d'utilisation. |
| `doc/out/final/` | Rapport final, classeur des grilles d'évaluation (`grilles_evaluation.xlsx`, feuille « Identification » remplie en équipe) et autres documents de remise demandés. |
| `doc/out/assets/` | Images et graphiques insérés dans vos documents, dont les images des maquettes et des diagrammes UML (PNG recommandé). |
| `doc/out/work/` | Code source et fichiers de travail qui permettent de reproduire les diagrammes et les maquettes. Brouillons, calculs, notes de réunion. Optionnel : reste vide si vous n'en avez pas. |

## 3. Lancement et importation

Tout se lance **depuis le dossier `sf3`**. C'est ce qui permet aux importations de fonctionner partout de la même façon.

| Besoin | Commande ou instruction |
| :--- | :--- |
| Lancer la fenêtre de Simulab | `python p2_main.py` ou `python -m projects.p2` |
| Lancer un guide interactif | `python learning_simulab.py` |
| Lancer la démonstration d'un widget | `python -m edustem.pyside6.simulab.widgets.demo.demo_q_simulab_window` |
| Importer un outil fourni | `from edustem.pyside6.simulab.core import Simulation` |
| Importer un module de votre modèle | `from projects.p2.model.my_simulation.my_simulation import MySimulation` |
| Importer un module de votre interface | `from projects.p2.gui.my_simulation.q_my_simulation_panel import QMySimulationPanel` |

Une importation part toujours de la racine : elle commence par `edustem` ou par `projects`.

## 4. Règles à respecter

- Le dossier `edustem` est fourni : on l'utilise, on ne le modifie **jamais**. Simulab en fait partie : ni la fenêtre, ni les onglets, ni le contrôle, ni la classe de base, ni les panneaux d'exemple ne se modifient.
- Le dossier `doc/in` est fourni : on le consulte, on ne le modifie **jamais**.
- Les fichiers marqués FOURNI dans `projects/p2` ne se modifient pas non plus.
- Votre code va dans `projects/p2/model/<nom>/` et `projects/p2/gui/<nom>/`, et le code commun à plusieurs projets dans `projects/common/`.
- Dans `__main__.py`, vous ajoutez deux lignes : l'importation de votre panneau, puis `window.addSimulationPanel(Q<Nom>Panel())`. Vous pouvez aussi y changer la langue de départ, `START_LANGUAGE` : `"fr"` ou `"en"`, les codes de `LANGUAGES`.
- Les dossiers `tests` sont optionnels. Si vous écrivez des tests, c'est là qu'ils vont.
- Le dossier `model` n'importe jamais `PySide6` ni `gui` : aucune classe Qt. C'est `gui/<nom>/` qui importe `model/<nom>/`.
- Vos documents vont dans `doc/out/`, chacun dans le sous-dossier qui correspond à sa nature. Le fichier `_info.md` de chaque sous-dossier indique ce qu'on y attend.
- Les noms de fichiers et le code suivent la [norme de codage](norme_de_codage.md) : la norme Qt pour les classes dérivées de Qt et pour tout ce qui dépend de Simulab, le modèle compris ; PEP 8 pour le reste (section 3.4 de la norme).

Cette infrastructure de travail est imposée et doit être respectée.
