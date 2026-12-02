"""Panneau de commande du moteur de simulation.

`QSimulationControlPanel` pilote un `QSimulationEngine` et montre ce qu'il
fait : son état de marche, son avancement, ses réglages, ses cadences et sa charge.

Dépendances locales : le panneau ne connaît que le moteur, sa façade
(`q_simulation_engine`) et son contrat (`simulation_contract`, pour
`EngineConfig`, `Snapshot` et `periodForRate`). Il compte les images avec `window_meter`,
et les reçoit d'une vue de base (`q_simulation_view`, pour `setView`). Il lit la charge
de tout le fil de l'interface au mesureur partagé de ce fil
(`q_thread_load_meter`), un outil utile seul. La charge des fils
se dessine avec la barre segmentée
(`edustem.pyside6.widgets.q_segmented_bar`), un widget partagé et utile
seul : le panneau s'en sert plutôt que d'en garder une copie. Le temps
simulé et le nombre de pas s'écrivent dans des étiquettes de taille fixe
(`edustem.pyside6.widgets.q_measure_label`), un autre widget partagé.
Ses infobulles passent par l'aide des infobulles de Simulab
(`panel_tool_tip`), pour la présentation commune à tous les panneaux.
"""

from __future__ import annotations

import html
import math
from collections.abc import Mapping
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum, Flag
from typing import Any, Final, overload, override

import shiboken6
from PySide6.QtCore import QEvent, QLocale, QObject, QRect, QRectF, QSize, Qt, QTextBoundaryFinder, QTimer, Signal, Slot
from PySide6.QtGui import (QAction, QColor, QFont, QHelpEvent, QIcon, QMouseEvent, QPainter, QPaintEvent, QPalette,
                           QPen, QResizeEvent, QScreen, QShowEvent, QWindow)
from PySide6.QtWidgets import (QAbstractButton, QAbstractSpinBox, QBoxLayout, QButtonGroup, QComboBox, QDoubleSpinBox,
                               QFormLayout, QFrame, QGroupBox, QHBoxLayout, QLabel, QLayout, QMenu, QPlainTextEdit,
                               QScrollArea, QSizePolicy, QSlider, QStackedWidget, QStyle, QStyleOptionComboBox,
                               QToolButton, QToolTip, QVBoxLayout, QWidget)

from ..core.q_simulation_engine import QSimulationEngine
from ..core.q_thread_load_meter import QThreadLoadMeter
from ..core.simulation_contract import EngineConfig, Snapshot, periodForRate
from ..core.window_meter import WindowMeter
from .panel_tool_tip import panelToolTip
from .q_simulation_view import QSimulationView
from ...widgets.q_measure_label import QMeasureLabel
from ...widgets.q_segmented_bar import QSegmentedBar


class QSimulationControlPanel(QWidget):
    """Panneau de commande qui pilote un `QSimulationEngine` et montre ce qu'il fait.

    Le panneau réunit, dans une colonne ou une bande, les commandes du moteur et ce qu'il
    faut pour suivre la simulation et le moteur. Il ne montre que ce qui
    sert à faire tourner la simulation ; le reste se règle par
    programmation, sur le moteur. Il ne connaît que le moteur : il n'appelle
    jamais la simulation. Un branchement typique, avec une vue dérivée de
    `QSimulationView` : ::

        panel = QSimulationControlPanel(engine)
        panel.setView(view)

    .. rubric:: Les zones et les blocs

    Un bandeau pleine largeur donne l'état de marche du moteur, dans la
    couleur de cet état : « Stopped » en bleu, « Running » en vert, « Lagging » en orange
    quand le moteur en marche ne tient pas la cadence, « Error » en rouge.
    Une simulation arrivée à sa fin (`QSimulationEngine.isFinished`) affiche
    « Finished » en bleu : Start et Step restent grisés jusqu'à Reset.
    Sans moteur utilisable, « No engine » ou « Shut down » prend l'aspect
    d'un bouton désactivé. En erreur, une ligne dessous résume la trace. Viennent ensuite les
    commandes (Start ou Pause, Step, Reset), puis trois zones : l'avancement
    de la simulation, les réglages, et l'information sur le moteur. Rien ne
    se replie : ce qui s'affiche se règle par programmation.

    Deux styles démarquent les zones (`ZoneStyle`), et `setZoneStyle` passe
    de l'un à l'autre. Avec `ZoneStyle.GroupBoxes`, le défaut, chaque zone
    est dans un cadre titré, un `QGroupBox`, en colonne comme en bande. Le
    bandeau et les commandes restent au-dessus, hors des cadres. Le cadre
    montre aussi l'étendue de la zone qui porte l'infobulle. Avec
    `ZoneStyle.Headings`, chaque zone a un titre en gras ; en colonne, un
    espace la précède et son contenu est en retrait sous le titre. Le temps
    simulé s'y écrit alors plus grand et en gras, comme les titres ; dans un
    cadre, il garde la police du panneau.

    Les cadences et la configuration sont secondaires. Leurs libellés et
    leurs valeurs s'écrivent un peu plus petit, dans la couleur de texte
    atténuée de la palette (`QPalette.ColorRole.PlaceholderText`). Ces
    polices et cette couleur suivent celles du panneau.

    Le bandeau et les commandes restent toujours. Le reste se compose de
    blocs (`Block`), que `setVisibleBlocks` montre ou cache un à un. Une
    zone dont aucun bloc n'est visible disparaît avec son titre ou son
    cadre.

    L'infobulle d'une zone donne tout son contenu, blocs cachés compris :
    l'avancement, les réglages et le flux, ou la charge de chaque fil, les
    cadences et la configuration. Elle se compose au survol, avec les
    valeurs du moment.

    .. list-table::
       :header-rows: 1
       :widths: 30 30 40

       * - Bloc
         - Zone
         - Contenu
       * - `Block.Simulation`
         - Simulation
         - le temps simulé et le nombre de pas
       * - `Block.EffectiveSpeed`
         - Simulation
         - la vitesse effective
       * - `Block.Loads`
         - Moteur
         - la charge des fils
       * - `Block.Rates`
         - Moteur
         - les cadences
       * - `Block.Configuration`
         - Moteur
         - la configuration du moteur
       * - `Block.ErrorTrace`
         - Bandeau
         - la trace complète d'une erreur, copiable

    Les réglages modifiables sont ceux de `setVisibleSettings` : la vitesse,
    la période du tic, la période de livraison. Un réglage caché reste
    visible en lecture seule dans la configuration (`Block.Configuration`).
    Le flux de livraison ne se modifie jamais depuis le panneau.

    Les niveaux de contenu (`Detail`) sont des combinaisons toutes faites de
    blocs et de réglages. `setDetail` règle les deux d'un coup, comme
    `setCompact` règle la compacité. `setVisibleBlocks` et
    `setVisibleSettings`, appelés ensuite, retouchent ce choix. `detail`
    rend le niveau dont les blocs et les réglages sont ceux affichés, ou
    ``None`` après une retouche.

    .. list-table::
       :header-rows: 1
       :widths: 25 45 30

       * - Niveau
         - Blocs
         - Réglages modifiables
       * - `Detail.Minimal`
         - `Block.Simulation`
         - `Setting.Speed`
       * - `Detail.Partial`
         - s'y ajoutent `Block.EffectiveSpeed` et `Block.Loads`
         - `Setting.Speed`
       * - `Detail.Extended`
         - tous les blocs
         - les trois réglages

    .. rubric:: Les commandes

    Start, ou Pause en marche, démarre ou arrête le moteur (`togglePause`).
    Les trois commandes sont des `QToolButton` d'un même aspect, le texte à
    côté de l'icône. Compacts, ils n'affichent que l'icône et donnent leur
    nom en infobulle.

    Un clic sur Step calcule un seul pas, à l'arrêt (`stepOnce`). La flèche
    du bouton ouvre un menu de deux entrées, actives comme le bouton : à
    l'arrêt, avant la fin de la simulation.

    .. list-table::
       :header-rows: 1
       :widths: 20 80

       * - Entrée
         - Effet
       * - Step
         - `stepOnce`, comme un clic sur le bouton : un seul pas
       * - Tick
         - `tickOnce` : un tic, comme en marche ; le temps simulé avance de
           la vitesse multipliée par la période du tic, en pas entiers
           (`QSimulationEngine.tickOnce`)

    Un tic montre ce qu'une image montrerait en marche, à la vitesse
    courante. En ralenti, il peut ne calculer aucun pas : le temps dû reste
    sous un pas, et les tics suivants le complètent. Au tic le plus rapide
    et en flux `QSimulationEngine.DeliveryPolicy.Lockstep`, un tic est un
    pas. L'infobulle de Tick donne le temps simulé d'un tic à la
    configuration affichée, qui suit `QSimulationEngine.configChanged`, et
    rappelle le cas du ralenti.

    Un clic sur Reset réinitialise la simulation (`reset`) : elle revient à
    son état initial, avec les réglages actuels, et son infobulle le dit.
    Les paramètres de la simulation et la configuration du moteur restent
    ceux du moment. La flèche du bouton ouvre un menu de deux entrées.

    .. list-table::
       :header-rows: 1
       :widths: 20 50 30

       * - Entrée
         - Effet
         - Active
       * - Reset
         - `reset`, comme un clic sur le bouton
         - avec un moteur utilisable
       * - Restore defaults
         - `restoreDefaults` : la configuration par défaut du moteur et les
           paramètres par défaut de la simulation
           (`QSimulationEngine.restoreDefaults`), puis l'état initial
         - à l'arrêt, fin comprise, et en erreur ; grisée en marche

    Restore defaults réinitialise aussi la simulation : elle repart telle
    qu'au départ, quel que soit le réglage changé. Une entrée grisée donne
    sa raison dans son infobulle, sur une ligne à part, comme un réglage.
    Après le retour aux défauts, le panneau émet `defaultsRestored`. Une
    application y rétablit ce que le panneau ne connaît pas : `QSimulabWindow`
    y rétablit les options d'affichage du panneau de la simulation.

    .. rubric:: Les informations sous la charge

    Les cadences et la configuration se lisent sous la barre de la charge,
    une information par ligne : un nom et une valeur. Une page en montre au
    plus trois, l'une sous l'autre, dans l'ordre : les cadences, puis la
    configuration. Dans une bande, quand la largeur suffit à toutes les
    pages, trois au plus, elles se suivent en colonnes. Dans une colonne,
    quand la hauteur visible suffit à toutes les pages, elles se suivent
    l'une sous l'autre. Sinon, une seule page paraît, dans un
    `QStackedWidget`, et des repères, une pastille par page, mènent aux
    autres. Ils sont dessous dans une colonne, à droite dans une bande. Une
    colonne trop basse même ainsi défile.

    Un clic sur un repère montre sa page. Au clavier, la touche Tab mène au
    repère de la page affichée, et les flèches passent d'une page à
    l'autre. L'infobulle d'un repère nomme les informations de sa page. Les
    repères ne prennent que des couleurs de la palette : la surbrillance
    (`QPalette.ColorRole.Highlight`) pour la page affichée, le texte atténué
    pour les autres. Ils suivent donc le thème, clair ou sombre.

    Les pages et les colonnes ont la même hauteur : passer des unes aux
    autres ne change pas la hauteur du panneau. Quatre pages ou plus, quand
    des réglages cachés s'ajoutent à la configuration, ne se mettent jamais
    en colonnes.

    .. rubric:: La vitesse

    La vitesse se règle avec l'un de trois éditeurs (`SpeedEditor`) : une
    boîte numérique, un curseur ou une liste de vitesses. Un clic sur le
    libellé « Speed » passe à l'éditeur suivant. `setSpeedEditor` le choisit
    par programmation, et `speedEditorChanged` signale chaque changement.
    Les trois éditeurs occupent la même place, celle du plus grand. En
    changer ne déplace donc rien : la taille du panneau et la position des
    autres éléments restent les mêmes. Le curseur et sa valeur prennent au
    moins la largeur des listes des périodes, avec leur plus long élément :
    le curseur reste maniable dans une bande, et les réglages restent
    alignés. Le curseur suit une échelle logarithmique, de ×0.01 à ×1000 :
    chaque décade y a la même longueur, et la valeur s'affiche à sa droite.
    Il ne s'arrête que sur des valeurs rondes, 21 par décade : 1, 1.1, 1.2, 1.3,
    1.4, 1.5, 1.6, 1.8, 2, 2.2, 2.5, 2.8, 3, 3.5, 4, 4.5, 5, 6, 7, 8 et 9.
    Une vitesse réglée entre deux crans par programmation place le curseur
    au plus proche, et sa valeur exacte s'affiche. La liste propose la
    série ×0.1, ×0.2, ×0.5, ×1, et ainsi de suite jusqu'à ×100 ; une
    vitesse hors de la liste s'y ajoute le temps qu'elle dure. Les trois
    éditeurs donnent la vitesse à deux décimales.

    Le moteur accepte toute vitesse positive ou nulle. Une vitesse réglée
    par programmation hors de ×0.01 à ×1000 s'affiche telle quelle : la
    boîte numérique élargit sa plage le temps qu'elle dure, et le curseur
    se place à son extrémité, la valeur exacte à sa droite.

    .. rubric:: La compacité

    La compacité est indépendante du contenu. Chaque groupe de
    `CompactGroup` se resserre à part (`setCompactGroups`), et
    `setCompact` les règle tous d'un coup. Un bloc compact se réduit à un
    texte court, sans libellés, et donne son détail en infobulle. Ce texte
    tient plusieurs informations : il prend une page à lui seul. Il ne
    passe à la ligne qu'entre deux informations, après leur séparateur
    « · », jamais au milieu de l'une d'elles. Un bouton compact n'affiche
    que son icône.

    La largeur du panneau ne dépend que de sa configuration : contenu,
    compacité, réglages visibles, police et style. Elle se calcule sur les
    plus longues valeurs attendues, et ne bouge donc pas pendant la marche.
    La colonne défile verticalement quand la hauteur manque. Une largeur
    plus grande s'impose par `QWidget.setFixedWidth` : les réglages
    s'élargissent, et les informations sous la charge passent en colonnes
    si elles y tiennent. Une largeur plus petite coupe le contenu à droite.

    .. rubric:: L'orientation

    En `Qt.Orientation.Vertical`, le défaut, le panneau est une colonne, à
    côté d'une vue. En `Qt.Orientation.Horizontal`, il devient une bande,
    sous la vue : les zones s'y suivent de gauche à droite. Avec
    `ZoneStyle.Headings`, des filets les séparent, sans titres. Avec
    `ZoneStyle.GroupBoxes`, chacune garde son cadre titré, qui prend la
    hauteur de la bande : la bande gagne la ligne du titre et les marges du
    cadre. La barre de la charge y est toujours compacte, pour que la bande
    reste basse. Elle occupe toute la largeur de la zone du moteur ; les
    informations suivent dessous, en pages ou en colonnes.
    `setOrientation` passe de l'une à l'autre.

    La largeur qu'une bande a de trop va d'abord à la taille idéale de
    chaque zone : pour l'information sur le moteur, celle de ses colonnes.
    Le surplus se partage entre les réglages et l'information, trois fois
    plus à l'information : il allonge la barre de la charge, et un peu les
    réglages, comme le curseur de la vitesse. Sans information sur le
    moteur, les réglages prennent tout le surplus : la zone de la simulation
    garde sa largeur, que plus de place laisserait vide. Quand réglages et
    information sont tous masqués faute de largeur, la zone de la simulation
    prend la largeur libérée : la bande ne finit pas sur un vide. Une
    colonne garde sous ses zones la hauteur qu'elle a de trop.

    Dans chaque zone d'une bande, les textes se tassent à gauche, comme ils
    se tassent en haut dans une colonne. Les colonnes des informations se
    suivent à leur largeur naturelle, une page seule a ses repères juste à
    sa droite, et la largeur que la zone a de trop reste à droite. Quand la
    largeur manque aux colonnes, la dernière cède la première, jusqu'à sa
    largeur minimale, puis celle d'avant : les colonnes de gauche gardent
    leur largeur naturelle. Seuls la barre de la charge et les éditeurs des
    réglages s'allongent.

    Une bande ne défile pas. Quand la largeur manque, elle masque des
    éléments par ordre de priorité, du premier masqué au dernier :

    1. les blocs des cadences et de la configuration ;
    2. la vitesse effective et le nombre de pas ;
    3. le texte du total de la barre de la charge, que son infobulle donne
       encore ;
    4. la barre de la charge ;
    5. les réglages autres que la vitesse ;
    6. le texte des boutons des commandes, qui gardent leur icône et donnent
       leur nom en infobulle, comme avec `CompactGroup.Buttons` ;
    7. la vitesse.

    Le bandeau, les commandes et le temps simulé restent toujours. Les
    éléments masqués reviennent quand la largeur le permet.

    La hauteur de la bande suit son contenu : les blocs et les réglages
    affichés, la compacité, le style des zones et l'erreur en cours. Elle
    ne change pas quand la bande masque des éléments faute de largeur, ni
    quand ses informations passent des pages aux colonnes : la vue
    au-dessus ne bouge pas pendant un redimensionnement. En bande, le
    résumé d'une erreur tient sur une ligne, élidé (« … ») quand la largeur
    manque, et son infobulle donne la trace entière. La longueur du message
    ne change donc pas la hauteur de la bande.

    .. rubric:: Les couleurs

    Chaque couleur du panneau a un rôle (`ColorRole`) : un état du
    bandeau, une part de la charge, un niveau de charge. `color` la rend et
    `setColor` la change, à la manière de `QPalette`. Les couleurs par
    défaut restent lisibles en thème clair comme en thème sombre. Le texte
    du bandeau prend le noir ou le blanc, selon le contraste. Seul
    `ColorRole.Inactive` suit la palette : par défaut, le bandeau sans
    moteur prend le fond, le texte et le contour d'un bouton désactivé
    (`QPalette.ColorGroup.Disabled`). Une couleur fixée par `setColor`
    le traite comme les autres états.

    .. rubric:: Les contrôles sans effet

    Chaque réglage, « Speed », « Tick » et « Delivery », dit dans
    l'infobulle de son libellé et de son contrôle ce qu'il règle : le temps
    simulé par seconde réelle, la cadence des tics du moteur, la cadence des
    instantanés livrés à l'interface. Un contrôle sans effet reste visible,
    grisé, et son infobulle en donne aussi la raison, sur une ligne à part.
    En flux `QSimulationEngine.DeliveryPolicy.Lockstep`, par
    exemple, la vitesse et la période de livraison sont grisées : le tic
    dicte alors les deux. Au tic le plus rapide, la vitesse est grisée
    aussi, puisque le moteur calcule un pas par tic sans tenir compte du
    temps. Sans moteur, ou après `QSimulationEngine.shutdown`, toutes les
    commandes sont grisées. Sans moteur, les réglages montrent ceux d'un
    moteur neuf : la vitesse ×1.00, le tic « Fastest » et la livraison à
    `QSimulationEngine.DefaultDeliveryPeriod`.

    .. rubric:: Les infobulles

    Toutes les infobulles du panneau ont la présentation commune des
    panneaux de Simulab (`panelToolTip`) : le titre en gras, une phrase, les
    valeurs d'un réglage, puis le détail, comme la raison d'un contrôle
    grisé. Elles se coupent à une largeur lisible. Un réglage donne ses
    valeurs, lues du widget : la boîte de la vitesse ses bornes et la
    vitesse par défaut du moteur (`QSimulationEngine.defaultConfig`), les
    listes leurs choix et leur élément par défaut, quand la liste le
    propose. Le curseur de la vitesse compte des crans : son infobulle les
    écrit en vitesses, de ×0.01 à ×1000, par l'argument *valueText* de
    l'aide. Les infobulles des zones et des lignes compactes se composent au survol,
    avec les valeurs du moment. Celle de la barre de la charge est celle de
    `QSegmentedBar`, complétée par le panneau.

    .. rubric:: Le branchement au moteur

    Le constructeur et `setEngine` branchent le panneau au moteur et à ses
    propres contrôles. Les slots `applySpeed`, `applyTickChoice`,
    `applyDeliveryChoice`, `showRunState`, `showConfig`, `showSnapshot` et
    `showError` servent à ce branchement. `showConfig` suit
    `QSimulationEngine.configChanged` : la configuration affichée est
    toujours celle que le moteur a annoncée. Ils sont publics, mais ils ne se
    branchent pas à la main. `applyTickChoice` et `applyDeliveryChoice`
    reçoivent une position dans une liste interne du panneau. L'ordre de
    cette liste peut changer : l'élément « Screen » de la livraison, par
    exemple, n'existe qu'avec une fréquence connue. Pour régler le moteur
    par programmation, on appelle ses propres mutateurs, comme
    `QSimulationEngine.setTickPeriod`.

    .. rubric:: Les mesures

    Le panneau ne relit ce qu'il affiche que quatre fois par seconde
    (`refreshMeasures`) : l'avancement, les cadences et les charges. Il ne
    doit pas peser sur la charge qu'il affiche. Chaque instantané reçu
    (`showSnapshot`) ne fait que remplacer le précédent, et mettre à jour le
    bandeau. Le temps simulé reste ainsi lisible. Hors de la marche,
    l'avancement s'affiche dès l'instantané reçu : après un pas, une
    réinitialisation, une pause ou la fin de la simulation, le temps
    affiché est celui de l'état atteint. Les cadences et les charges
    affichent alors « — ».

    Le temps simulé et le nombre de pas sont des `QMeasureLabel`, de taille
    fixe, réglée sur la plus longue valeur attendue, signe compris : leur
    changement ne relance pas la mise en page de la fenêtre.

    Le panneau ne voit pas les images dessinées par la vue. La vue les lui
    annonce, avec la durée de chaque dessin. `setView` fait lire au panneau
    le compteur d'images d'une vue dérivée de `QSimulationView`, et `view`
    la rend. Une vue n'a qu'un compteur : les panneaux qui comptent la même
    vue affichent donc les mêmes valeurs. Une vue d'une autre nature relie
    elle-même son signal d'image dessinée à `countFrame`. Le panneau en tire
    les images par seconde et la part de la charge de l'interface passée à
    dessiner.

    .. rubric:: La charge des fils

    La charge d'un fil est la part de son temps passée à travailler. Une
    barre segmentée (`QSegmentedBar`), intitulée « Load », la montre en
    cinq parts. Le calcul et la copie de l'état sont le travail du fil du
    moteur, en bleu et en cyan. Les slots des instantanés, le dessin de la
    vue et « Other » sont celui du fil de l'interface, en violet, en prune
    et en rose. Chaque part se distingue des autres par sa teinte et sa
    clarté, même pour un daltonien.

    L'infobulle de la barre donne le total de chaque fil, puis ce que
    compte chaque part, une ligne par part, en marche comme à l'arrêt. À
    l'arrêt, elle dit aussi que la charge ne se mesure qu'en marche.

    « Other » est tout le travail du fil de l'interface que le panneau
    n'attribue ni aux slots ni au dessin : la mise en page, le dessin des
    autres widgets, les minuteurs et les slots du reste de l'application,
    ceux d'un autre moteur compris. Le panneau le tire du mesureur partagé
    du fil (`QThreadLoadMeter`) : le temps de processeur de tout le fil,
    moins les slots et le dessin. Sans fil propre, le moteur calcule et
    copie dans ce même fil : ces deux parts s'en retranchent aussi. Sans
    vue (`setView`), le dessin passe dans « Other » ; le total du fil ne
    change guère, sauf quand l'attente du verrou gonfle les slots et le
    dessin. Le mesureur porte sur une fenêtre glissante de 2 s, les slots
    et le dessin sur une demi-seconde : un pic bref décale « Other »
    pendant 2 s. Au départ d'une marche, « Other » vaut ``0`` pendant 2 s,
    faute de mesure : l'infobulle l'écrit alors « measuring… ». Quand les
    slots et le dessin, gonflés par l'attente du verrou, dépassent le temps
    de processeur du fil, « Other » vaut aussi ``0``, et l'infobulle en
    donne la raison. Une reprise moins de 4 s après une pause trouve la
    mesure en cours : « Other » s'affiche aussitôt, mais sa fenêtre couvre
    encore une partie de la pause. Son témoin coûte environ 2 % d'un cœur,
    compté dans « Other » ; le panneau ne le lit qu'en marche.

    L'infobulle de la barre dit aussi la réactivité de l'interface : la
    part des 2 dernières secondes où sa boucle d'événements n'a pas
    répondu, et le plus long de ces blocages (`QThreadLoadMeter.blockedRatio`,
    `QThreadLoadMeter.longestBlock`). Un fil peut être bloqué sans
    travailler, quand il attend le verrou pendant que le moteur calcule.
    En marche, elle donne enfin le temps simulé que le moteur n'a pas pu calculer
    depuis la dernière réinitialisation (`QSimulationEngine.droppedTime`) :
    des pas dus, abandonnés, jamais rattrapés. L'état ne saute pas ; la
    simulation prend du retard sur l'horloge. Sous ce que compte chaque
    part, un second tableau dit ce que mesurent ces deux lignes, en marche
    comme à l'arrêt.

    Le maximum de la barre, 100 %, vaut un cœur du processeur. Le verrou
    global de Python ne laisse en effet qu'un fil à la fois exécuter du code
    Python. Le moteur et l'interface se partagent donc ce cœur pour leur
    code Python, que le moteur ait son propre fil ou non. Sans fil propre, le moteur calcule
    dans le fil de l'interface, entre les slots et le dessin, et
    l'infobulle le rappelle.

    Le total peut dépasser 100 %. Les quatre premières parts se mesurent
    en temps écoulé : elles comptent aussi le temps passé à attendre le
    verrou. « Other » se mesure en temps de processeur, qui ne compte pas
    cette attente ; quand les parts du fil, gonflées par elle, dépassent
    son temps de processeur, « Other » vaut ``0``. Le temps
    de processeur des deux fils peut lui aussi dépasser un cœur : le verrou
    ne retient que le code Python. Un calcul que numpy fait sans le verrou
    avance pendant que l'autre fil exécute du Python. Une partie du travail
    de Qt en C++ aussi, mais pas toute : un long tracé ou une image, par
    `QPainter.drawPath`, `QPainter.drawPolyline` ou `QPainter.drawImage`,
    garde le verrou jusqu'à la fin. Au-delà de 100 %, l'excès mêle donc
    l'attente du verrou, signe que les deux fils se disputent le cœur, et
    ce travail fait hors du verrou ; la barre ne les distingue pas. Elle
    met alors ses parts à l'échelle et marque le maximum d'un trait.

    Une mesure en donne l'ordre de grandeur. Conditions : l'exemple du
    trafic, 1 000 voitures sur 2 000 cases, tic à 60 Hz, livraison par
    défaut, la vue et le panneau dans une fenêtre de 1400 × 700 pixels,
    dessinée hors de l'écran (plateforme ``offscreen`` de Qt) ; Windows 11,
    Intel Core Ultra 9 185H, Python 3.14, numpy 2.5, PySide6 6.11 ; deux
    essais de 4 s après 3 s de marche, sur un poste où d'autres programmes
    tournaient. Le temps de processeur est celui des deux fils, rapporté
    au temps écoulé.

    ===============================================================  =============  ===========
    Pas de la simulation                                             Total affiché  Processeur
    ===============================================================  =============  ===========
    l'exemple, vectorisé, à ×500                                     82 à 87 %      79 à 89 %
    l'exemple, plus une boucle en Python pur sur les voitures, ×500  85 à 95 %      79 à 92 %
    l'exemple, plus un tri numpy de 400 000 réels, ×100              124 à 127 %    123 à 124 %
    ===============================================================  =============  ===========

    Le niveau de la charge suit une même règle, avec ou sans fil propre. Il
    est élevé dès `highLoadThreshold`, qu'un repère marque sur la piste. Il
    est saturé dès 95 %, ou dès que le
    moteur prend du retard (`Snapshot.lagging`). « Other » rend cette règle
    plus sensible : tout le travail du fil de l'interface compte, celui
    d'une fenêtre autour du panneau compris. Au tic le plus rapide, une
    période de ``0``, le moteur prend par choix tout le temps que
    l'interface lui laisse : un total élevé, même au-delà de 100 %, n'y
    signale aucun problème. Le niveau ne suit alors que les trois parts du
    fil de l'interface, les slots, le dessin et « Other », avec les mêmes
    seuils ; sans fil propre, le calcul et la copie n'y entrent pas.
    L'infobulle le dit. Pour la même raison, l'interface y répond plus
    lentement.

    Une barre détaillée laisse sa légende passer à la ligne
    (`QSegmentedBar.LegendOverflow.Wrap`) : à la largeur d'une colonne, les
    cinq noms ne tiennent pas sur une rangée.

    La barre est détaillée, avec sa légende, ou compacte, avec le détail en
    infobulle, selon `CompactGroup.Bars` ; en bande, toujours compacte. Ses
    couleurs viennent des rôles `ColorRole.Compute` à
    `ColorRole.SaturatedLoad`.

    .. rubric:: La fréquence de l'écran

    La liste de la livraison commence par l'élément « Screen », la période de
    rafraîchissement de l'écran. Le panneau suit l'écran de sa fenêtre. Il
    lit la fréquence à sa construction, puis la relit à son premier
    affichage dans une fenêtre. Il la relit encore chaque fois que la
    fenêtre passe sur un autre écran, au signal ``screenChanged`` de son
    `QWindow`. L'élément « Screen » change avec elle. `setRefreshRate`
    impose une fréquence, par exemple dans un test ou sur une plateforme
    qui ne la connaît pas. Le panneau cesse alors de suivre l'écran.

    La fonction `periodForRate` du contrat de la simulation convertit une
    fréquence en période, par exemple pour régler le moteur au départ sur
    la fréquence de l'écran : ::

        engine.setDeliveryPeriod(periodForRate(panel.refreshRate()))

    Le panneau ne règle jamais le moteur de lui-même : sans ce réglage, le
    moteur garde sa période de livraison par défaut,
    `QSimulationEngine.DefaultDeliveryPeriod`. Un changement d'écran ne
    change pas non plus la période du moteur. La liste montre alors cette
    période telle quelle, dans un élément de plus si l'élément « Screen » ne
    lui correspond plus.

    Les deux listes, celle du tic et celle de la livraison, écrivent toutes
    leurs périodes en hertz. Une période qu'elles ne proposent pas, comme la
    période de livraison d'un moteur neuf, y prend un élément de plus, en
    hertz elle aussi : 16 ms s'y lit « 62.5 Hz ». Sa fréquence garde une
    décimale au plus ; au-delà de 100 ms, juste assez pour que
    `periodForRate` rende la même période.

    .. rubric:: La traduction

    Le panneau écrit ses textes en anglais, par ``tr()``. Sa traduction
    française est dans ``simulab/translations``. Une application la
    charge au démarrage, avant de créer le panneau, par
    ``SimulationTranslation.install(locale, app)``.

    Les nombres suivent la langue du panneau (`QWidget.locale`), comme sa
    boîte numérique de la vitesse : « 7,380 s » et « 1 476 » pas en
    français, « 7.380 s » et « 1,476 » en anglais. La vitesse s'écrit sans
    séparateur de milliers, comme dans la boîte : « ×1000,00 ». Un
    changement de langue (`QWidget.setLocale`) réécrit aussitôt les valeurs,
    les listes et la largeur réservée à chaque valeur.

    See Also:
        `QSimulationEngine`, `QSimulationView`, `Snapshot`.
    """

    class Block(Flag):
        """Les blocs du panneau qui se montrent ou se cachent. Voir `setVisibleBlocks`."""

        Simulation = 1
        """Le temps simulé et le nombre de pas."""
        EffectiveSpeed = 2
        """La vitesse effective : les secondes simulées par seconde réelle, mesurées."""
        Loads = 4
        """La charge des fils, en une barre segmentée à cinq parts."""
        Rates = 8
        """Les cadences : pas, instantanés et images par seconde."""
        Configuration = 16
        """La configuration du moteur : flux, fil, pas de temps, écran, réglages cachés."""
        ErrorTrace = 32
        """La trace complète d'une erreur, sous le bandeau."""

    class Detail(Enum):
        """Les niveaux de contenu : des combinaisons toutes faites de blocs et de réglages. Voir `setDetail`."""

        Minimal = 0
        """Le temps simulé et le nombre de pas, et la vitesse : de quoi faire tourner une simulation."""
        Partial = 1
        """S'y ajoutent la vitesse effective et la charge des fils ; la vitesse reste le seul réglage."""
        Extended = 2
        """Tous les blocs et les trois réglages, modifiables.

        S'y ajoutent les cadences, la configuration, la trace d'une erreur, et les périodes du tic et de livraison.
        """

    class Setting(Flag):
        """Les réglages du moteur modifiables dans le panneau."""

        Speed = 1
        """La vitesse, en secondes simulées par seconde réelle."""
        TickPeriod = 2
        """La période du tic."""
        DeliveryPeriod = 4
        """La période de livraison."""

    class CompactGroup(Flag):
        """Les groupes d'éléments que la compacité resserre."""

        Bars = 1
        """La barre de la charge, en colonne ; en bande, elle est toujours compacte."""
        Details = 2
        """Les blocs des cadences et de la configuration : un texte court chacun, le détail en infobulle.

        Chaque texte prend une page des informations à lui seul.
        """
        Buttons = 4
        """Les boutons des commandes : l'icône seule, le texte en infobulle."""
        Spacing = 8
        """Les marges et les espacements, ceux de l'intérieur des cadres compris, sauf la place de leur titre."""

    class ColorRole(Enum):
        """Les rôles des couleurs du panneau."""

        Inactive = 0
        """Le bandeau sans moteur, ou après l'arrêt définitif du moteur.

        Par défaut, le fond d'un bouton désactivé de la palette.
        """
        Stopped = 1
        """Le bandeau d'un moteur arrêté, prêt à démarrer, ou d'une simulation finie."""
        Running = 2
        """Le bandeau d'un moteur en marche."""
        Lagging = 3
        """Le bandeau d'un moteur en marche qui ne tient pas la cadence."""
        Error = 4
        """Le bandeau d'un moteur en erreur."""
        Compute = 5
        """La part du calcul dans la charge, un travail du fil du moteur."""
        Copy = 6
        """La part de la copie de l'état dans la charge, un travail du fil du moteur."""
        Slots = 7
        """La part des slots des instantanés dans la charge, un travail du fil de l'interface."""
        Drawing = 8
        """La part du dessin dans la charge, un travail du fil de l'interface."""
        OtherWork = 9
        """La part du reste du travail du fil de l'interface dans la charge.

        C'est tout ce que le panneau n'attribue à aucune autre part : ni aux slots des instantanés, ni au dessin
        de la vue, ni, sans fil propre du moteur, au calcul et à la copie.
        """
        NormalLoad = 10
        """Le niveau d'une charge normale."""
        HighLoad = 11
        """Le niveau d'une charge élevée, dès `highLoadThreshold`."""
        SaturatedLoad = 12
        """Le niveau d'une charge saturée, dès 95 % ou dès que le moteur prend du retard."""

    class SpeedEditor(Enum):
        """Les éditeurs de la vitesse. Voir `setSpeedEditor`."""

        SpinBox = 0
        """Une boîte numérique, de ×0.01 à ×1000."""
        Slider = 1
        """Un curseur à échelle logarithmique, de ×0.01 à ×1000, par valeurs rondes, la valeur à sa droite."""
        Presets = 2
        """Une liste de vitesses toutes faites, de ×0.1 à ×100."""

    class ZoneStyle(Enum):
        """Les façons de démarquer les zones du panneau. Voir `setZoneStyle`."""

        Headings = 0
        """Un titre en gras ; en colonne, un espace avant le titre et le contenu en retrait ; en bande, des filets."""
        GroupBoxes = 1
        """Un cadre titré, `QGroupBox`, autour de chaque zone, en colonne comme en bande. Le défaut."""

    speedEditorChanged = Signal(SpeedEditor, arguments=["editor"])
    """Émis quand l'éditeur de la vitesse change, par `setSpeedEditor` ou par un clic sur son libellé.

    Args:
        editor: Le nouvel éditeur.
    """

    defaultsRestored = Signal()
    """Émis par `restoreDefaults`, après le retour du moteur à sa configuration et à ses paramètres par défaut.

    Une application y rétablit ce que le panneau ne connaît pas, comme les
    options d'affichage, à la manière de `QSimulabWindow`.
    """

    TickRates: Final[tuple[int, ...]] = (10, 30, 60, 120)
    """Les fréquences du tic, en hertz, que propose la liste « Tick » après l'élément « Fastest »."""

    DeliveryRates: Final[tuple[int, ...]] = (15, 30, 60)
    """Les fréquences de livraison, en hertz, que propose la liste « Delivery » après « Screen » et « Fastest »."""

    RefreshIntervalMs: Final[int] = 250
    """L'intervalle, en millisecondes, entre deux relectures de l'avancement et des mesures (`refreshMeasures`)."""

    @overload
    def __init__(self, parent: QWidget | None = None, /) -> None: ...

    @overload
    def __init__(self, engine: QSimulationEngine | None = None, parent: QWidget | None = None) -> None: ...

    def __init__(self, engine: QSimulationEngine | QWidget | None = None, parent: QWidget | None = None) -> None:
        """Construit un panneau qui pilote *engine*, ou un panneau inactif quand le parent vient seul.

        Comme `QLabel`, le constructeur a deux formes : ``QSimulationControlPanel(parent)`` et
        ``QSimulationControlPanel(engine, parent)``. Un premier argument qui est un widget est le
        parent. ``None`` en premier argument ne donne aucun moteur : ``QSimulationControlPanel(None)``
        est un panneau inactif, sans parent.

        Args:
            engine: Le moteur piloté, ou ``None`` pour un panneau inactif.
            parent: Le widget parent.

        Raises:
            TypeError: Si le parent est donné deux fois.
        """
        if isinstance(engine, QWidget):  # QSimulationControlPanel(parent), as QLabel(parent)
            if parent is not None:
                raise TypeError("QSimulationControlPanel(parent) prend le parent seul")
            engine, parent = None, engine
        super().__init__(parent)
        Panel = QSimulationControlPanel
        self.__engine: QSimulationEngine | None = None
        self.__view: QSimulationView[Any] | None = None
        self.__visibleBlocks: QSimulationControlPanel.Block = _DetailBlocks[Panel.Detail.Partial]
        self.__visibleSettings: QSimulationControlPanel.Setting = Panel.Setting.Speed
        self.__compactGroups: QSimulationControlPanel.CompactGroup = Panel.CompactGroup.Bars
        self.__colors: dict[QSimulationControlPanel.ColorRole, QColor] = {}
        self.__highLoadThreshold: float = 0.7
        self.__refreshRate: float = 0.0
        self.__refreshRateImposed: bool = False
        self.__screenWindow: QWindow | None = None
        self.__frameMeter: WindowMeter = WindowMeter()
        self.__frameCounter: QSimulationControlPanel._FrameCounter | None = None
        self.__bannerRole: QSimulationControlPanel.ColorRole | None = None
        self.__orientation: Qt.Orientation = Qt.Orientation.Vertical
        self.__zoneStyle: QSimulationControlPanel.ZoneStyle = Panel.ZoneStyle.GroupBoxes
        self.__maskLevel: int = 0
        self.__runButtonWidth: int = 0
        self.__bandSize: QSize = QSize()
        self.__bandMinimumWidth: int = 0
        self.__columnHeight: int = 0

        self.__banner: QLabel = QLabel()
        self.__errorSummary: QLabel = _wrappedLabel()
        self.__errorSummaryText: str = ""
        self.__errorText: QPlainTextEdit = QPlainTextEdit()

        self.__runButton: QToolButton = QToolButton()
        self.__stepButton: QToolButton = QToolButton()
        self.__resetButton: QToolButton = QToolButton()
        # The menu of Step: Step itself, then Tick.
        self.__stepMenu: QMenu = QMenu(self)
        self.__stepAction: QAction = QAction(self)
        self.__tickAction: QAction = QAction(self)
        # The menu of Reset: Reset itself, then Restore defaults.
        self.__resetMenu: QMenu = QMenu(self)
        self.__resetAction: QAction = QAction(self)
        self.__restoreDefaultsAction: QAction = QAction(self)
        # The configuration of the engine shown, that of a new engine without one.
        self.__config: EngineConfig = EngineConfig()

        # The simulated time and the step count change at every snapshot: labels of a fixed size, read on the timer.
        self.__snapshot: Snapshot[Any] | None = None
        self.__timeLabel: QMeasureLabel = _measureLabel()
        self.__stepsLabel: QMeasureLabel = _measureLabel()
        self.__effectiveSpeedLabel: QLabel = _valueLabel()

        self.__speedEditor: QSimulationControlPanel.SpeedEditor = Panel.SpeedEditor.SpinBox
        self.__speedLabel: QLabel = QLabel()
        self.__speedSpin: QDoubleSpinBox = QDoubleSpinBox()
        self.__speedSlider: QSlider = QSlider(Qt.Orientation.Horizontal)
        self.__speedSliderValue: QLabel = _valueLabel()
        self.__speedPresets: QComboBox = QComboBox()
        self.__speedEditors: QStackedWidget = QStackedWidget()
        self.__tickCombo: QComboBox = QComboBox()
        self.__deliveryCombo: QComboBox = QComboBox()
        # The tooltips without values, by title, summary and detail: a band that masks lays its buttons out again and
        # again, and a tooltip costs about a millisecond to compose.
        self.__composedToolTips: dict[tuple[str, str, str], str] = {}
        # What the tooltips of each setting say, when they were last written: unchanged, they are not written again.
        self.__settingToolTipKeys: dict[QSimulationControlPanel.Setting, tuple[object, ...]] = {}
        # Why a setting control is disabled, apart from its description; empty while it is enabled.
        self.__disabledReasons: dict[QWidget, str] = {}

        self.__simulationTitle: QLabel = QLabel()
        self.__settingsTitle: QLabel = QLabel()
        self.__engineTitle: QLabel = QLabel()
        self.__simulationFrame: QGroupBox = QGroupBox()
        self.__settingsFrame: QGroupBox = QGroupBox()
        self.__engineFrame: QGroupBox = QGroupBox()
        self.__loadBar: QSimulationControlPanel._LoadBar = QSimulationControlPanel._LoadBar()
        # True while Slots and Drawing exceed the processor time of the GUI thread: Other is then 0 for that reason.
        self.__otherClamped: bool = False
        self.__loadsForm: QFormLayout = QFormLayout()
        self.__stepRateLabel: QLabel = _valueLabel()
        self.__deliveryRateLabel: QLabel = _valueLabel()
        self.__frameRateLabel: QLabel = _valueLabel()
        self.__gapLabel: QLabel = _valueLabel()
        self.__ratesLine: QSimulationControlPanel._CompactLine = Panel._CompactLine()
        self.__flowLabel: QLabel = _valueLabel()
        self.__threadLabel: QLabel = _valueLabel()
        self.__timeStepLabel: QLabel = _valueLabel()
        self.__screenLabel: QLabel = _valueLabel()
        self.__fixedSpeedLabel: QLabel = _valueLabel()
        self.__fixedTickLabel: QLabel = _valueLabel()
        self.__fixedDeliveryLabel: QLabel = _valueLabel()
        self.__configurationLine: QSimulationControlPanel._CompactLine = Panel._CompactLine()

        self.__simulationForm: QFormLayout = QFormLayout()
        self.__settingsForm: QFormLayout = QFormLayout()
        self.__rateRows: list[tuple[QLabel, QLabel]] = []
        self.__configurationRows: list[tuple[QLabel, QLabel]] = []
        self.__fixedSettingRows: list[tuple[QSimulationControlPanel.Setting, QLabel, QLabel]] = []
        self.__informationPages: QSimulationControlPanel._InformationPages = Panel._InformationPages()
        self.__settingsZone: QWidget = QWidget()
        self.__engineZone: QWidget = QWidget()
        self.__engineBody: QWidget = QWidget()
        self.__runStateGroup: QWidget = QWidget()
        self.__simulationGroup: QWidget = QWidget()
        self.__simulationRule: QFrame = _rule()
        self.__settingsRule: QFrame = _rule()
        self.__engineRule: QFrame = _rule()
        self.__simulationBody: QWidget = QWidget()
        self.__settingsBody: QWidget = QWidget()
        self.__content: QWidget = QWidget()
        self.__scrollArea: QScrollArea = QScrollArea()

        self.__refreshTimer: QTimer = QTimer(self)
        self.__refreshTimer.timeout.connect(self.refreshMeasures)

        self.__buildLayout()
        for zone in (self.__simulationGroup, self.__settingsZone, self.__engineZone, self.__ratesLine,
                     self.__configurationLine):
            zone.installEventFilter(self)
        self.__runButton.clicked.connect(self.togglePause)
        self.__stepButton.clicked.connect(self.stepOnce)
        self.__stepAction.triggered.connect(self.stepOnce)
        self.__tickAction.triggered.connect(self.tickOnce)
        self.__resetButton.clicked.connect(self.reset)
        self.__resetAction.triggered.connect(self.reset)
        self.__restoreDefaultsAction.triggered.connect(self.restoreDefaults)
        self.__speedSpin.valueChanged.connect(self.applySpeed)
        self.__speedSlider.valueChanged.connect(self.__applySliderSpeed)
        self.__speedPresets.activated.connect(self.__applyPresetSpeed)
        self.__speedLabel.installEventFilter(self)
        self.__errorSummary.installEventFilter(self)
        self.__tickCombo.activated.connect(self.applyTickChoice)
        self.__deliveryCombo.activated.connect(self.applyDeliveryChoice)

        # Without a window yet, the screen is usually the primary one: the first show reads it again.
        self.__readRefreshRate(self.screen())
        self.__showSnapshotFields()
        self.setEngine(engine)
        self.__applyLayoutOptions()
        self.refreshMeasures()
        self.__refreshTimer.start(self.RefreshIntervalMs)

    # ====== API moteur ======

    def engine(self) -> QSimulationEngine | None:
        """Le moteur piloté, ou ``None`` pour un panneau inactif.

        Par défaut : le moteur passé au constructeur.
        """
        return self.__engine

    @Slot(object)
    def setEngine(self, engine: QSimulationEngine | None) -> None:
        """Pilote *engine* à la place du moteur courant.

        Le panneau ne possède pas le moteur : il se déconnecte seulement de
        l'ancien. La configuration affichée reprend aussitôt celle du
        nouveau (`showConfig`), ou celle d'un moteur neuf sans moteur, et
        une erreur en cours s'affiche. Un moteur détruit rend le panneau
        inactif, comme `setEngine` avec ``None`` : au plus tard à la relecture
        suivante des mesures, ou dès la commande suivante.

        Args:
            engine: Le moteur à piloter, ou ``None`` pour rendre le panneau inactif.
        """
        if engine is self.__engine:
            return
        if self.__liveEngine() is not None:
            assert self.__engine is not None
            self.__engine.runStateChanged.disconnect(self.showRunState)
            self.__engine.snapshotReady.disconnect(self.showSnapshot)
            self.__engine.errorOccurred.disconnect(self.showError)
            self.__engine.configChanged.disconnect(self.showConfig)
            self.__engine.shutDownChanged.disconnect(self.__updateControls)
            self.__engine.simulationFinished.disconnect(self.__updateControls)
            self.__engine.simulationReset.disconnect(self.__updateControls)
        self.__engine = engine
        self.__setErrorText("")
        if engine is not None:
            engine.runStateChanged.connect(self.showRunState)
            engine.snapshotReady.connect(self.showSnapshot)
            engine.errorOccurred.connect(self.showError)
            engine.configChanged.connect(self.showConfig)
            engine.shutDownChanged.connect(self.__updateControls)
            # A finished simulation ignores Start and Step until a reset: the buttons follow.
            engine.simulationFinished.connect(self.__updateControls)
            engine.simulationReset.connect(self.__updateControls)
            if engine.runState() is QSimulationEngine.RunState.Error:
                self.__setErrorText(engine.errorMessage())
        self.__snapshot = engine.lastSnapshot() if engine is not None else None
        self.showConfig(engine.config() if engine is not None else EngineConfig())
        self.refreshMeasures()

    # ====== API vue ======

    def view(self) -> QSimulationView[Any] | None:
        """La vue dont le panneau compte les images, ou ``None`` si aucune ou si elle a été détruite.

        Par défaut : ``None``.
        """
        view = self.__view
        return view if view is not None and shiboken6.isValid(view) else None

    @Slot(object)
    def setView(self, view: QSimulationView[Any] | None) -> None:
        """Compte les images dessinées par *view*, à la place de celles de la vue courante.

        Le panneau lit alors le compteur d'images de *view*, relié à son
        signal `QSimulationView.framePainted`. Une vue n'a qu'un compteur :
        les panneaux qui la comptent le lisent tous, et affichent donc les
        mêmes valeurs. Le panneau ne possède pas la vue. Une vue détruite ne
        fait plus rien compter, et `setView` en change sans erreur. Une vue
        d'une autre nature se relie à la main à `countFrame`.

        Args:
            view: La vue dont compter les images, ou ``None`` pour n'en compter aucune.
        """
        if view is self.__view:
            return
        self.__view = view
        self.__frameCounter = QSimulationControlPanel._FrameCounter.forView(view) if view is not None else None

    # ====== API contenu ======

    def visibleBlocks(self) -> QSimulationControlPanel.Block:
        """Les blocs affichés.

        Par défaut : ceux de `Detail.Partial`, ``Block.Simulation | Block.EffectiveSpeed | Block.Loads``.
        """
        return self.__visibleBlocks

    @Slot(Block)
    def setVisibleBlocks(self, blocks: QSimulationControlPanel.Block) -> None:
        self.__visibleBlocks = blocks
        self.__applyLayoutOptions()

    def detail(self) -> QSimulationControlPanel.Detail | None:
        """Le niveau de contenu affiché, ou ``None`` si les blocs et les réglages affichés n'en forment aucun.

        Un niveau n'est rendu que si les blocs et les réglages modifiables
        sont tous deux les siens : `setDetail` le rétablirait sans rien
        changer.

        Par défaut : `Detail.Partial`.
        """
        for detail, blocks in _DetailBlocks.items():
            if blocks == self.__visibleBlocks and _DetailSettings[detail] == self.__visibleSettings:
                return detail
        return None

    @Slot(Detail)
    def setDetail(self, detail: QSimulationControlPanel.Detail) -> None:
        """Affiche les blocs et les réglages modifiables du niveau de contenu *detail*, et eux seuls.

        `setVisibleBlocks` et `setVisibleSettings`, appelés ensuite,
        retouchent ce choix ; `detail` rend alors ``None``.

        Args:
            detail: Le niveau de contenu.
        """
        self.__visibleBlocks = _DetailBlocks[detail]
        self.__visibleSettings = _DetailSettings[detail]
        self.__applyLayoutOptions()

    def visibleSettings(self) -> QSimulationControlPanel.Setting:
        """Les réglages modifiables affichés ; les autres passent en lecture seule dans la configuration.

        `setDetail` les règle aussi, avec les blocs : `setVisibleSettings`
        retouche ensuite son choix.

        Par défaut : `Setting.Speed`, celui de `Detail.Partial`.
        """
        return self.__visibleSettings

    @Slot(Setting)
    def setVisibleSettings(self, settings: QSimulationControlPanel.Setting) -> None:
        self.__visibleSettings = settings
        self.__applyLayoutOptions()

    def speedEditor(self) -> QSimulationControlPanel.SpeedEditor:
        """L'éditeur de la vitesse ; un clic sur son libellé passe au suivant.

        Par défaut : `SpeedEditor.SpinBox`.
        """
        return self.__speedEditor

    @Slot(SpeedEditor)
    def setSpeedEditor(self, editor: QSimulationControlPanel.SpeedEditor) -> None:
        if editor is self.__speedEditor:
            return
        self.__speedEditor = editor
        self.__applyLayoutOptions()
        self.speedEditorChanged.emit(editor)

    # ====== API disposition ======

    def orientation(self) -> Qt.Orientation:
        """La disposition du panneau : une colonne, ou une bande horizontale.

        Par défaut : `Qt.Orientation.Vertical`.
        """
        return self.__orientation

    @Slot(Qt.Orientation)
    def setOrientation(self, orientation: Qt.Orientation) -> None:
        if orientation == self.__orientation:
            return
        self.__orientation = orientation
        self.__applyLayoutOptions()

    def zoneStyle(self) -> QSimulationControlPanel.ZoneStyle:
        """La façon de démarquer les zones : des titres, ou des cadres titrés.

        Par défaut : `ZoneStyle.GroupBoxes`.
        """
        return self.__zoneStyle

    @Slot(ZoneStyle)
    def setZoneStyle(self, style: QSimulationControlPanel.ZoneStyle) -> None:
        if style is self.__zoneStyle:
            return
        self.__zoneStyle = style
        self.__applyLayoutOptions()

    # ====== API compacité ======

    def compactGroups(self) -> QSimulationControlPanel.CompactGroup:
        """Les groupes d'éléments resserrés.

        Par défaut : `CompactGroup.Bars`.
        """
        return self.__compactGroups

    @Slot(CompactGroup)
    def setCompactGroups(self, groups: QSimulationControlPanel.CompactGroup) -> None:
        self.__compactGroups = groups
        self.__applyLayoutOptions()

    def isCompact(self) -> bool:
        """Vrai si tous les groupes sont resserrés.

        Par défaut : ``False``.
        """
        return self.__compactGroups == _AllCompactGroups

    @Slot(bool)
    def setCompact(self, compact: bool) -> None:
        """Resserre tous les groupes, ou aucun.

        Args:
            compact: Vrai pour resserrer tous les groupes, faux pour n'en resserrer aucun.
        """
        self.setCompactGroups(_AllCompactGroups if compact else QSimulationControlPanel.CompactGroup(0))

    # ====== API couleurs ======

    def color(self, role: QSimulationControlPanel.ColorRole) -> QColor:
        """Rend la couleur du rôle *role*.

        Par défaut : une couleur choisie selon le thème, clair ou sombre, de la palette du panneau.
        """
        color = self.__colors.get(role)
        if color is not None:
            return QColor(color)
        if role is QSimulationControlPanel.ColorRole.Inactive:
            return self.palette().color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Button)
        return _defaultColor(role, _isDark(self.palette()))

    @Slot(ColorRole, QColor)
    def setColor(self, role: QSimulationControlPanel.ColorRole, color: QColor) -> None:
        """Fixe la couleur du rôle *role*.

        Args:
            role: Le rôle à colorer.
            color: La nouvelle couleur ; une couleur invalide, ``QColor()``, rétablit celle par défaut.
        """
        if color.isValid():
            self.__colors[role] = QColor(color)
        else:
            self.__colors.pop(role, None)
        self.__applyColors()

    def highLoadThreshold(self) -> float:
        """La charge, de 0 à 1, à partir de laquelle elle est élevée ; 1 vaut un cœur du processeur.

        Par défaut : ``0.7``.
        """
        return self.__highLoadThreshold

    @Slot(float)
    def setHighLoadThreshold(self, threshold: float) -> None:
        """Fixe la charge à partir de laquelle elle est élevée.

        Args:
            threshold: La charge, dans ]0, 1].

        Raises:
            ValueError: Si *threshold* est hors de ]0, 1].
        """
        if not 0.0 < threshold <= 1.0:
            raise ValueError(f"high load threshold out of (0, 1]: {threshold}")
        self.__highLoadThreshold = threshold
        self.__loadBar.setWarningThreshold(threshold)
        self.__applyLoadLevel()

    # ====== API écran ======

    def refreshRate(self) -> float:
        """La fréquence de l'écran, en hertz, que propose l'élément « Screen » de la livraison ; ``0`` si inconnue.

        À ``0``, la liste de la livraison n'a pas d'élément « Screen ». Une valeur
        négative vaut ``0``.

        Par défaut : la fréquence de l'écran de la fenêtre du panneau, relue à chaque changement d'écran.
        """
        return self.__refreshRate

    @Slot(float)
    def setRefreshRate(self, hertz: float) -> None:
        """Impose la fréquence de l'écran : le panneau cesse de suivre son écran.

        Args:
            hertz: La fréquence, en hertz ; ``0`` ou moins pour une fréquence inconnue.
        """
        self.__refreshRateImposed = True
        self.__applyRefreshRate(hertz)

    # ====== API commandes ======

    @Slot()
    def togglePause(self) -> None:
        """Démarre ou arrête le moteur, selon son état de marche."""
        engine = self.__liveEngine()
        if engine is not None:
            engine.togglePause()

    @Slot()
    def stepOnce(self) -> None:
        """Demande un seul pas au moteur, s'il est arrêté."""
        engine = self.__liveEngine()
        if engine is not None:
            engine.stepOnce()

    @Slot()
    def tickOnce(self) -> None:
        """Demande un tic au moteur, s'il est arrêté : les pas que la vitesse et la période du tic demandent.

        Voir `QSimulationEngine.tickOnce`. En ralenti, un tic peut ne
        calculer aucun pas.
        """
        engine = self.__liveEngine()
        if engine is not None:
            engine.tickOnce()

    @Slot()
    def reset(self) -> None:
        """Réinitialise le moteur et sa simulation, avec les réglages actuels.

        La simulation revient à son état initial, le temps et le nombre de
        pas à zéro. Les réglages changés depuis sa construction restent :
        les paramètres de la simulation et la configuration du moteur.
        `restoreDefaults` les rétablit aussi.
        """
        engine = self.__liveEngine()
        if engine is not None:
            engine.reset()

    @Slot()
    def restoreDefaults(self) -> None:
        """Rétablit la configuration et les paramètres par défaut du moteur, puis l'état initial.

        Le panneau appelle `QSimulationEngine.restoreDefaults`, puis émet
        `defaultsRestored`. Sans moteur, ou après
        `QSimulationEngine.shutdown`, rien ne se passe.
        """
        engine = self.__liveEngine()
        if engine is None or engine.isShutDown():
            return
        engine.restoreDefaults()
        self.defaultsRestored.emit()

    @Slot(float)
    def applySpeed(self, factor: float) -> None:
        """Transmet au moteur la vitesse *factor*."""
        engine = self.__liveEngine()
        if engine is not None:
            engine.setSpeed(factor)

    @Slot(int)
    def applyTickChoice(self, index: int) -> None:
        """Transmet au moteur la période du tic choisie dans la liste, à la position *index*."""
        engine = self.__liveEngine()
        if engine is not None and 0 <= index < self.__tickCombo.count():
            engine.setTickPeriod(self.__tickCombo.itemData(index))

    @Slot(int)
    def applyDeliveryChoice(self, index: int) -> None:
        """Transmet au moteur la période de livraison choisie dans la liste, à la position *index*."""
        engine = self.__liveEngine()
        if engine is not None and 0 <= index < self.__deliveryCombo.count():
            engine.setDeliveryPeriod(self.__deliveryCombo.itemData(index))

    # ====== API affichage ======

    @Slot(QSimulationEngine.RunState)
    def showRunState(self, runState: QSimulationEngine.RunState) -> None:
        """Met à jour l'état de marche affiché et les contrôles permis."""
        if runState is not QSimulationEngine.RunState.Error:
            self.__setErrorText("")
        self.__updateControls()
        self.refreshMeasures()

    @Slot(EngineConfig)
    def showConfig(self, config: EngineConfig) -> None:
        """Affiche la configuration du moteur *config* : vitesse, périodes et flux.

        Le panneau la reçoit de `QSimulationEngine.configChanged`. Les
        contrôles qui en dépendent suivent : la vitesse se grise au tic le
        plus rapide, par exemple.
        """
        self.__config = config
        self.__loadSettings()
        self.__updateControls()
        self.__showConfiguration()
        self.__showLoadNote()
        self.__applyLoadLevel()

    @Slot(Snapshot)
    def showSnapshot(self, snapshot: Snapshot[Any]) -> None:
        """Retient l'instantané reçu et met à jour le bandeau.

        En marche, le temps simulé et le nombre de pas suivent au prochain
        rafraîchissement (`refreshMeasures`). Hors de la marche, et pour
        l'instantané final, ils s'affichent aussitôt : après un pas, une
        réinitialisation ou la fin de la simulation.
        """
        self.__snapshot = snapshot
        engine = self.__liveEngine()
        if engine is None or engine.runState() is not QSimulationEngine.RunState.Running or snapshot.finished:
            self.__showSnapshotFields()
        self.__showBanner()

    @Slot(str)
    def showError(self, message: str) -> None:
        """Affiche une erreur de la simulation : un résumé sous le bandeau, et la trace *message*."""
        self.__setErrorText(message)
        self.__updateControls()

    @Slot(float)
    def countFrame(self, seconds: float) -> None:
        """Compte une image dessinée par une vue reliée à la main, dont le dessin a duré *seconds* secondes.

        Ces images ne s'affichent que sans vue de `setView` : une telle vue a son propre compteur.
        """
        self.__frameMeter.add(seconds)

    @Slot()
    def refreshMeasures(self) -> None:
        """Met à jour l'avancement, les cadences et les charges.

        L'avancement, le temps simulé et le nombre de pas, est celui du
        dernier instantané reçu. Les cadences et les charges affichent « — »
        hors de la marche et avant la première mesure.
        """
        self.__showSnapshotFields()
        frames = self.__frames()
        frames.add(0.0, 0)
        engine = self.__liveEngine()
        self.__showConfiguration()
        running = engine is not None and engine.runState() is QSimulationEngine.RunState.Running
        snapshot = engine.lastSnapshot() if engine is not None else None
        if not running or snapshot is None or snapshot.stepsPerSecond == 0.0:
            for label in (self.__stepRateLabel, self.__deliveryRateLabel, self.__frameRateLabel, self.__gapLabel,
                          self.__effectiveSpeedLabel):
                label.setText(_Dash)
            self.__loadBar.clearValues()
            self.__otherClamped = False
            self.__ratesLine.setText(_Dash)
            self.__showLoadNote()
            self.__applyLoadLevel()
            return
        assert engine is not None
        expected = _Dash
        config = self.__config
        if config.tickPeriod > 0 and config.deliveryPolicy is not QSimulationEngine.DeliveryPolicy.Lockstep:
            expected = self.__number(config.speed / snapshot.dt, 0)
        stepRate = self.__number(snapshot.stepsPerSecond, 0)
        deliveryRate = engine.deliveryRate()
        gap = self.__number(snapshot.stepsPerSecond / deliveryRate, 1) if deliveryRate > 0.0 else _Dash
        self.__stepRateLabel.setText(self.tr("%1 (expected %2)").replace("%1", stepRate).replace("%2", expected))
        self.__deliveryRateLabel.setText(self.__number(deliveryRate, 0))
        self.__frameRateLabel.setText(self.__number(frames.rate, 0))
        self.__gapLabel.setText(gap)
        self.__ratesLine.setText(self.tr("%1 steps/s · %2 snapshots/s · %3 frames/s")
                                 .replace("%1", stepRate).replace("%2", self.__number(deliveryRate, 0))
                                 .replace("%3", self.__number(frames.rate, 0)))
        self.__effectiveSpeedLabel.setText(self.__speedText(snapshot.stepsPerSecond * snapshot.dt))
        attributed = engine.deliveryLoad() + frames.load
        if not engine.isThreaded():
            # Without a thread of its own, the engine computes and copies in the GUI thread too.
            attributed += snapshot.computeLoad + snapshot.copyLoad
        meter = QThreadLoadMeter.forCurrentThread()
        measured = meter.hasMeasure()
        # The other parts are wall time, the thread load processor time: a wait for the lock may tip it below 0.
        rest = meter.load() - attributed if measured else 0.0
        self.__otherClamped = rest < -_OtherClampTolerance
        self.__loadBar.setMeasuringText(_OtherLoadIndex, "" if measured else self.tr("measuring…"))
        self.__loadBar.setValues([snapshot.computeLoad, snapshot.copyLoad, engine.deliveryLoad(), frames.load,
                                  max(rest, 0.0)])
        self.__showLoadNote()
        self.__applyLoadLevel()

    # ====== taille ======

    @override
    def sizeHint(self) -> QSize:
        """Rend la taille du panneau quand rien n'est masqué.

        En colonne, c'est la largeur du panneau et la hauteur de la colonne
        entière, que le panneau prend s'il a la place. En bande, c'est la
        largeur et la hauteur de tous les groupes affichés.
        """
        if self.__orientation is Qt.Orientation.Horizontal:
            return QSize(self.__bandSize)
        # A scroll area caps its own hint: the panel asks for its whole content instead, the information pages
        # one under another (__fitSize), whether they show so or one at a time.
        return QSize(self.__scrollArea.minimumWidth(), self.__columnHeight)

    @override
    def minimumSizeHint(self) -> QSize:
        """Rend la plus petite taille du panneau.

        En bande, c'est la largeur qui reste quand tout ce qui peut l'être
        est masqué, et la hauteur de la bande entière.
        """
        if self.__orientation is Qt.Orientation.Horizontal:
            return QSize(self.__bandMinimumWidth, self.__bandSize.height())
        return super().minimumSizeHint()

    # ====== événements ======

    @override
    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        kind = event.type()
        if kind in (QEvent.Type.FontChange, QEvent.Type.StyleChange):
            # The width of a tooltip depends on the font of the tooltips.
            self.__composedToolTips.clear()
            self.__settingToolTipKeys.clear()
            self.__applyLayoutOptions()
        elif kind is QEvent.Type.LocaleChange:
            # The numbers follow the locale of the panel: the lists, the templates and the values are written again.
            for index in range(self.__speedPresets.count()):
                self.__speedPresets.setItemText(index, self.__speedText(self.__speedPresets.itemData(index)))
            self.__fillDeliveryCombo()
            self.showConfig(self.__config)
            self.__applyLayoutOptions()
            self.refreshMeasures()
        elif kind is QEvent.Type.PaletteChange:
            self.__applyColors()

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        # The tooltip of a zone or of a compact line is composed on demand: its values change several times per
        # second, and a tooltip costs about a millisecond to compose.
        if (watched is self.__speedLabel and event.type() == QEvent.Type.MouseButtonRelease
                and isinstance(event, QMouseEvent) and event.button() is Qt.MouseButton.LeftButton):
            editors = list(QSimulationControlPanel.SpeedEditor)
            self.setSpeedEditor(editors[(editors.index(self.__speedEditor) + 1) % len(editors)])
            return True
        if watched is self.__errorSummary and event.type() == QEvent.Type.Resize:
            self.__showErrorSummary()
        zones = (self.__simulationGroup, self.__settingsZone, self.__engineZone, self.__ratesLine,
                 self.__configurationLine)
        if event.type() == QEvent.Type.ToolTip and watched in zones and isinstance(event, QHelpEvent):
            assert isinstance(watched, QWidget)
            QToolTip.showText(event.globalPos(), self.__zoneToolTip(watched), watched)
            return True
        return super().eventFilter(watched, event)

    @override
    def showEvent(self, event: QShowEvent) -> None:
        # Polishing on show may change fonts and margins: refit once shown.
        super().showEvent(event)
        self.__watchScreen()
        self.__fitSize()

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self.__orientation is Qt.Orientation.Horizontal:
            self.__applyMask(event.size().width())
        else:
            self.__applyColumnHeight()

    # ====== privé ======

    class _LoadBar(QSegmentedBar):
        """Barre de la charge : son infobulle finit par une note, puis par la description des parts et des mesures.

        Une part en cours de mesure s'écrit avec un texte à elle
        (`setMeasuringText`), au lieu de sa valeur, dans l'infobulle.
        """

        def __init__(self) -> None:
            """Construit une barre sans segment, sans note et sans description des parts ni des mesures."""
            super().__init__()
            self.__note: str = ""
            self.__partsHeading: str = ""
            self.__partDescriptions: list[str] = []
            self.__measuresHeading: str = ""
            self.__measureDescriptions: list[tuple[str, str]] = []
            self.__measuringTexts: dict[int, str] = {}

        def note(self) -> str:
            """La note ajoutée à la fin de l'infobulle, une ligne par paragraphe ; vide pour aucune."""
            return self.__note

        @Slot(str)
        def setNote(self, note: str) -> None:
            self.__note = note

        def partDescriptions(self) -> list[str]:
            """Ce que compte chaque part, une description par segment, dans l'ordre ; vide pour aucune."""
            return list(self.__partDescriptions)

        @Slot(str, list)
        def setPartDescriptions(self, heading: str, descriptions: list[str]) -> None:
            """Fixe ce que compte chaque part, sous un titre, à la fin de l'infobulle.

            Args:
                heading: Le titre des descriptions.
                descriptions: Une description par segment, dans l'ordre.
            """
            self.__partsHeading = heading
            self.__partDescriptions = list(descriptions)

        def measureDescriptions(self) -> list[tuple[str, str]]:
            """Ce que dit chaque mesure de la note, un couple nom et description par mesure ; vide pour aucune."""
            return list(self.__measureDescriptions)

        @Slot(str, list)
        def setMeasureDescriptions(self, heading: str, descriptions: list[tuple[str, str]]) -> None:
            """Fixe ce que dit chaque mesure de la note, sous un titre, après ce que compte chaque part.

            Args:
                heading: Le titre des descriptions.
                descriptions: Un couple nom et description par mesure, dans l'ordre de la note.
            """
            self.__measuresHeading = heading
            self.__measureDescriptions = list(descriptions)

        def measuringText(self, index: int) -> str:
            """Le texte du segment *index* pendant sa mesure ; vide quand il est mesuré."""
            return self.__measuringTexts.get(index, "")

        @Slot(int, str)
        def setMeasuringText(self, index: int, text: str) -> None:
            """Fixe le texte du segment *index* pendant sa mesure, à la place de sa valeur ; vide quand il est mesuré.

            Args:
                index: L'index du segment.
                text: Le texte, comme « measuring… », ou vide.
            """
            self.__measuringTexts[index] = text

        @override
        def segmentText(self, index: int) -> str:
            text = self.__measuringTexts.get(index, "")
            return text if text and self.hasValues() else super().segmentText(index)

        @override
        def toolTipText(self) -> str:
            text = super().toolTipText()
            text += "".join(f"<p>{html.escape(line)}</p>" for line in self.__note.splitlines())
            parts = [(self.segmentName(index), description)
                     for index, description in enumerate(self.__partDescriptions) if index < self.count()]
            for heading, rows in ((self.__partsHeading, parts), (self.__measuresHeading, self.__measureDescriptions)):
                if rows:
                    cells = "".join(f"<tr><td><b>{html.escape(name)}</b></td><td>{html.escape(description)}</td></tr>"
                                    for name, description in rows)
                    text += (f"<p><b>{html.escape(heading)}</b></p>"
                             f'<table cellspacing="0" cellpadding="2">{cells}</table>')
            return text

    class _CompactLine(QLabel):
        """Texte court d'un bloc compact, à la ligne au besoin, dont la largeur ne dépend jamais du texte courant.

        Sa largeur minimale, fixée par `QWidget.setMinimumWidth`, et sa
        largeur naturelle, fixée par `setTemplate`, viennent de modèles :
        le texte le plus long attendu, en partie ou en entier. Le modèle
        entier fixe aussi la hauteur qu'une bande lui réserve
        (`reservedHeight`).

        Le texte tient des parties séparées par « · ». Il ne passe à la ligne
        qu'entre deux parties, après le « · », jamais au milieu d'une partie
        (`setText`).
        """

        def __init__(self) -> None:
            """Construit une ligne vide, à la ligne au besoin, sans modèle : de largeur naturelle nulle."""
            super().__init__()
            self.setWordWrap(True)
            self.__template: str = ""

        def naturalWidth(self) -> int:
            """La largeur que la ligne prend quand la place le permet, au moins sa largeur minimale."""
            # A little room for the rounding of a wrapped text: the whole template stays on one row.
            natural = self.fontMetrics().horizontalAdvance(self.__template) + 1 if self.__template else 0
            return max(natural, self.minimumWidth())

        @Slot(str)
        def setTemplate(self, template: str) -> None:
            """Fixe le texte le plus long attendu, entier : sa largeur est la largeur naturelle de la ligne."""
            self.__template = _wholeParts(template)
            self.updateGeometry()

        def reservedHeight(self) -> int:
            """La hauteur du modèle à la largeur minimale : la ligne y tient toutes ses rangées, quel que soit le texte.

            Une partie du texte n'est jamais plus large que celle du modèle à
            sa place : à la même largeur, le texte prend au plus les rangées
            du modèle.
            """
            bounds = QRect(0, 0, self.minimumWidth(), _MaxWidgetSize)
            height = self.fontMetrics().boundingRect(bounds, int(Qt.TextFlag.TextWordWrap), self.__template).height()
            return max(height, self.minimumSizeHint().height())

        @override
        @Slot(str)
        def setText(self, text: str) -> None:
            """Affiche *text*, qui ne passe à la ligne qu'entre ses parties, après leur « · »."""
            super().setText(_wholeParts(text))

        @override
        def sizeHint(self) -> QSize:
            width = self.naturalWidth()
            return QSize(width, self.heightForWidth(width))

    class _FrameCounter(QObject):
        """Compteur des images d'une vue, unique par vue : les panneaux qui la comptent le lisent tous.

        Enfant de la vue, il disparaît avec elle.
        """

        def __init__(self, view: QSimulationView[Any]) -> None:
            """Construit le compteur de *view*, qui en devient le parent, et le relie à son signal d'image dessinée."""
            super().__init__(view)
            self.__meter: WindowMeter = WindowMeter()
            view.framePainted.connect(self.countFrame)

        @staticmethod
        def forView(view: QSimulationView[Any]) -> QSimulationControlPanel._FrameCounter:
            """Le compteur de *view*, créé par le premier panneau qui la compte."""
            Counter = QSimulationControlPanel._FrameCounter
            counter = view.findChild(Counter, "", Qt.FindChildOption.FindDirectChildrenOnly)
            return counter if isinstance(counter, Counter) else Counter(view)

        def meter(self) -> WindowMeter:
            """La mesure des images de la vue : leur cadence et la part du temps passée à les dessiner."""
            return self.__meter

        @Slot(float)
        def countFrame(self, seconds: float) -> None:
            """Compte une image de la vue, dont le dessin a duré *seconds* secondes."""
            self.__meter.add(seconds)

    class _PageMarker(QAbstractButton):
        """Repère d'une page des informations : une pastille cochable, aux couleurs de la palette.

        La pastille de la page affichée prend la couleur de surbrillance ;
        les autres, celle du texte atténué. Au survol, elle prend la
        surbrillance à demi transparente ; avec le focus du clavier, un
        anneau de surbrillance l'entoure.
        """

        def __init__(self) -> None:
            """Construit un repère cochable, qui prend le focus au clavier comme au clic."""
            super().__init__()
            self.setCheckable(True)
            self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setAttribute(Qt.WidgetAttribute.WA_Hover)

        @override
        def sizeHint(self) -> QSize:
            extent = self.__diameter() + 2 * _MarkerMargin
            return QSize(extent, extent)

        @override
        def minimumSizeHint(self) -> QSize:
            return self.sizeHint()

        @override
        def paintEvent(self, event: QPaintEvent) -> None:
            palette = self.palette()
            group = QPalette.ColorGroup.Active if self.isEnabled() else QPalette.ColorGroup.Disabled
            highlight = palette.color(group, QPalette.ColorRole.Highlight)
            fill = palette.color(group, QPalette.ColorRole.PlaceholderText)
            if self.isChecked():
                fill = highlight
            elif self.underMouse():
                fill = QColor(highlight)
                fill.setAlphaF(0.5)
            radius = self.__diameter() / 2.0
            center = QRectF(self.rect()).center()
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill)
            painter.drawEllipse(center, radius, radius)
            if self.hasFocus():
                painter.setPen(QPen(highlight, 1.5))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(center, radius + 2.0, radius + 2.0)
            painter.end()

        def __diameter(self) -> int:
            # The dot follows the font: about half the height of a line of text.
            return max(_MinimumMarkerDiameter, round(self.fontMetrics().height() * 0.5))

    class _InformationPages(QWidget):
        """Les informations sous la charge : toutes les pages quand la place le permet, sinon par pages.

        Une page montre au plus trois informations, l'une sous l'autre. Dans
        une bande, quand la largeur suffit à toutes les pages, trois au plus,
        elles se suivent en colonnes ; la taille idéale est celle des
        colonnes, de même hauteur que la taille minimale. Une bande tasse ses
        pages à gauche, chacune à sa largeur naturelle, et laisse à droite la
        largeur de trop, comme une colonne laisse dessous la hauteur de trop.
        Quand la largeur manque, la dernière page cède la première, jusqu'à
        sa largeur minimale, puis celle d'avant. Dans une colonne, elles se
        suivent l'une sous l'autre quand le panneau le permet (`setSpread`),
        d'après la hauteur visible ; la taille idéale est celle des pages
        empilées. Sinon, une seule paraît, dans un `QStackedWidget`, et des
        repères, un par page, mènent aux autres : dessous dans une colonne,
        juste à droite dans une bande. La taille minimale est celle d'une
        page et de ses repères.
        """

        def __init__(self) -> None:
            """Construit des pages vides."""
            super().__init__()
            self.__rows: list[list[tuple[QLabel | None, QWidget]]] = []
            self.__pages: list[QWidget] = []
            self.__markers: list[QSimulationControlPanel._PageMarker] = []
            self.__markerGroup: QButtonGroup = QButtonGroup(self)
            self.__currentPage: int = 0
            self.__orientation: Qt.Orientation = Qt.Orientation.Vertical
            self.__spreadAllowed: bool = True
            self.__arranging: bool = False
            # The pages in the columns, in their order: never read back from the layout.
            self.__columnPages: list[QWidget] = []
            self.__spacing: int = -1
            self.__stack: QStackedWidget = QStackedWidget()
            self.__columns: QWidget = QWidget()
            self.__markerBar: QWidget = QWidget()
            columns = QBoxLayout(QBoxLayout.Direction.LeftToRight, self.__columns)
            columns.setContentsMargins(0, 0, 0, 0)
            markerLayout = QBoxLayout(QBoxLayout.Direction.LeftToRight, self.__markerBar)
            markerLayout.setContentsMargins(0, 0, 0, 0)
            markerLayout.setSpacing(0)
            layout = QBoxLayout(QBoxLayout.Direction.TopToBottom, self)
            layout.setContentsMargins(0, 0, 0, 0)
            # The hints of this widget are its own: its layout never imposes a minimum size on it.
            layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
            # In a column, a page takes the room it gets. In a band, the pages and their markers keep to the left at
            # their natural width, and the room to spare goes after them (setOrientation).
            layout.addWidget(self.__stack, 1)
            layout.addWidget(self.__columns, 1)
            layout.addWidget(self.__markerBar)
            layout.addStretch(0)
            self.__columns.hide()
            self.__markerBar.hide()
            self.__markerGroup.idClicked.connect(self.setCurrentPage)
            self.setOrientation(Qt.Orientation.Vertical)

        def adopt(self, widgets: list[QWidget]) -> None:
            """Prend *widgets* pour enfants, cachés : ils suivent la police et la palette des pages."""
            for widget in widgets:
                widget.setParent(self)
                widget.hide()

        def setPages(self, pages: list[list[tuple[QLabel | None, QWidget]]]) -> None:
            """Range les informations de *pages*, des paires « nom, valeur », une liste par page.

            Un nom ``None`` étend la valeur sur toute la ligne. Les widgets des
            informations retirées restent enfants des pages, cachés. Rien ne
            change si les pages sont les mêmes.
            """
            if _sameRows(pages, self.__rows):
                return
            self.adopt([widget for rows in self.__rows for row in rows for widget in row if widget is not None])
            for page in self.__pages:
                page.setParent(None)
                page.deleteLater()
            self.__rows = [list(rows) for rows in pages]
            self.__pages = []
            for rows in self.__rows:
                # A child at once: its names take the font of the pages before they are measured (__alignNames).
                page = QWidget(self)
                form = QFormLayout(page)
                form.setContentsMargins(0, 0, 0, 0)
                form.setSpacing(self.__spacing)
                for name, field in rows:
                    if name is None:
                        form.addRow(field)
                    else:
                        form.addRow(name, field)
                        name.show()
                    field.show()
                self.__pages.append(page)
            self.__buildMarkers()
            self.__currentPage = min(self.__currentPage, max(len(self.__pages) - 1, 0))
            self.__arrange()
            self.updateGeometry()

        def pageRows(self) -> list[list[tuple[QLabel | None, QWidget]]]:
            """Les informations de chaque page, des paires « nom, valeur », comme `setPages` les a reçues."""
            return [list(rows) for rows in self.__rows]

        def pageCount(self) -> int:
            """Le nombre de pages, ``0`` sans information."""
            return len(self.__pages)

        def markers(self) -> list[QAbstractButton]:
            """Les repères des pages, un par page, dans l'ordre des pages."""
            return list(self.__markers[:len(self.__pages)])

        def currentPage(self) -> int:
            """La page affichée quand les pages ne tiennent pas côte à côte."""
            return self.__currentPage

        @Slot(int)
        def setCurrentPage(self, index: int) -> None:
            if not 0 <= index < len(self.__pages):
                return
            self.__currentPage = index
            page = self.__pages[index]
            if self.__stack.indexOf(page) >= 0:
                self.__stack.setCurrentWidget(page)
            self.__markers[index].setChecked(True)

        def isSideBySide(self) -> bool:
            """Vrai si toutes les pages se suivent, en colonnes ou l'une sous l'autre, faute de quoi une seule paraît."""
            return bool(self.__pages) and self.__pages[0].parentWidget() is self.__columns

        def isSpreadAllowed(self) -> bool:
            """Vrai si, dans une colonne, les pages peuvent se suivre l'une sous l'autre."""
            return self.__spreadAllowed

        def setSpread(self, allowed: bool) -> None:
            """Permet ou non, dans une colonne, que les pages se suivent l'une sous l'autre.

            Le panneau en décide d'après la hauteur visible. Sans effet dans
            une bande, où la largeur décide.
            """
            if allowed == self.__spreadAllowed:
                return
            self.__spreadAllowed = allowed
            self.__arrange()
            self.updateGeometry()

        @Slot(Qt.Orientation)
        def setOrientation(self, orientation: Qt.Orientation) -> None:
            """Place les repères dessous, en colonne, ou à droite, en bande."""
            self.__orientation = orientation
            horizontal = orientation is Qt.Orientation.Horizontal
            layout = self.layout()
            markerLayout = self.__markerBar.layout()
            assert isinstance(layout, QBoxLayout) and isinstance(markerLayout, QBoxLayout)
            layout.setDirection(QBoxLayout.Direction.LeftToRight if horizontal else QBoxLayout.Direction.TopToBottom)
            columns = self.__columns.layout()
            assert isinstance(columns, QBoxLayout)
            columns.setDirection(QBoxLayout.Direction.LeftToRight if horizontal else QBoxLayout.Direction.TopToBottom)
            markerLayout.setDirection(QBoxLayout.Direction.TopToBottom if horizontal
                                      else QBoxLayout.Direction.LeftToRight)
            # In a band, the pages keep to the top, the markers centred beside them.
            layout.setAlignment(self.__markerBar, Qt.AlignmentFlag.AlignVCenter if horizontal
                                else Qt.AlignmentFlag.AlignHCenter)
            # A band keeps its texts to the left, as a column keeps them at the top: the width to spare goes after
            # the pages and their markers, to the last item, a stretch.
            for index, stretch in enumerate((0, 0, 0, 1) if horizontal else (1, 1, 0, 0)):
                layout.setStretch(index, stretch)
            self.__arrange()
            self.updateGeometry()

        @Slot(int)
        def setSpacing(self, spacing: int) -> None:
            """Fixe l'espacement des lignes d'une page et des repères ; ``-1`` pour celui du style."""
            self.__spacing = spacing
            for page in self.__pages:
                page.layout().setSpacing(spacing)
            self.layout().setSpacing(spacing)
            self.updateGeometry()

        def invalidate(self) -> None:
            """Oublie les tailles mises en cache par les layouts des pages."""
            for page in self.__pages:
                page.updateGeometry()
                page.layout().invalidate()
            for widget in (self, self.__stack, self.__columns, self.__markerBar):
                widget.layout().invalidate()
            self.updateGeometry()

        @override
        def sizeHint(self) -> QSize:
            """Rend la taille de toutes les pages : en colonnes dans une bande, empilées dans une colonne.

            Dans une bande, la largeur est celle des colonnes, chacune à sa
            largeur naturelle, et la hauteur reste celle de la taille
            minimale. Dans une colonne, c'est la taille de ce qui paraît : les
            pages empilées si `setSpread` le permet, sinon une page et ses
            repères.
            """
            paged = self.minimumSizeHint()
            if self.__orientation is Qt.Orientation.Vertical:
                # What shows: the pages one under another, or one page and its markers.
                if len(self.__pages) < 2 or not self.__spreadAllowed:
                    return paged
                return QSize(paged.width(), self.__stackedHeight(None))
            if not self.__pages:
                return paged
            width = max(paged.width(), self.__pagedNaturalWidth())
            if 2 <= len(self.__pages) <= _MaxInformationColumns:
                width = max(width, self.__sideBySideWidth(natural=True))
            return QSize(width, paged.height())

        @override
        def minimumSizeHint(self) -> QSize:
            """Rend la taille d'une page et de ses repères.

            Dans une bande, la hauteur réserve à un bloc compact toutes les
            rangées de son modèle à sa largeur minimale, la plus étroite
            qu'il puisse recevoir (`_CompactLine.reservedHeight`).
            """
            if not self.__pages:
                return QSize(0, 0)
            horizontal = self.__orientation is Qt.Orientation.Horizontal
            sizes = [page.minimumSizeHint() for page in self.__pages]
            heights = [size.height() for size in sizes]
            if horizontal:
                # A band keeps its height while it is resized, whatever its texts: a compact block, a page of its
                # own, reserves the rows of its template at its narrowest.
                Line = QSimulationControlPanel._CompactLine
                heights = [max([height] + [field.reservedHeight() for _, field in rows if isinstance(field, Line)])
                           for height, rows in zip(heights, self.__rows)]
            pageSize = QSize(max(size.width() for size in sizes), max(heights))
            if len(self.__pages) == 1:
                return pageSize
            spacing = self.__layoutSpacing()
            extent = self.__markers[0].sizeHint().width()
            if horizontal:
                return QSize(pageSize.width() + spacing + extent,
                             max(pageSize.height(), extent * len(self.__pages)))
            return QSize(max(pageSize.width(), extent * len(self.__pages)), pageSize.height() + spacing + extent)

        @override
        def hasHeightForWidth(self) -> bool:
            return any(page.hasHeightForWidth() for page in self.__pages)

        @override
        def heightForWidth(self, width: int) -> int:
            """Rend la hauteur des pages dans la largeur *width* : celle des colonnes, si elles y tiennent."""
            pages = self.__pages
            if not pages:
                return 0
            if self.__orientation is Qt.Orientation.Vertical and self.__fitsSideBySide(width):
                return self.__stackedHeight(width)
            if self.__fitsSideBySide(width):
                # Each column at the width __arrange gives it; the width beyond goes after them.
                return max(_pageHeight(page, columnWidth)
                           for page, columnWidth in zip(pages, self.__columnWidths(width)))
            horizontal = self.__orientation is Qt.Orientation.Horizontal
            markers = len(pages) > 1
            extent = self.__markers[0].sizeHint().width()
            spacing = self.__layoutSpacing()
            pageWidth = width - (spacing + extent if horizontal and markers else 0)
            if horizontal:
                # In a band, a page never gets more than its natural width: the rest goes after its markers.
                pageWidth = min(pageWidth, max(_naturalWidth(page) for page in pages))
            height = max(_pageHeight(page, pageWidth) for page in pages)
            if horizontal:
                return max(height, extent * len(pages)) if markers else height
            return height + (spacing + extent if markers else 0)

        @override
        def resizeEvent(self, event: QResizeEvent) -> None:
            super().resizeEvent(event)
            self.__arrange()

        @override
        def showEvent(self, event: QShowEvent) -> None:
            super().showEvent(event)
            self.__arrange()

        @override
        def changeEvent(self, event: QEvent) -> None:
            super().changeEvent(event)
            # The names line up at the width of the longest in the font of the pages, which the panel sets later.
            if event.type() == QEvent.Type.FontChange:
                self.__arrange()
                self.updateGeometry()

        def __layoutSpacing(self) -> int:
            layout = self.layout()
            assert isinstance(layout, QBoxLayout)
            return max(layout.spacing(), 0)

        def __columnGap(self) -> int:
            # Wider than the spacing within a page: each column, or each page of a column, reads as a unit.
            if self.__orientation is Qt.Orientation.Vertical:
                return 2 * self.__layoutSpacing() + self.fontMetrics().height() // 2
            return 2 * self.__layoutSpacing() + self.fontMetrics().horizontalAdvance("00")

        def __stackedHeight(self, width: int | None) -> int:
            # The pages one under another, in the given width, or each at its own minimum without one.
            heights = [_pageHeight(page, width) if width is not None else page.minimumSizeHint().height()
                       for page in self.__pages]
            return sum(heights) + self.__columnGap() * (len(heights) - 1)

        def __sideBySideWidth(self, natural: bool = False) -> int:
            # The columns at their minimum width, or at their natural width.
            widths = [_naturalWidth(page) if natural else page.minimumSizeHint().width() for page in self.__pages]
            return sum(widths) + self.__columnGap() * (len(widths) - 1)

        def __columnWidths(self, width: int) -> list[int]:
            # In a band, the columns at their natural width, from the left. Where the width runs short, the last
            # gives way first, down to its minimum, then the one before: the columns on the left keep their natural
            # width, as a band keeps its texts to the left.
            pages = self.__pages
            widths = [_naturalWidth(page) for page in pages]
            shortfall = sum(widths) + self.__columnGap() * (len(widths) - 1) - width
            for index in reversed(range(len(pages))):
                if shortfall <= 0:
                    break
                cut = min(shortfall, widths[index] - pages[index].minimumSizeHint().width())
                widths[index] -= cut
                shortfall -= cut
            return widths

        def __pagedNaturalWidth(self) -> int:
            # One page at a time, as wide as the widest page at its natural width, and its markers beside it.
            width = max(_naturalWidth(page) for page in self.__pages)
            if len(self.__pages) > 1:
                width += self.__layoutSpacing() + self.__markers[0].sizeHint().width()
            return width

        def __buildMarkers(self) -> None:
            count = len(self.__pages)
            while len(self.__markers) < count:
                marker = QSimulationControlPanel._PageMarker()
                self.__markerGroup.addButton(marker, len(self.__markers))
                self.__markerBar.layout().addWidget(marker)
                self.__markers.append(marker)
            for index, marker in enumerate(self.__markers):
                marker.setVisible(index < count)
                if index >= count:
                    continue
                # A row without a name, like a compact block, is named by its accessible name.
                names = [name.text() if name is not None else field.accessibleName()
                         for name, field in self.__rows[index]]
                names = [name for name in names if name]
                page = self.tr("Page %1 of %2").replace("%1", str(index + 1)).replace("%2", str(count))
                marker.setAccessibleName(page)
                marker.setToolTip(panelToolTip(page, self.tr(", ").join(names) if names
                                               else self.tr("A page of information")))

        def __alignNames(self) -> None:
            # In a column, the names of every page take the width of the longest: the values line up from one
            # page to the next, whether the pages follow one under another or show one at a time.
            names = [name for rows in self.__rows for name, _ in rows if name is not None]
            for name in names:
                name.setMinimumWidth(0)
                # A label keeps its size hint, minimum width included: setting its word wrap again, even unchanged,
                # makes it measure its text anew. Otherwise a band would keep the widths of a column.
                name.setWordWrap(name.wordWrap())
            if self.__orientation is Qt.Orientation.Vertical and names:
                width = max(name.sizeHint().width() for name in names)
                for name in names:
                    name.setMinimumWidth(width)

        def __fitsSideBySide(self, width: int) -> bool:
            if self.__orientation is Qt.Orientation.Vertical:
                # In a column, the height decides, through the panel: never side by side.
                return len(self.__pages) >= 2 and self.__spreadAllowed
            return 2 <= len(self.__pages) <= _MaxInformationColumns and width >= self.__sideBySideWidth()

        def __arrange(self) -> None:
            # Moving a page from the stack to the columns sends events that may ask for an arrangement again,
            # before this one is done: it would add the pages twice.
            if self.__arranging:
                return
            self.__arranging = True
            try:
                self.__arrangePages()
            finally:
                self.__arranging = False

        def __arrangePages(self) -> None:
            pages = self.__pages
            self.__alignNames()
            sideBySide = self.__fitsSideBySide(self.width())
            columns = self.__columns.layout()
            assert isinstance(columns, QBoxLayout)
            # In a band, columns side by side, each at the top and at the width of __columnWidths, as its maximum,
            # the width beyond going after them (setOrientation). Elsewhere, a page takes the room it gets.
            band = sideBySide and self.__orientation is Qt.Orientation.Horizontal
            widths = self.__columnWidths(self.width()) if band else [_MaxWidgetSize] * len(pages)
            for page, width in zip(pages, widths):
                if page.maximumWidth() != width:
                    page.setMaximumWidth(width)
            if sideBySide:
                columns.setSpacing(self.__columnGap())
                # In a column, the pages follow one under another, each at its own height. The layout holds the
                # pages, each once, in their order; otherwise it is filled again.
                # The layout is never read back (itemAt, takeAt): a wrapper of one of its items, once the item is
                # deleted, would be found again by a later object at the same address.
                held = [page for page in self.__columnPages if shiboken6.isValid(page)
                        and page.parentWidget() is self.__columns]
                if held != pages:
                    for page in held:
                        columns.removeWidget(page)
                    for page in pages:
                        columns.addWidget(page, 0, Qt.AlignmentFlag.AlignTop)
                    self.__columnPages = list(pages)
                for page in pages:
                    # A new parent hides a widget until the next turn of the event loop: the columns need it at once.
                    page.show()
            else:
                for page in pages:
                    if page.parentWidget() is not self.__stack:
                        self.__stack.addWidget(page)
                if pages:
                    self.__stack.setCurrentWidget(pages[self.__currentPage])
                    self.__markers[self.__currentPage].setChecked(True)
            self.__columns.setVisible(sideBySide)
            self.__stack.setVisible(not sideBySide)
            self.__markerBar.setVisible(not sideBySide and len(pages) > 1)

    def __frames(self) -> WindowMeter:
        # The counter of the view of setView, shared by the panels that count it; without one, the panel's own.
        counter = self.__frameCounter
        if counter is not None and shiboken6.isValid(counter):
            return counter.meter()
        return self.__frameMeter

    def __showLoadNote(self) -> None:
        engine = self.__liveEngine()
        bar = self.__loadBar
        lines: list[str] = []
        if engine is not None and not bar.hasValues():
            lines.append(self.tr("The load is measured while the engine runs: start it to see each part."))
        if engine is not None and not engine.isThreaded():
            lines.append(self.tr("The engine has no thread of its own: it computes in the GUI thread, between "
                                 "the slots and the drawing."))
        elif bar.hasValues():
            lines.extend(self.tr("%1 %2").replace("%1", thread).replace("%2", self.__threadLoad(indexes))
                         for thread, indexes in self.__threads())
        if bar.hasValues() and bar.measuringText(_OtherLoadIndex):
            lines.append(self.tr("Other: the processor time of the GUI thread is measured over 2 s from the start; "
                                 "until then, Other counts nothing."))
        elif bar.hasValues() and self.__otherClamped:
            lines.append(self.tr("Other: 0%, because Slots and Drawing, which also count the wait for the lock, "
                                 "exceed the processor time of the GUI thread."))
        if engine is not None and bar.hasValues():
            meter = QThreadLoadMeter.forCurrentThread()
            if meter.hasMeasure():
                lines.append(self.tr("Responsiveness: over the last %3 s, the GUI did not respond %1 of the time, "
                                     "at most %2 ms in a row")
                             .replace("%1", self.__percent(meter.blockedRatio()))
                             .replace("%2", self.__number(meter.longestBlock() * 1000.0, 0))
                             .replace("%3", self.__number(QThreadLoadMeter.Window, 0)))
            else:
                lines.append(self.tr("Responsiveness: measuring…"))
            lines.append(self.tr("Not computed: %1 s of simulated time dropped since the reset")
                         .replace("%1", self.__number(engine.droppedTime(), 1)))
        if self.__followsGuiLoadOnly():
            lines.append(self.tr("At the fastest tick, the engine takes all the time left by design: the level "
                                 "follows the Slots, Drawing and Other parts only, and the GUI responds more slowly "
                                 "by the same choice."))
        bar.setNote("\n".join(lines))
        bar.setPartDescriptions(self.tr("What each part counts"), self.__partDescriptions(engine))
        bar.setMeasureDescriptions(self.tr("What the two other measures say"),
                                   self.__measureDescriptions() if engine is not None else [])

    def __measureDescriptions(self) -> list[tuple[str, str]]:
        """Ce que disent la réactivité et le temps non calculé, deux mesures que la charge ne donne pas."""
        window = self.__number(QThreadLoadMeter.Window, 0)
        probe = self.__number(QThreadLoadMeter.ProbeInterval, 0)
        responsiveness = (
            self.tr("the time the GUI thread kept its events waiting, over the last %1 s. A probe timer wakes every "
                    "%2 ms; a wake more than 2 ms late counts its delay as blocked time. Meanwhile, a click, a key or a "
                    "repaint waits. The percentage adds up these delays; the maximum is the longest one, the freeze "
                    "the user feels. The GUI thread is also blocked while it waits for the Python lock held by the "
                    "engine thread: the load does not count that wait, the responsiveness does.")
            .replace("%1", window).replace("%2", probe))
        notComputed = self.tr(
            "the simulated time of the steps that were due but never computed, since the last reset. A tick computes "
            "the steps due until its period runs out; those that do not fit are dropped, never caught up. The state "
            "does not jump: the simulation goes on from where it is, behind the clock. At speed ×1, it is the delay "
            "on real time; at ×N, N times that delay. A value that stays still means the engine keeps up; a value "
            "that grows means it falls behind now. It stays at 0 at the fastest tick and in lockstep, which owe no "
            "step in advance.")
        return [(self.tr("Responsiveness"), responsiveness), (self.tr("Not computed"), notComputed)]

    def __partDescriptions(self, engine: QSimulationEngine | None) -> list[str]:
        """Ce que compte chaque part de la charge, dans l'ordre des segments, selon le fil du moteur."""
        if engine is not None and not engine.isThreaded():
            compute = self.tr("the steps of the simulation, in the GUI thread, since the engine has no thread of "
                              "its own.")
            copy = self.tr("the copy of the state into each snapshot, in the GUI thread too.")
            other = self.tr("everything else the GUI thread does: the layout, the painting of the other widgets "
                            "and plots, the timers, the slots of the rest of the application. It is the "
                            "processor time of the GUI thread, minus the four other parts.")
        else:
            compute = self.tr("the steps of the simulation, in the engine thread.")
            copy = self.tr("the copy of the state into each snapshot, in the engine thread.")
            other = self.tr("everything else the GUI thread does: the layout, the painting of the other widgets "
                            "and plots, the timers, the slots of the rest of the application. It is the "
                            "processor time of the GUI thread, minus Slots and Drawing.")
        slots = self.tr("the slots that receive the snapshots, in the GUI thread.")
        drawing = self.tr("the painting of the simulation view, in the GUI thread.")
        return [compute, copy, slots, drawing, other]

    def __responsiveness(self) -> str:
        """La réactivité du fil de l'interface, pour l'infobulle de la zone : ``blocked 98% of the last 2 s, …``."""
        meter = QThreadLoadMeter.forCurrentThread()
        if not meter.hasMeasure():
            return self.tr("measuring…")
        return (self.tr("blocked %1 of the last %3 s, at most %2 ms in a row")
                .replace("%1", self.__percent(meter.blockedRatio()))
                .replace("%2", self.__number(meter.longestBlock() * 1000.0, 0))
                .replace("%3", self.__number(QThreadLoadMeter.Window, 0)))

    def __threads(self) -> tuple[tuple[str, range], ...]:
        return (self.tr("Engine thread"), _EngineLoadIndexes), (self.tr("GUI thread"), _GuiLoadIndexes)

    def __threadLoad(self, indexes: range) -> str:
        """Le total d'un fil, puis ses parts : ``61% (Compute 55%, Copy 6%)``."""
        total = math.fsum(self.__loadBar.value(index) for index in indexes)
        return self.tr("%1 (%2)").replace("%1", self.__percent(total)).replace("%2", self.__loadParts(indexes))

    def __loadParts(self, indexes: range) -> str:
        bar = self.__loadBar
        return self.tr(", ").join(self.tr("%1 %2").replace("%1", bar.segmentName(index))
                                  .replace("%2", bar.measuringText(index) or self.__percent(bar.value(index)))
                                  for index in indexes)

    def __followsGuiLoadOnly(self) -> bool:
        # At the fastest tick, the engine computes without pause: a full core says nothing of a problem.
        return self.__liveEngine() is not None and self.__config.tickPeriod == 0

    def __applyLoadLevel(self) -> None:
        bar = self.__loadBar
        Level = QSegmentedBar.Level
        engine = self.__liveEngine()
        snapshot = engine.lastSnapshot() if engine is not None else None
        lagging = snapshot is not None and snapshot.lagging
        if not bar.hasValues():
            bar.setLevelOverride(None)
        elif self.__followsGuiLoadOnly():
            guiLoad = math.fsum(bar.value(index) for index in _GuiLoadIndexes)
            if lagging or _reaches(guiLoad, _SharedThreadSaturation):
                bar.setLevelOverride(Level.Critical)
            elif _reaches(guiLoad, self.__highLoadThreshold):
                bar.setLevelOverride(Level.Warning)
            else:
                bar.setLevelOverride(Level.Normal)
        else:
            bar.setLevelOverride(Level.Critical if lagging else None)

    def __applySectionMargins(self, compact: bool) -> None:
        horizontal = self.__orientation is Qt.Orientation.Horizontal
        headings = self.__zoneStyle is QSimulationControlPanel.ZoneStyle.Headings
        style = self.style()
        spacing = _CompactSpacing if compact else style.pixelMetric(QStyle.PixelMetric.PM_LayoutVerticalSpacing)
        # A heading takes a double space above it; a frame, already set apart by its border, a single one.
        gap = 0 if horizontal else (2 * spacing if headings else spacing)
        indent = 0 if horizontal or not headings else (4 * _CompactSpacing if compact
                                                         else style.pixelMetric(QStyle.PixelMetric.PM_ButtonIconSize))
        # The margins inside a frame tighten with the spacing; the room of its title stays that of the style.
        frameMargins = ([_CompactSpacing] * 4 if compact else [style.pixelMetric(metric) for metric in _MarginMetrics])
        for zone, _, body, frame in self.__zones():
            zone.layout().setContentsMargins(0, gap, 0, 0)
            body.layout().setContentsMargins(indent, 0, 0, 0)
            frame.layout().setContentsMargins(*frameMargins)

    def __layouts(self) -> list[QLayout]:
        # The layouts of the panel only: those inside a combo box or a text edit keep their own spacing, and the
        # information pages set theirs (setSpacing).
        containers = {self.__runStateGroup, self.__simulationGroup, self.__settingsZone, self.__engineZone,
                      self.__simulationBody, self.__settingsBody, self.__engineBody, self.__speedEditors,
                      *self.__speedPages(), self.__simulationFrame, self.__settingsFrame, self.__engineFrame}
        layouts: list[QLayout] = []
        pending = [self.__content.layout()]
        while pending:
            layout = pending.pop()
            layouts.append(layout)
            for index in range(layout.count()):
                item = layout.itemAt(index)
                widget = item.widget()
                if item.layout() is not None:
                    pending.append(item.layout())
                elif widget in containers and widget.layout() is not None:
                    pending.append(widget.layout())
        return layouts

    def __liveEngine(self) -> QSimulationEngine | None:
        # Qt may destroy the engine under the panel: a destroyed engine is forgotten, like setEngine(None).
        if self.__engine is not None and not shiboken6.isValid(self.__engine):
            self.__forgetEngine()
        return self.__engine

    def __forgetEngine(self) -> None:
        # Qt has already disconnected the signals of the destroyed engine.
        self.__engine = None
        self.__setErrorText("")
        self.__snapshot = None
        self.showConfig(EngineConfig())
        self.refreshMeasures()

    def __commandIcon(self, themeIcon: QIcon.ThemeIcon, standard: QStyle.StandardPixmap) -> QIcon:
        # A theme icon is drawn in the text color of the palette, so it stays legible in a dark theme;
        # the pixmaps of the style are fixed images. The style gives the icon where no theme does.
        return QIcon.fromTheme(themeIcon, self.style().standardIcon(standard))

    def __zoneToolTip(self, zone: QWidget) -> str:
        if zone is self.__ratesLine:
            running = self.__ratesLine.text() != _Dash
            return panelToolTip(self.tr("Rates"), self.__ratesSummary(),
                                detail=_rowsText(self.__rateRows) if running else "")
        if zone is self.__configurationLine:
            return panelToolTip(self.tr("Configuration"), self.tr("The configuration of the engine, read only"),
                                detail=_rowsText(self.__shownConfigurationRows()))
        if zone is self.__simulationGroup:
            return _zoneToolTip(self.tr("Simulation"), self.tr("Where the simulation stands"),
                                [("", _formRows(self.__simulationForm, {}))])
        if zone is self.__settingsZone:
            # A disabled setting adds its reason only: its description would crowd the table.
            speed = self.__speedSpin.text()
            speedReason = self.__disabledReasons.get(self.__speedSpin, "")
            if not self.__speedSpin.isEnabled() and speedReason:
                speed = f"{speed} ({speedReason})"
            rows = ([(self.__speedLabel.text(), speed)] + _formRows(self.__settingsForm, self.__disabledReasons)
                    + [(self.tr("Flow"), self.__flowLabel.text())])
            return _zoneToolTip(self.tr("Settings"), self.tr("The settings of the engine, offered here or not"),
                                [("", rows)])
        bar = self.__loadBar
        total = _Dash
        if bar.hasValues():
            total = (self.tr("%1, %2 (%3)").replace("%1", self.__percent(bar.total()))
                     .replace("%2", bar.levelText(bar.level())).replace("%3", self.__loadParts(range(bar.count()))))
        loads = [(self.tr("Total"), total)]
        engine = self.__liveEngine()
        if engine is not None and not engine.isThreaded():
            loads.append((self.tr("Engine thread"), self.tr("none, the engine computes in the GUI thread")))
        elif bar.hasValues():
            loads.extend((thread, self.__threadLoad(indexes)) for thread, indexes in self.__threads())
        if engine is not None and bar.hasValues():
            loads.append((self.tr("Responsiveness"), self.__responsiveness()))
            loads.append((self.tr("Not computed"), self.tr("%1 s of simulated time dropped since the reset")
                          .replace("%1", self.__number(engine.droppedTime(), 1))))
        if self.__followsGuiLoadOnly():
            loads.append((self.tr("Level"), self.tr("Slots, Drawing and Other only, at the fastest tick")))
        # The settings are in the tooltip of their own zone, offered or not.
        return _zoneToolTip(self.tr("Engine information"),
                            self.tr("The load of the threads, the rates and the configuration of the engine"), [
                                (self.tr("Load"), loads), (self.tr("Rates"), _rowTexts(self.__rateRows)),
                                (self.tr("Configuration"), _rowTexts(self.__configurationRows))])

    def __buildLayout(self) -> None:
        self.__banner.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.__banner.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.__errorText.setReadOnly(True)
        self.__errorText.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.__errorText.setMaximumHeight(140)
        self.__errorText.setVisible(False)
        runStateLayout = QVBoxLayout(self.__runStateGroup)
        runStateLayout.setContentsMargins(0, 0, 0, 0)
        for widget in (self.__banner, self.__errorSummary, self.__errorText):
            runStateLayout.addWidget(widget)

        commands = QHBoxLayout()
        for name, button in (("runButton", self.__runButton), ("stepButton", self.__stepButton),
                             ("resetButton", self.__resetButton)):
            # Tool buttons, alike, for the menu of Reset; they stretch in their row, as push buttons do.
            button.setObjectName(name)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            button.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
            commands.addWidget(button)
        # A click on Step steps; its arrow opens the menu, which also offers Tick.
        self.__stepAction.setObjectName("stepAction")
        self.__stepAction.setText(self.tr("Step"))
        self.__tickAction.setObjectName("tickAction")
        self.__tickAction.setText(self.tr("Tick"))
        self.__stepMenu.setToolTipsVisible(True)
        self.__stepMenu.addAction(self.__stepAction)
        self.__stepMenu.addAction(self.__tickAction)
        self.__stepButton.setMenu(self.__stepMenu)
        self.__stepButton.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        # A click on Reset resets; its arrow opens the menu, which also offers Restore defaults.
        self.__resetAction.setObjectName("resetAction")
        self.__resetAction.setText(self.tr("Reset"))
        self.__restoreDefaultsAction.setObjectName("restoreDefaultsAction")
        self.__restoreDefaultsAction.setText(self.tr("Restore defaults"))
        self.__resetMenu.setToolTipsVisible(True)
        self.__resetMenu.addAction(self.__resetAction)
        self.__resetMenu.addAction(self.__restoreDefaultsAction)
        self.__resetButton.setMenu(self.__resetMenu)
        self.__resetButton.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        runStateLayout.addLayout(commands)
        runStateLayout.addStretch(1)

        self.__simulationForm.addRow(self.tr("Simulated time"), self.__timeLabel)
        self.__simulationForm.addRow(self.tr("Steps"), self.__stepsLabel)
        self.__simulationForm.addRow(self.tr("Effective speed"), self.__effectiveSpeedLabel)
        self.__simulationBody.setLayout(self.__simulationForm)

        self.__speedSpin.setRange(_MinimumSpeed, _MaximumSpeed)
        self.__speedSpin.setDecimals(2)
        self.__speedSpin.setStepType(QAbstractSpinBox.StepType.AdaptiveDecimalStepType)
        self.__speedSpin.setPrefix("×")
        self.__speedSpin.setKeyboardTracking(False)
        self.__tickCombo.addItem(self.tr("Fastest"), 0)
        for hertz in self.TickRates:
            self.__tickCombo.addItem(self.tr("%1 Hz").replace("%1", str(hertz)), periodForRate(hertz))
        self.__fillDeliveryCombo()
        self.__speedSlider.setRange(0, len(_SliderSpeeds) - 1)
        self.__speedSlider.setPageStep(_SliderStepsPerDecade)
        for preset in _SpeedPresets:
            self.__speedPresets.addItem(self.__speedText(preset), preset)
        # The value beside the slider keeps the width of its longest text: the slider never moves with it.
        self.__speedSliderValue.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        self.__speedSliderValue.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        # One page per editor: the stack takes the size of its largest page, so switching editors moves nothing.
        # A lower editor, like the slider, is centred vertically in its page.
        for widgets in ((self.__speedSpin,), (self.__speedSlider, self.__speedSliderValue), (self.__speedPresets,)):
            page = QWidget()
            pageLayout = QHBoxLayout(page)
            pageLayout.setContentsMargins(0, 0, 0, 0)
            for widget in widgets:
                pageLayout.addWidget(widget, 0, Qt.AlignmentFlag.AlignVCenter)
            pageLayout.setStretch(0, 1)
            self.__speedEditors.addWidget(page)
        self.__speedLabel.setText(self.tr("Speed"))
        self.__speedLabel.setCursor(Qt.CursorShape.PointingHandCursor)
        Setting = QSimulationControlPanel.Setting
        self.__settingsForm.addRow(self.__speedLabel, self.__speedEditors)
        self.__settingsForm.addRow(self.tr("Tick"), self.__tickCombo)
        self.__settingsForm.addRow(self.tr("Delivery"), self.__deliveryCombo)
        self.__settingsBody.setLayout(self.__settingsForm)

        for title, text in ((self.__simulationTitle, self.tr("Simulation")),
                            (self.__settingsTitle, self.tr("Settings")),
                            (self.__engineTitle, self.tr("Engine information"))):
            title.setText(text)
            title.setFont(_sectionFont(title.font()))
        Role = QSimulationControlPanel.ColorRole
        names = {Role.Compute: self.tr("Compute"), Role.Copy: self.tr("Copy"), Role.Slots: self.tr("Slots"),
                 Role.Drawing: self.tr("Drawing"), Role.OtherWork: self.tr("Other")}
        bar = self.__loadBar
        for role in _LoadSegmentRoles:
            bar.addSegment(names[role], self.color(role))
        bar.setLevelIndication(QSegmentedBar.LevelIndication.DotAndTrack)
        bar.setWarningThreshold(self.__highLoadThreshold)
        # One core is the maximum, whether the engine has a thread of its own or not: see the class docstring.
        bar.setCriticalThreshold(_SharedThreadSaturation)
        # A mark at 95 % would crowd the line of the maximum: only the high load threshold is marked.
        bar.setThresholdMarks(QSegmentedBar.ThresholdMark.Warning)
        bar.setLevelText(QSegmentedBar.Level.Warning, self.tr("High"))
        bar.setLevelText(QSegmentedBar.Level.Critical, self.tr("Saturated"))
        self.__loadsForm.setContentsMargins(0, 0, 0, 0)
        self.__loadsForm.addRow(self.tr("Load"), bar)
        self.__rateRows = [(QLabel(self.tr("Steps/s")), self.__stepRateLabel),
                           (QLabel(self.tr("Snapshots/s")), self.__deliveryRateLabel),
                           (QLabel(self.tr("Frames/s")), self.__frameRateLabel),
                           (QLabel(self.tr("Steps per snapshot")), self.__gapLabel)]
        self.__configurationRows = [(QLabel(self.tr("Flow")), self.__flowLabel),
                                    (QLabel(self.tr("Thread")), self.__threadLabel),
                                    (QLabel(self.tr("Time step")), self.__timeStepLabel),
                                    (QLabel(self.tr("Screen")), self.__screenLabel)]
        self.__fixedSettingRows = [(Setting.Speed, QLabel(self.tr("Speed")), self.__fixedSpeedLabel),
                                   (Setting.TickPeriod, QLabel(self.tr("Tick")), self.__fixedTickLabel),
                                   (Setting.DeliveryPeriod, QLabel(self.tr("Delivery")), self.__fixedDeliveryLabel)]
        for setting, name, _ in self.__fixedSettingRows:
            name.setToolTip(panelToolTip(name.text(), self.__settingDescription(setting),
                                         detail=self.tr("Read only: the panel does not offer this setting")))
        # A compact block has no name beside it: its accessible name names its page.
        self.__ratesLine.setAccessibleName(self.tr("Rates"))
        self.__configurationLine.setAccessibleName(self.tr("Configuration"))
        # Every information belongs to the pages from the start, shown or not: it takes their font and palette.
        rows = [*self.__rateRows, *self.__configurationRows, *[(name, field) for _, name, field
                                                               in self.__fixedSettingRows]]
        self.__informationPages.adopt([*(widget for row in rows for widget in row), self.__ratesLine,
                                       self.__configurationLine])
        # The load bar spans the engine zone; the information follows under it.
        body = QVBoxLayout(self.__engineBody)
        body.setContentsMargins(0, 0, 0, 0)
        body.addLayout(self.__loadsForm)
        body.addWidget(self.__informationPages)
        # A zone holds its title, its body and its frame. The body moves into the frame for ZoneStyle.GroupBoxes.
        # The frame stretches to the height of a band, its body at the top.
        for zone, title, zoneBody, frame in self.__zones():
            frameLayout = QVBoxLayout(frame)
            frameLayout.addStretch(1)
            frame.setVisible(False)
            zoneLayout = QVBoxLayout(zone)
            zoneLayout.addWidget(title)
            zoneLayout.addWidget(zoneBody)
            zoneLayout.addWidget(frame, 1)
            zoneLayout.addStretch(1)

        column = QBoxLayout(QBoxLayout.Direction.TopToBottom, self.__content)
        for widget in (self.__runStateGroup, self.__simulationRule, self.__simulationGroup, self.__settingsRule,
                       self.__settingsZone, self.__engineRule, self.__engineZone):
            column.addWidget(widget)
        column.addStretch(1)
        self.__scrollArea.setWidget(self.__content)
        self.__scrollArea.setWidgetResizable(True)
        self.__scrollArea.setFrameShape(QFrame.Shape.NoFrame)
        self.__scrollArea.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.__scrollArea)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)

    def __applyLayoutOptions(self) -> None:
        self.__applyOrientation()
        self.__applyZoneStyle()
        self.__applyVisibility()
        self.__showErrorSummary()

        spacing = QSimulationControlPanel.CompactGroup.Spacing in self.__compactGroups
        for layout in self.__layouts():
            layout.setSpacing(_CompactSpacing if spacing else -1)
        self.__informationPages.setSpacing(_CompactSpacing if spacing else -1)
        margin = _CompactSpacing if spacing else -1
        contentLayout = self.__content.layout()
        if margin < 0:
            contentLayout.setContentsMargins(*[self.style().pixelMetric(metric) for metric in _MarginMetrics])
        else:
            contentLayout.setContentsMargins(margin, margin, margin, margin)
        self.__applySectionMargins(spacing)

        self.__applyFonts()
        self.__applyStatisticsPalette()
        self.__applyTemplates()
        self.__updateControls()
        self.__showConfiguration()
        self.__fitSize()

    def __applyFonts(self) -> None:
        # Both fonts derive from the panel's own, so they follow its changes of font and style.
        font = self.font()
        timeFont = QFont(font)
        if self.__zoneStyle is QSimulationControlPanel.ZoneStyle.Headings:
            # Among headings, the simulated time stands out like them; a frame already sets it apart.
            timeFont.setBold(True)
            _scaleFont(timeFont, 1.25)
        self.__timeLabel.setFont(timeFont)
        # The rates and the configuration are secondary: smaller than the rest, children included.
        statisticsFont = QFont(font)
        _scaleFont(statisticsFont, _StatisticsFontScale)
        self.__informationPages.setFont(statisticsFont)

    def __applyStatisticsPalette(self) -> None:
        # The muted text of the palette, in every color group, so it follows a change of theme.
        source = self.palette()
        palette = QPalette(source)
        Role = QPalette.ColorRole
        for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive, QPalette.ColorGroup.Disabled):
            palette.setColor(group, Role.WindowText, source.color(group, Role.PlaceholderText))
        self.__informationPages.setPalette(palette)

    def __applyOrientation(self) -> None:
        horizontal = self.__orientation is Qt.Orientation.Horizontal
        content = self.__content.layout()
        assert isinstance(content, QBoxLayout)
        content.setDirection(QBoxLayout.Direction.LeftToRight if horizontal else QBoxLayout.Direction.TopToBottom)
        self.__informationPages.setOrientation(self.__orientation)
        for rule in (self.__simulationRule, self.__settingsRule, self.__engineRule):
            rule.setFrameShape(QFrame.Shape.VLine if horizontal else QFrame.Shape.HLine)
        # The room a column has to spare stays under its zones; a band shares its own (__applyStretches).
        content.setStretch(content.count() - 1, 0 if horizontal else 1)
        # A band never scrolls: it masks what does not fit instead.
        self.__scrollArea.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff if horizontal
                                                     else Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        if horizontal:
            self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        else:
            self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)

    def __applyZoneStyle(self) -> None:
        groupBoxes = self.__zoneStyle is QSimulationControlPanel.ZoneStyle.GroupBoxes
        for zone, title, body, frame in self.__zones():
            zoneLayout = zone.layout()
            frameLayout = frame.layout()
            assert isinstance(zoneLayout, QBoxLayout) and isinstance(frameLayout, QBoxLayout)
            # Taken out of its layout first, the body moves without the warning of a widget already laid out.
            if groupBoxes and body.parentWidget() is not frame:
                zoneLayout.removeWidget(body)
                frameLayout.insertWidget(0, body)
            elif not groupBoxes and body.parentWidget() is not zone:
                frameLayout.removeWidget(body)
                zoneLayout.insertWidget(1, body)
            # A new parent hides a widget until the next turn of the event loop: the measures need it at once.
            body.setVisible(True)
            frame.setTitle(title.text())
            frame.setVisible(groupBoxes)
            zoneLayout.setStretch(zoneLayout.count() - 1, 0 if groupBoxes else 1)

    def __zones(self) -> tuple[tuple[QWidget, QLabel, QWidget, QGroupBox], ...]:
        return ((self.__simulationGroup, self.__simulationTitle, self.__simulationBody, self.__simulationFrame),
                (self.__settingsZone, self.__settingsTitle, self.__settingsBody, self.__settingsFrame),
                (self.__engineZone, self.__engineTitle, self.__engineBody, self.__engineFrame))

    def __applyVisibility(self) -> None:
        Panel = QSimulationControlPanel
        horizontal = self.__orientation is Qt.Orientation.Horizontal
        mask = self.__maskLevel if horizontal else 0
        Block = Panel.Block
        blocks = self.__visibleBlocks
        compactDetails = Panel.CompactGroup.Details in self.__compactGroups
        settings = self.__visibleSettings
        rates = Block.Rates in blocks and mask < _MaskDetails
        configuration = Block.Configuration in blocks and mask < _MaskDetails

        progress = mask < _MaskProgress
        simulation = Block.Simulation in blocks
        effectiveSpeed = Block.EffectiveSpeed in blocks and progress
        self.__simulationForm.setRowVisible(self.__timeLabel, simulation)
        self.__simulationForm.setRowVisible(self.__stepsLabel, simulation and progress)
        self.__simulationForm.setRowVisible(self.__effectiveSpeedLabel, effectiveSpeed)
        anySimulation = simulation or effectiveSpeed
        self.__simulationGroup.setVisible(anySimulation)
        speed = Panel.Setting.Speed in settings and mask < _MaskSpeed
        tick = Panel.Setting.TickPeriod in settings and mask < _MaskOtherSettings
        delivery = Panel.Setting.DeliveryPeriod in settings and mask < _MaskOtherSettings
        self.__settingsForm.setRowVisible(self.__speedEditors, speed)
        editor = self.__currentSpeedEditor()
        self.__speedEditors.setCurrentWidget(editor.parentWidget())
        self.__speedLabel.setBuddy(editor)
        self.__settingsForm.setRowVisible(self.__tickCombo, tick)
        self.__settingsForm.setRowVisible(self.__deliveryCombo, delivery)
        anySetting = speed or tick or delivery
        self.__settingsZone.setVisible(anySetting)
        bars = Block.Loads in blocks and mask < _MaskBars
        self.__loadsForm.setRowVisible(self.__loadBar, bars)
        anyEngine = bars or rates or configuration
        self.__engineZone.setVisible(anyEngine)
        # With headings, a column separates its zones by space and indent; a band, by vertical rules.
        # Group boxes separate them by their frames, which hold the titles.
        headings = self.__zoneStyle is Panel.ZoneStyle.Headings
        self.__simulationRule.setVisible(horizontal and headings and anySimulation)
        self.__settingsRule.setVisible(horizontal and headings and anySetting)
        self.__engineRule.setVisible(horizontal and headings and anyEngine)
        for title in (self.__simulationTitle, self.__settingsTitle, self.__engineTitle):
            title.setVisible(not horizontal and headings)
        # A detailed bar would make the band as tall as three rows.
        compactBar = horizontal or Panel.CompactGroup.Bars in self.__compactGroups
        # A reduced bar drops the text of the total, which the tooltip still gives; the level stays visible.
        bar = self.__loadBar
        bar.setDisplayMode(QSegmentedBar.DisplayMode.Compact if compactBar else QSegmentedBar.DisplayMode.Detailed)
        # The five names do not hold on one row at the width of a column: the legend wraps rather than drop them.
        bar.setLegendOverflow(QSegmentedBar.LegendOverflow.Wrap)
        bar.setTotalContent(QSegmentedBar.TextContent(0) if mask >= _MaskReducedBars
                            else QSegmentedBar.TextContent.PercentOfMaximum)
        # A compact bar aligns beside its name. A detailed bar shows its name as its own title, closer to its
        # track than a label wrapped above it.
        self.__loadsForm.setRowWrapPolicy(QFormLayout.RowWrapPolicy.DontWrapRows if compactBar
                                          else QFormLayout.RowWrapPolicy.WrapAllRows)
        label = self.__loadsForm.labelForField(bar)
        assert isinstance(label, QLabel)
        bar.setTitle("" if compactBar else label.text())
        label.setVisible(bars and compactBar)
        # Three pieces of information per page; a compact block, a short text that holds several, takes its own.
        rows: list[tuple[QLabel | None, QWidget]] = []
        lines: list[list[tuple[QLabel | None, QWidget]]] = []
        for shown, blockRows, line in ((rates, self.__rateRows, self.__ratesLine),
                                       (configuration, self.__shownConfigurationRows(), self.__configurationLine)):
            if shown:
                rows.extend(blockRows)
                lines.append([(None, line)])
        pages = lines if compactDetails else [rows[start:start + _InformationsPerPage]
                                              for start in range(0, len(rows), _InformationsPerPage)]
        # The pages keep what they hold while hidden: masking for lack of width rebuilds nothing.
        if pages:
            self.__informationPages.setPages(pages)
        self.__informationPages.setVisible(bool(pages))
        self.__applyStretches()
        self.__labelButtons()
        failed = bool(self.__errorText.toPlainText())
        self.__errorSummary.setVisible(failed)
        self.__errorText.setVisible(failed and Block.ErrorTrace in blocks)

    def __shownConfigurationRows(self) -> list[tuple[QLabel, QLabel]]:
        # A setting the panel does not offer shows read only in the configuration.
        return self.__configurationRows + [(name, field) for setting, name, field in self.__fixedSettingRows
                                           if setting not in self.__visibleSettings]

    def __applyStretches(self) -> None:
        # The width a band has to spare goes to the settings and to the engine information, the larger share to the
        # information, where the pages spread into columns and the load bar lengthens. Without engine information,
        # the settings take it all: the simulation keeps its width, which more room would leave empty. Without
        # either, masked for lack of width, the simulation takes it, rather than leave a gap at the end of the band.
        # A column keeps its spare room under its zones.
        horizontal = self.__orientation is Qt.Orientation.Horizontal
        content = self.__content.layout()
        assert isinstance(content, QBoxLayout)
        alone = self.__settingsZone.isHidden() and self.__engineZone.isHidden()
        for zone, stretch in ((self.__simulationGroup, 1 if alone else 0), (self.__settingsZone, _SettingsStretch),
                              (self.__engineZone, _InformationStretch)):
            content.setStretchFactor(zone, stretch if horizontal else 0)

    def __applyTemplates(self) -> None:
        # The width of each value comes from its longest expected text, never from the current one.
        # The templates go through the same translated texts as the values they stand for.
        screen = self.tr("Screen (%1 Hz)").replace("%1", "000")
        templates = (
            (self.__effectiveSpeedLabel, self.__speedText(888.88)),
            (self.__stepRateLabel, self.tr("%1 (expected %2)").replace("%1", self.__number(88888, 0))
             .replace("%2", self.__number(88888, 0))),
            (self.__deliveryRateLabel, self.__number(8888, 0)), (self.__frameRateLabel, self.__number(8888, 0)),
            (self.__gapLabel, self.__number(88888.8, 1)),
            (self.__flowLabel, self.tr("On demand (pull)")), (self.__threadLabel, self.tr("Separate thread")),
            (self.__timeStepLabel, self.tr("%1 ms").replace("%1", self.__number(888.888, 3))),
            (self.__screenLabel, self.tr("%1 Hz").replace("%1", "888")),
            (self.__fixedSpeedLabel, self.__speedText(888.88)), (self.__speedSliderValue, self.__speedText(8888.88)),
            (self.__fixedTickLabel, screen), (self.__fixedDeliveryLabel, screen),
        )
        for label, template in templates:
            label.setMinimumWidth(label.fontMetrics().horizontalAdvance(template))
        # The labels read on the timer take the fixed size of their template, sign included: a change of text then
        # asks for no layout.
        self.__timeLabel.setTemplate(self.tr("%1 s").replace("%1", self.__number(-888888.888, 3)))
        self.__stepsLabel.setTemplate(self.locale().toString(888888888))
        # A compact block, a page of its own, keeps the width of its first parts and of the separator after them: two
        # of the three rates, or the flow and the thread. It never wraps within a part (_wholeParts), so no part is
        # wider. Two such pages stand side by side only where both fit. Where the room allows, a band gives each its
        # natural width, that of all its parts on one line.
        rates = self.tr("%1 steps/s · %2 snapshots/s").replace("%1", self.__number(88888, 0)).replace(
            "%2", self.__number(8888, 0))
        allRates = (self.tr("%1 steps/s · %2 snapshots/s · %3 frames/s").replace("%1", self.__number(88888, 0))
                    .replace("%2", self.__number(8888, 0)).replace("%3", self.__number(8888, 0)))
        parts = [self.tr("On demand (pull)"), self.tr("Separate thread")]
        configuration = " · ".join(parts)
        parts += [self.tr("%1 ms").replace("%1", self.__number(888.888, 3)), self.tr("%1 Hz").replace("%1", "888")]
        Setting = QSimulationControlPanel.Setting
        for setting, name, template in ((Setting.Speed, self.tr("speed"), self.__speedText(888.88)),
                                        (Setting.TickPeriod, self.tr("tick"), screen),
                                        (Setting.DeliveryPeriod, self.tr("delivery"), screen)):
            if setting not in self.__visibleSettings:
                parts.append(f"{name} {template}")
        allConfiguration = " · ".join(parts)
        ending = _NoBreakSpace + _PartSeparator
        for line, template, whole in ((self.__ratesLine, rates, allRates),
                                      (self.__configurationLine, configuration, allConfiguration)):
            metrics = line.fontMetrics()
            line.setMinimumWidth(max(metrics.horizontalAdvance(_wholeParts(text) + ending)
                                     for text in (template, *whole.split(_PartSeparator))))
            line.setTemplate(whole)
        # The page of the slider takes at least the width of the period lists with their longest expected item, so
        # the slider stays usable in a band, where everything gets its minimum width, and the settings stay aligned.
        items = (self.tr("Fastest"), screen, self.tr("%1 Hz").replace("%1", self.__number(888.8, 1)))
        combo = self.__deliveryCombo
        option = QStyleOptionComboBox()
        option.initFrom(combo)
        option.frame = True
        metrics = combo.fontMetrics()
        contents = QSize(max(metrics.horizontalAdvance(item) for item in items), metrics.height())
        lists = combo.style().sizeFromContents(QStyle.ContentsType.CT_ComboBox, option, contents, combo).width()
        self.__speedSlider.parentWidget().setMinimumWidth(lists)
        width = 0
        # Discreet icons, a little smaller than those of the style.
        extent = round(self.style().pixelMetric(QStyle.PixelMetric.PM_ButtonIconSize) * _IconScale)
        for button in (self.__runButton, self.__stepButton, self.__resetButton):
            button.setIconSize(QSize(extent, extent))
        # Measured with its text, even while the buttons show their icon only.
        run = self.__runButton
        style = run.toolButtonStyle()
        run.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        for text in (self.tr("Start"), self.tr("Pause")):
            run.setText(_IconTextGap + text)
            width = max(width, run.sizeHint().width())
        run.setToolButtonStyle(style)
        self.__runButtonWidth = width

    def __fitSize(self) -> None:
        if self.__orientation is Qt.Orientation.Vertical:
            # The scroll area never scrolls horizontally: it is as wide as its content and a vertical bar.
            # The hint of a column is the height of its content, the information pages one under another: a
            # change of height must reach the layout too.
            self.__informationPages.setSpread(True)
            width = self.__measureContent().width() + self.__scrollBarExtent()
            height = self.__content.sizeHint().height()
            self.__scrollArea.setMinimumHeight(0)
            if width != self.__scrollArea.minimumWidth() or height != self.__columnHeight:
                self.__scrollArea.setMinimumWidth(width)
                self.__columnHeight = height
                self.updateGeometry()
            self.__applyColumnHeight()
            return
        # The size of the band follows what it shows, never what it masks for lack of width: its height stays put
        # while it is resized. That height holds the content at its narrowest, where a compact block wraps the most.
        self.__setMaskLevel(_MaskSpeed)
        minimumWidth = self.__measureContent().width()
        self.__setMaskLevel(0)
        narrowest = self.__measureContent()
        full = QSize(narrowest.width(), max(self.__content.sizeHint().height(), narrowest.height()))
        self.__scrollArea.setMinimumWidth(0)
        self.__scrollArea.setMinimumHeight(full.height())
        if full != self.__bandSize or minimumWidth != self.__bandMinimumWidth:
            self.__bandSize = full
            self.__bandMinimumWidth = minimumWidth
            self.updateGeometry()
        self.__applyMask(self.width() if self.isVisible() else full.width())

    def __applyMask(self, available: int) -> None:
        # The first level that fits wins: each level masks what the previous one did, and more.
        for level in range(_MaskSpeed + 1):
            self.__setMaskLevel(level)
            if self.__measureContent().width() <= available:
                break
        self.__activateLayouts()

    def __applyColumnHeight(self) -> None:
        # In a column, the information pages follow one under another when the visible height holds them all;
        # otherwise one page shows, with its markers. The content is measured with the pages spread out.
        pages = self.__informationPages
        if not self.isVisible():
            pages.setSpread(True)
            return
        pages.setSpread(True)
        self.__measureContent()
        # The room comes from the height of the panel, always up to date; the viewport of the scroll area may
        # still have its former size, as when the panel is shown.
        margins = self.layout().contentsMargins()
        frame = 2 * self.__scrollArea.frameWidth()
        available = self.height() - margins.top() - margins.bottom() - frame
        width = self.width() - margins.left() - margins.right() - frame
        layout = self.__content.layout()
        needed = (layout.totalHeightForWidth(width) if layout.hasHeightForWidth()
                  else self.__content.sizeHint().height())
        if needed > available:
            pages.setSpread(False)
        self.__activateLayouts()

    def __activateLayouts(self) -> None:
        # Showing a widget lays out its parent at once, at the current width. The levels tried before the chosen one
        # leave that squeezed arrangement, and the chosen one only invalidates it: a paint before the next turn of the
        # event loop, as Windows does while a window is dragged, would show it, and the band would flicker between
        # the two. The chosen level is laid out now, each parent before its children (findChildren goes depth first).
        # First the content takes the width of the scroll area, as the scroll area itself would on its next layout
        # request: its last zone would otherwise reach past the edge for one paint.
        viewport = self.__scrollArea.viewport().size()
        self.__content.resize(viewport.expandedTo(self.__content.minimumSizeHint())
                              .boundedTo(self.__content.maximumSize()))
        for widget in (self.__content, *self.__content.findChildren(QWidget)):
            layout = widget.layout()
            if layout is not None:
                layout.activate()

    def __setMaskLevel(self, level: int) -> None:
        if level != self.__maskLevel:
            self.__maskLevel = level
            self.__applyVisibility()

    def __measureContent(self) -> QSize:
        # Showing or hiding a nested widget leaves stale size caches in the layouts above it.
        for widget in (self.__runStateGroup, self.__simulationGroup, self.__settingsZone, self.__engineZone,
                       self.__simulationBody, self.__settingsBody, self.__engineBody, self.__speedEditors,
                       *self.__speedPages(), self.__loadBar, self.__simulationFrame, self.__settingsFrame,
                       self.__engineFrame):
            widget.updateGeometry()
        self.__informationPages.invalidate()
        for layout in self.__layouts():
            layout.invalidate()
        return self.__content.minimumSizeHint()

    def __scrollBarExtent(self) -> int:
        return self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent)

    def __speedPages(self) -> list[QWidget]:
        return [self.__speedEditors.widget(index) for index in range(self.__speedEditors.count())]

    def __currentSpeedEditor(self) -> QWidget:
        Editor = QSimulationControlPanel.SpeedEditor
        editors: dict[QSimulationControlPanel.SpeedEditor, QWidget] = {
            Editor.SpinBox: self.__speedSpin, Editor.Slider: self.__speedSlider, Editor.Presets: self.__speedPresets}
        return editors[self.__speedEditor]

    def __watchScreen(self) -> None:
        # The native window exists once shown. A new window, at the first show or after a change of parent, has its
        # screen read at once, then at each change of screen.
        window = self.window().windowHandle()
        if window is None or window is self.__screenWindow:
            return
        previous = self.__screenWindow
        if previous is not None and shiboken6.isValid(previous):
            previous.screenChanged.disconnect(self.__readRefreshRate)
        self.__screenWindow = window
        window.screenChanged.connect(self.__readRefreshRate)
        self.__readRefreshRate(window.screen())

    @Slot(QScreen)
    def __readRefreshRate(self, screen: QScreen | None) -> None:
        if not self.__refreshRateImposed:
            self.__applyRefreshRate(screen.refreshRate() if screen is not None else 0.0)

    def __applyRefreshRate(self, hertz: float) -> None:
        self.__refreshRate = hertz if hertz > 0.0 else 0.0
        self.__fillDeliveryCombo()
        self.showConfig(self.__config)

    def __fillDeliveryCombo(self) -> None:
        self.__deliveryCombo.clear()
        if self.__refreshRate > 0.0:
            self.__deliveryCombo.addItem(self.tr("Screen (%1 Hz)").replace("%1", self.__number(self.__refreshRate, 0)),
                                         periodForRate(self.__refreshRate))
        self.__deliveryCombo.addItem(self.tr("Fastest"), 0)
        for hertz in self.DeliveryRates:
            self.__deliveryCombo.addItem(self.tr("%1 Hz").replace("%1", str(hertz)), periodForRate(hertz))

    def __loadSettings(self) -> None:
        config = self.__config
        speed, tickPeriod, deliveryPeriod = config.speed, config.tickPeriod, config.deliveryPeriod
        _selectData(self.__tickCombo, tickPeriod, self.__periodText(tickPeriod))
        _selectData(self.__deliveryCombo, deliveryPeriod, self.__periodText(deliveryPeriod))
        for editor in (self.__speedSpin, self.__speedSlider, self.__speedPresets):
            editor.blockSignals(True)
        # A speed set off the usual range widens it for as long as it lasts: the spin box never clips it.
        self.__speedSpin.setRange(min(_MinimumSpeed, speed), max(_MaximumSpeed, speed))
        self.__speedSpin.setValue(speed)
        self.__speedSlider.setValue(_nearestSliderStep(speed))
        self.__speedSliderValue.setText(self.__speedText(speed))
        self.__selectSpeedPreset(speed)
        for editor in (self.__speedSpin, self.__speedSlider, self.__speedPresets):
            editor.blockSignals(False)

    def __selectSpeedPreset(self, speed: float) -> None:
        # A speed off the list gets one extra item, replaced at each change: the list never grows.
        while self.__speedPresets.count() > len(_SpeedPresets):
            self.__speedPresets.removeItem(self.__speedPresets.count() - 1)
        for index, preset in enumerate(_SpeedPresets):
            if math.isclose(preset, speed):
                self.__speedPresets.setCurrentIndex(index)
                return
        self.__speedPresets.addItem(self.__speedText(speed), speed)
        self.__speedPresets.setCurrentIndex(self.__speedPresets.count() - 1)

    @Slot(int)
    def __applySliderSpeed(self, position: int) -> None:
        speed = _SliderSpeeds[position]
        self.__speedSliderValue.setText(self.__speedText(speed))
        self.applySpeed(speed)

    @Slot(int)
    def __applyPresetSpeed(self, index: int) -> None:
        if 0 <= index < self.__speedPresets.count():
            self.applySpeed(self.__speedPresets.itemData(index))

    @Slot()
    def __updateControls(self) -> None:
        engine = self.__liveEngine()
        usable = engine is not None and not engine.isShutDown()
        runState = engine.runState() if engine is not None else None
        running = runState is QSimulationEngine.RunState.Running
        failed = runState is QSimulationEngine.RunState.Error
        finished = engine is not None and engine.isFinished()

        Pixmap = QStyle.StandardPixmap
        if running:
            self.__runButton.setIcon(self.__commandIcon(QIcon.ThemeIcon.MediaPlaybackPause, Pixmap.SP_MediaPause))
        else:
            self.__runButton.setIcon(self.__commandIcon(QIcon.ThemeIcon.MediaPlaybackStart, Pixmap.SP_MediaPlay))
        stepIcon = self.__commandIcon(QIcon.ThemeIcon.MediaSkipForward, Pixmap.SP_MediaSkipForward)
        self.__stepButton.setIcon(stepIcon)
        self.__stepAction.setIcon(stepIcon)
        self.__tickAction.setIcon(self.__commandIcon(QIcon.ThemeIcon.MediaSeekForward, Pixmap.SP_MediaSeekForward))
        resetIcon = self.__commandIcon(QIcon.ThemeIcon.ViewRefresh, Pixmap.SP_BrowserReload)
        self.__resetButton.setIcon(resetIcon)
        self.__resetAction.setIcon(resetIcon)
        self.__restoreDefaultsAction.setIcon(self.__commandIcon(QIcon.ThemeIcon.DocumentRevert,
                                                                Pixmap.SP_DialogResetButton))
        self.__runButton.setEnabled(usable and not failed and not finished)
        # The engine ignores Step and Tick outside Stopped and once the simulation is finished.
        steppable = usable and runState is QSimulationEngine.RunState.Stopped and not finished
        self.__stepButton.setEnabled(steppable)
        self.__stepAction.setEnabled(steppable)
        self.__tickAction.setEnabled(steppable)
        self.__resetButton.setEnabled(usable)
        self.__resetAction.setEnabled(usable)
        # Restore defaults restarts the simulation: it waits for a stop, and stays active at the end and in error.
        self.__restoreDefaultsAction.setEnabled(usable and not running)
        self.__labelButtons()

        lockstep = engine is not None and self.__config.deliveryPolicy is QSimulationEngine.DeliveryPolicy.Lockstep
        fastest = engine is not None and self.__config.tickPeriod == 0
        self.__tickCombo.setEnabled(usable)
        self.__deliveryCombo.setEnabled(usable and not lockstep)
        speedEditors = (self.__speedSpin, self.__speedSlider, self.__speedSliderValue, self.__speedPresets)
        for editor in speedEditors:
            editor.setEnabled(usable and not lockstep and not fastest)
        if not usable:
            unusable = self.tr("No engine") if engine is None else self.tr("Engine shut down")
            speedReason = tickNote = deliveryReason = unusable
        else:
            speedReason = (self.tr("One step per tick in lockstep") if lockstep
                           else self.tr("Ignored at the fastest tick") if fastest else "")
            deliveryReason = self.tr("The tick sets the delivery in lockstep") if lockstep else ""
            tickNote = self.tr("Fastest tick: one CPU core at 100 %") if fastest else ""
        self.__describeSettings(speedReason, tickNote, deliveryReason)
        self.__showBanner()

    def __describeSettings(self, speedReason: str, tickNote: str, deliveryReason: str) -> None:
        # A setting describes itself on its control and on its name: what it sets, its values and its default, then,
        # on a line of its own, why it is disabled or what its value costs. The zone tooltip gives only the reason.
        # A tooltip costs about a millisecond: a setting writes its own again only when what it says changes.
        Setting = QSimulationControlPanel.Setting
        Editor = QSimulationControlPanel.SpeedEditor
        engine = self.__liveEngine()
        defaults = engine.defaultConfig() if engine is not None else EngineConfig()
        locale = self.locale().name()
        presets = self.__speedPresets
        speedEditors = (self.__speedSpin, self.__speedSlider, self.__speedSliderValue, presets)
        for widget in speedEditors:
            self.__disabledReasons[widget] = speedReason
        speedKey = (speedReason, defaults.speed, locale, self.__speedEditor, self.__speedSpin.minimum(),
                    self.__speedSpin.maximum(), _itemTexts(presets))
        if self.__settingToolTipKeys.get(Setting.Speed) != speedKey:
            self.__settingToolTipKeys[Setting.Speed] = speedKey
            self.__describeSpeed(speedReason, defaults.speed)
        for setting, name, combo, period, note in (
                (Setting.TickPeriod, self.tr("Tick"), self.__tickCombo, defaults.tickPeriod, tickNote),
                (Setting.DeliveryPeriod, self.tr("Delivery"), self.__deliveryCombo, defaults.deliveryPeriod,
                 deliveryReason)):
            self.__disabledReasons[combo] = note
            key = (note, period, locale, _itemTexts(combo))
            if self.__settingToolTipKeys.get(setting) == key:
                continue
            self.__settingToolTipKeys[setting] = key
            index = combo.findData(period)
            toolTip = panelToolTip(name, self.__settingDescription(setting), combo, choices=True,
                                   default=combo.itemText(index) if index >= 0 else None, detail=note)
            combo.setToolTip(toolTip)
            label = self.__settingsForm.labelForField(combo)
            if label is not None:
                label.setToolTip(toolTip)

    def __describeSpeed(self, reason: str, default: float) -> None:
        # The three editors, and the name of the speed, which also says that a click switches the editor.
        Editor = QSimulationControlPanel.SpeedEditor
        presets = self.__speedPresets
        presetDefault = self.__speedText(default)
        roundValues = self.tr("Round values on a logarithmic scale, %1 per decade").replace(
            "%1", str(_SliderStepsPerDecade))
        # The values of the slider are notch indexes: its tooltip writes them as speeds, by valueText, and its
        # default is the notch of the default speed, if one has it.
        notches = [index for index, speed in enumerate(_SliderSpeeds) if math.isclose(speed, default)]
        values: dict[QSimulationControlPanel.SpeedEditor, tuple[QWidget, float | str | None, str]] = {
            Editor.SpinBox: (self.__speedSpin, _within(self.__speedSpin, default), ""),
            Editor.Slider: (self.__speedSlider, notches[0] if notches else None, roundValues),
            Editor.Presets: (presets, presetDefault if presets.findText(presetDefault) >= 0 else None, ""),
        }
        title, summary = self.tr("Speed"), self.__settingDescription(QSimulationControlPanel.Setting.Speed)

        def speedToolTip(editor: QSimulationControlPanel.SpeedEditor, note: str = "") -> str:
            widget, value, scaleNote = values[editor]
            valueText = self.__notchText if editor is Editor.Slider else None
            return panelToolTip(title, summary, widget, default=value, valueText=valueText,
                                choices=editor is Editor.Presets, detail=_lines(note, scaleNote, reason))

        self.__speedSpin.setToolTip(speedToolTip(Editor.SpinBox))
        slider = speedToolTip(Editor.Slider)
        self.__speedSlider.setToolTip(slider)
        self.__speedSliderValue.setToolTip(slider)
        presets.setToolTip(speedToolTip(Editor.Presets))
        self.__speedLabel.setToolTip(speedToolTip(self.__speedEditor, self.tr(
            "Click to switch between a spin box, a slider and a list of speeds")))

    def __settingDescription(self, setting: QSimulationControlPanel.Setting) -> str:
        # What each setting sets, in the words of the docstring of QSimulationEngine (T-363).
        Setting = QSimulationControlPanel.Setting
        if setting is Setting.Speed:
            return self.tr("Simulated seconds per real second; ignored at the fastest tick and in lockstep, where each "
                           "tick takes one step")
        if setting is Setting.TickPeriod:
            return self.tr("How often the engine ticks; each tick computes the steps that the elapsed time and the "
                           "speed call for, and Fastest computes one step per tick, as often as it can")
        return self.tr("How often the GUI thread receives a snapshot of the simulation; Fastest delivers as often as "
                       "it can, and lockstep ignores this setting")

    def __labelButtons(self) -> None:
        engine = self.__liveEngine()
        usable = engine is not None and not engine.isShutDown()
        runState = engine.runState() if engine is not None else None
        running = runState is QSimulationEngine.RunState.Running
        unusable = "" if usable else (self.tr("No engine") if engine is None else self.tr("Engine shut down"))
        finished = engine is not None and engine.isFinished()
        failed = runState is QSimulationEngine.RunState.Error
        restart = self.tr("Reset to restart") if failed or finished else ""
        if running:
            self.__labelButton(self.__runButton, self.tr("Pause"),
                               self.tr("Stops the ticks; the simulation keeps its state"), unusable or restart)
        else:
            self.__labelButton(self.__runButton, self.tr("Start"),
                               self.tr("Runs the engine: each tick advances the simulation"), unusable or restart)
        stepReason = unusable or restart or (self.tr("Available when stopped") if running else "")
        stepDescription = self.tr("One step of the simulation")
        self.__labelButton(self.__stepButton, self.tr("Step"), stepDescription,
                           _lines(self.tr("Its arrow also offers Tick"), stepReason))
        # An entry of a menu gives its reason on a line of its own, as a setting does.
        self.__stepAction.setToolTip(self.__composedToolTip(self.tr("Step"), stepDescription, stepReason))
        tickSummary, tickNote = self.__tickDescription()
        self.__tickAction.setToolTip(self.__composedToolTip(self.tr("Tick"), tickSummary, _lines(tickNote, stepReason)))
        resetDescription = self.tr("Back to the initial state, with the current settings")
        self.__labelButton(self.__resetButton, self.tr("Reset"), resetDescription,
                           _lines(self.tr("Its arrow also offers Restore defaults"), unusable))
        self.__resetAction.setToolTip(self.__composedToolTip(self.tr("Reset"), resetDescription, unusable))
        restoreDescription = self.tr("The default configuration of the engine and the default parameters of the "
                                     "simulation, then the initial state")
        restoreReason = unusable or (self.tr("Available when stopped") if running else "")
        self.__restoreDefaultsAction.setToolTip(self.__composedToolTip(self.tr("Restore defaults"),
                                                                       restoreDescription, restoreReason))
        # The run button keeps the width of its longer text, so the band does not shift when it toggles.
        self.__runButton.setMinimumWidth(0 if self.__compactButtons() else self.__runButtonWidth)

    def __tickDescription(self) -> tuple[str, str]:
        # What one tick computes at the configuration shown, and a note: it follows configChanged through showConfig.
        config = self.__config
        if config.tickPeriod == 0 or config.deliveryPolicy is QSimulationEngine.DeliveryPolicy.Lockstep:
            return self.tr("One tick, as when running: one step, at the fastest tick and in lockstep"), ""
        seconds = config.speed * config.tickPeriod / 1000.0
        if seconds < 1.0:
            amount = self.tr("%1 ms").replace("%1", self.locale().toString(seconds * 1000.0, "g", 4))
        else:
            amount = self.tr("%1 s").replace("%1", self.locale().toString(seconds, "g", 4))
        return (self.tr("One tick, as when running: %1 of simulated time (speed × tick period), in whole steps; "
                        "the rest waits for the next tick").replace("%1", amount),
                self.tr("In slow motion, a tick may compute no step"))

    def __ratesSummary(self) -> str:
        return self.tr("Steps, snapshots and frames per second, measured while the engine runs")

    def __compactButtons(self) -> bool:
        # A band short of width drops the texts of the buttons before it masks the speed.
        horizontal = self.__orientation is Qt.Orientation.Horizontal
        return (QSimulationControlPanel.CompactGroup.Buttons in self.__compactGroups
                or (horizontal and self.__maskLevel >= _MaskButtonTexts))

    def __labelButton(self, button: QToolButton, name: str, description: str, detail: str) -> None:
        compact = self.__compactButtons()
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly if compact
                                  else Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        button.setText("" if compact else _IconTextGap + name)
        button.setToolTip(self.__composedToolTip(name, description, detail))

    def __composedToolTip(self, title: str, summary: str, detail: str = "") -> str:
        # A tooltip without values, composed once for its texts.
        key = (title, summary, detail)
        toolTip = self.__composedToolTips.get(key)
        if toolTip is None:
            toolTip = self.__composedToolTips[key] = panelToolTip(title, summary, detail=detail)
        return toolTip

    def __showBanner(self) -> None:
        Role = QSimulationControlPanel.ColorRole
        engine = self.__liveEngine()
        runState = engine.runState() if engine is not None else None
        snapshot = engine.lastSnapshot() if engine is not None else None
        if engine is None:
            role, text = Role.Inactive, self.tr("No engine")
        elif engine.isShutDown():
            role, text = Role.Inactive, self.tr("Shut down")
        elif runState is QSimulationEngine.RunState.Error:
            role, text = Role.Error, self.tr("Error")
        elif runState is QSimulationEngine.RunState.Running and snapshot is not None and snapshot.lagging:
            role, text = Role.Lagging, self.tr("Lagging")
        elif runState is QSimulationEngine.RunState.Running:
            role, text = Role.Running, self.tr("Running")
        elif engine.isFinished():
            role, text = Role.Stopped, self.tr("Finished")
        else:
            role, text = Role.Stopped, self.tr("Stopped")
        self.__banner.setText(text)
        if role is not self.__bannerRole:
            self.__bannerRole = role
            self.__applyColors()

    def __applyColors(self) -> None:
        self.__applyStatisticsPalette()
        Role = QSimulationControlPanel.ColorRole
        for index, segmentRole in enumerate(_LoadSegmentRoles):
            self.__loadBar.setSegmentColor(index, self.color(segmentRole))
        for level, role in _LevelRoles.items():
            self.__loadBar.setLevelColor(level, self.color(role))
        error = self.color(Role.Error)
        self.__errorSummary.setStyleSheet(f"QLabel {{ color: {error.name()}; }}")
        if self.__bannerRole is None:
            return
        background = self.color(self.__bannerRole)
        text, border = _contrastingText(background), background
        if self.__bannerRole is Role.Inactive and Role.Inactive not in self.__colors:
            # The look of a disabled button: nothing to command.
            palette = self.palette()
            text = palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText)
            border = palette.color(QPalette.ColorGroup.Active, QPalette.ColorRole.Mid)
        self.__banner.setStyleSheet(
            f"QLabel {{ background-color: {background.name()}; color: {text.name()};"
            f" border: 1px solid {border.name()}; border-radius: 4px; padding: 3px 7px; font-weight: bold; }}")

    def __setErrorText(self, message: str) -> None:
        hidden = (self.__errorSummary.isHidden(), self.__errorText.isHidden())
        self.__errorText.setPlainText(message)
        lines = [line for line in message.splitlines() if line.strip()]
        self.__errorSummaryText = lines[-1].strip() if lines else ""
        self.__showErrorSummary()
        self.__errorSummary.setToolTip(panelToolTip(self.tr("Error"), self.__errorSummaryText, detail=message)
                                       if self.__errorSummaryText else "")
        self.__errorSummary.setVisible(bool(message))
        trace = QSimulationControlPanel.Block.ErrorTrace in self.__visibleBlocks
        self.__errorText.setVisible(bool(message) and trace)
        # A band takes the height of what it shows: an error that comes or goes changes it, like a block.
        if (self.__orientation is Qt.Orientation.Horizontal
                and (self.__errorSummary.isHidden(), self.__errorText.isHidden()) != hidden):
            self.__fitSize()

    def __showErrorSummary(self) -> None:
        # In a band, the summary keeps to one line, elided to the width it gets, so the length of the message never
        # changes the height of the band. A column wraps it. The tooltip gives the whole trace either way.
        label = self.__errorSummary
        band = self.__orientation is Qt.Orientation.Horizontal
        label.setWordWrap(not band)
        text = self.__errorSummaryText
        if band:
            text = label.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, label.contentsRect().width())
        label.setText(text)

    def __showConfiguration(self) -> None:
        engine = self.__liveEngine()
        snapshot = engine.lastSnapshot() if engine is not None else None
        Policy = QSimulationEngine.DeliveryPolicy
        policyTexts = {Policy.Lockstep: self.tr("Lockstep"), Policy.Latest: self.tr("Latest (push)"),
                       Policy.OnDemand: self.tr("On demand (pull)")}
        self.__flowLabel.setText(policyTexts[self.__config.deliveryPolicy] if engine is not None else _Dash)
        if engine is None:
            self.__threadLabel.setText(_Dash)
        else:
            self.__threadLabel.setText(self.tr("Separate thread") if engine.isThreaded() else self.tr("GUI thread"))
        self.__timeStepLabel.setText(self.tr("%1 ms").replace("%1", self.locale().toString(snapshot.dt * 1000, "g"))
                                     if snapshot is not None else _Dash)
        self.__screenLabel.setText(self.tr("%1 Hz").replace("%1", self.__number(self.__refreshRate, 0))
                                   if self.__refreshRate > 0.0 else self.tr("Unknown"))
        # The read-only settings are those of the editors: those of a new engine, without an engine.
        self.__fixedSpeedLabel.setText(self.__speedText(self.__config.speed))
        self.__fixedTickLabel.setText(self.__tickCombo.currentText())
        self.__fixedDeliveryLabel.setText(self.__deliveryCombo.currentText())
        parts = [label.text() for label in (self.__flowLabel, self.__threadLabel, self.__timeStepLabel,
                                            self.__screenLabel)]
        Setting = QSimulationControlPanel.Setting
        for setting, name, label in ((Setting.Speed, self.tr("speed"), self.__fixedSpeedLabel),
                                     (Setting.TickPeriod, self.tr("tick"), self.__fixedTickLabel),
                                     (Setting.DeliveryPeriod, self.tr("delivery"), self.__fixedDeliveryLabel)):
            if setting not in self.__visibleSettings:
                parts.append(f"{name} {label.text()}")
        self.__configurationLine.setText(" · ".join(parts))

    def __showSnapshotFields(self) -> None:
        # The labels skip a text equal to theirs: reading them at rest costs nothing.
        snapshot = self.__snapshot
        if snapshot is None:
            self.__timeLabel.setText(_Dash)
            self.__stepsLabel.setText(_Dash)
            return
        self.__timeLabel.setText(self.tr("%1 s").replace("%1", self.__number(snapshot.time, 3)))
        self.__stepsLabel.setText(self.locale().toString(int(snapshot.stepCount)))

    def __number(self, value: float, decimals: int) -> str:
        # The separators of the locale of the panel, as in its spin box: "7,380" and "1 476" in French.
        return self.locale().toString(float(value), "f", decimals)

    def __percent(self, value: float) -> str:
        # A share as a whole percentage: "42%" in English, "42 %" in French, by the translation.
        return self.tr("%1%").replace("%1", self.__number(value * 100.0, 0))

    def __notchText(self, notch: float) -> str:
        # A value of the speed slider, a notch index, as the speed it stands for.
        return self.__speedText(_SliderSpeeds[round(notch)])

    def __speedText(self, speed: float) -> str:
        # Two decimals and no group separator, like the spin box: "×0.50", "×1000.00" in English, "×1000,00" in French.
        locale = QLocale(self.locale())
        locale.setNumberOptions(locale.numberOptions() | QLocale.NumberOption.OmitGroupSeparator)
        return "×" + locale.toString(float(speed), "f", 2)

    def __periodText(self, period: int) -> str:
        # A period off a list reads in hertz, like the other items: 16 ms is "62.5 Hz", without a group separator.
        # A period of 0 is always listed, as "Fastest".
        if period <= 0:
            return self.tr("Fastest")
        hertz, decimals = _periodRate(period)
        locale = QLocale(self.locale())
        locale.setNumberOptions(locale.numberOptions() | QLocale.NumberOption.OmitGroupSeparator)
        return self.tr("%1 Hz").replace("%1", locale.toString(hertz, "f", decimals))


_Dash = "—"

_MinimumSpeed = 0.01
_MaximumSpeed = 1000.0

# The slider steps through round speeds, about evenly spaced on a logarithmic scale, two neighbours 7 to 25 %
# apart. Rounded to two decimals, the decade below 0.1 keeps only 0.01 to 0.09.
_SliderMantissas: tuple[str, ...] = ("1", "1.1", "1.2", "1.3", "1.4", "1.5", "1.6", "1.8", "2", "2.2", "2.5", "2.8",
                                     "3", "3.5", "4", "4.5", "5", "6", "7", "8", "9")
_SliderSpeeds: tuple[float, ...] = tuple(sorted({
    float((Decimal(mantissa).scaleb(exponent)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    for exponent in range(-2, 3) for mantissa in _SliderMantissas} | {_MaximumSpeed}))
_SliderStepsPerDecade = len(_SliderMantissas)

_SpeedPresets: tuple[float, ...] = (0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0)

# Marks the item a period list adds for a value off the list.
_CustomItemRole = Qt.ItemDataRole.UserRole + 1

# The decimals of the frequency of a period off a list are at most this many: enough for periods up to an hour.
_MaximumRateDecimals = 9

_DetailBlocks: dict[QSimulationControlPanel.Detail, QSimulationControlPanel.Block] = {
    QSimulationControlPanel.Detail.Minimal: QSimulationControlPanel.Block.Simulation,
    QSimulationControlPanel.Detail.Partial: (QSimulationControlPanel.Block.Simulation
                                             | QSimulationControlPanel.Block.EffectiveSpeed
                                             | QSimulationControlPanel.Block.Loads),
    QSimulationControlPanel.Detail.Extended: (QSimulationControlPanel.Block.Simulation
                                              | QSimulationControlPanel.Block.EffectiveSpeed
                                              | QSimulationControlPanel.Block.Loads
                                              | QSimulationControlPanel.Block.Rates
                                              | QSimulationControlPanel.Block.Configuration
                                              | QSimulationControlPanel.Block.ErrorTrace),
}

_AllSettings = (QSimulationControlPanel.Setting.Speed | QSimulationControlPanel.Setting.TickPeriod
                | QSimulationControlPanel.Setting.DeliveryPeriod)

_DetailSettings: dict[QSimulationControlPanel.Detail, QSimulationControlPanel.Setting] = {
    QSimulationControlPanel.Detail.Minimal: QSimulationControlPanel.Setting.Speed,
    QSimulationControlPanel.Detail.Partial: QSimulationControlPanel.Setting.Speed,
    QSimulationControlPanel.Detail.Extended: _AllSettings,
}

_AllCompactGroups = (QSimulationControlPanel.CompactGroup.Bars | QSimulationControlPanel.CompactGroup.Details
                     | QSimulationControlPanel.CompactGroup.Buttons | QSimulationControlPanel.CompactGroup.Spacing)

_CompactSpacing = 2

# The size of the rates and of the configuration, relative to the font of the panel.
_StatisticsFontScale = 0.875

# Command icons: their size relative to the style's, and the gap the style leaves before their text, widened.
_IconScale = 0.8
_IconTextGap = " "

# A compact line wraps only after the separator of its parts, never within a part: its spaces are no-break spaces,
# and a word joiner blocks each other break opportunity.
_PartSeparator = "·"
_NoBreakSpace = "\u00a0"
_WordJoiner = "\u2060"

# The information under the load bar: at most three per page, and at most three pages side by side.
_InformationsPerPage = 3
_MaxInformationColumns = 3

# The largest size of a widget, QWIDGETSIZE_MAX in C++: no maximum.
_MaxWidgetSize = (1 << 24) - 1

# The page markers: the room around a dot, and its smallest diameter, in pixels.
_MarkerMargin = 3
_MinimumMarkerDiameter = 6

# How a band shares the width it has to spare: the settings get one part, the information three.
_SettingsStretch = 1
_InformationStretch = 3

# Masking levels of a band, in the order things are masked when the width runs short.
_MaskDetails = 1
_MaskProgress = 2
_MaskReducedBars = 3
_MaskBars = 4
_MaskOtherSettings = 5
_MaskButtonTexts = 6
_MaskSpeed = 7

_MarginMetrics = (QStyle.PixelMetric.PM_LayoutLeftMargin, QStyle.PixelMetric.PM_LayoutTopMargin,
                  QStyle.PixelMetric.PM_LayoutRightMargin, QStyle.PixelMetric.PM_LayoutBottomMargin)

_Role = QSimulationControlPanel.ColorRole

# The segments of the load bar: those of the engine thread, then those of the GUI thread.
_LoadSegmentRoles = (_Role.Compute, _Role.Copy, _Role.Slots, _Role.Drawing, _Role.OtherWork)
_EngineLoadIndexes = range(0, 2)
_GuiLoadIndexes = range(2, 5)
_OtherLoadIndex = _LoadSegmentRoles.index(_Role.OtherWork)

# How far below 0, as a share of a core, the rest of the GUI thread must fall before the tooltip explains why Other is
# 0: a smaller gap is the noise between wall time and processor time.
_OtherClampTolerance = 0.01

_LevelRoles = {QSegmentedBar.Level.Normal: _Role.NormalLoad, QSegmentedBar.Level.Warning: _Role.HighLoad,
               QSegmentedBar.Level.Critical: _Role.SaturatedLoad}

# The load from which the core that the engine and the GUI share is saturated.
_SharedThreadSaturation = 0.95

# (light theme, dark theme); ColorRole.Inactive follows the palette instead (color()).
_DefaultColors: dict[QSimulationControlPanel.ColorRole, tuple[str, str]] = {
    _Role.Stopped: ("#1d4ed8", "#5b8def"),
    _Role.Running: ("#15803d", "#34c06b"),
    _Role.Lagging: ("#b45309", "#f0a540"),
    _Role.Error: ("#b91c1c", "#f26b6b"),
    # The parts of the load: one family of hues per thread, each part apart from the others by hue and lightness, the
    # five checked for colour blindness (validator of the dataviz skill, all pairs). No green, orange or red: those are
    # the colours of the levels.
    _Role.Compute: ("#3065cc", "#2559bf"),
    _Role.Copy: ("#37c5dd", "#00a6be"),
    _Role.Slots: ("#a882f0", "#906ad5"),
    _Role.Drawing: ("#8a1586", "#972692"),
    _Role.OtherWork: ("#cc527f", "#cc527f"),
    _Role.NormalLoad: ("#15803d", "#34c06b"),
    _Role.HighLoad: ("#b45309", "#f0a540"),
    _Role.SaturatedLoad: ("#b91c1c", "#f26b6b"),
}


def _defaultColor(role: QSimulationControlPanel.ColorRole, dark: bool) -> QColor:
    """Couleur par défaut d'un rôle, pour un thème clair ou sombre."""
    return QColor(_DefaultColors[role][1 if dark else 0])


def _isDark(palette: QPalette) -> bool:
    """Vrai si la palette est celle d'un thème sombre."""
    return palette.color(QPalette.ColorRole.Window).lightness() < 128


def _relativeLuminance(color: QColor) -> float:
    """Luminance relative d'une couleur, au sens du WCAG."""
    def linear(channel: float) -> float:
        return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
    return 0.2126 * linear(color.redF()) + 0.7152 * linear(color.greenF()) + 0.0722 * linear(color.blueF())


def _contrastingText(background: QColor) -> QColor:
    """Le noir ou le blanc, celui qui contraste le plus avec `background`."""
    return QColor("#000000") if _relativeLuminance(background) > 0.179 else QColor("#ffffff")


def _reaches(load: float, limit: float) -> bool:
    """Vrai si la charge `load` atteint `limit`, à l'arrondi des réels près."""
    return load >= limit or math.isclose(load, limit)


def _nearestSliderStep(speed: float) -> int:
    """La position du curseur la plus proche de `speed`, en échelle logarithmique."""
    if speed <= 0.0:
        return 0
    target = math.log10(speed)
    return min(range(len(_SliderSpeeds)), key=lambda index: abs(math.log10(_SliderSpeeds[index]) - target))


def _valueLabel() -> QLabel:
    """Label d'une valeur, dont la largeur ne dépend pas du texte courant."""
    label = QLabel()
    label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
    return label


def _measureLabel() -> QMeasureLabel:
    """Label de taille fixe d'une valeur lue sur le minuteur, aligné à gauche comme les autres valeurs."""
    label = QMeasureLabel()
    label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    return label


def _wrappedLabel() -> QLabel:
    """Label sur plusieurs lignes au besoin, dont la largeur ne dépend pas du texte."""
    label = QLabel()
    label.setWordWrap(True)
    label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
    return label


def _scaleFont(font: QFont, factor: float) -> None:
    """Multiplie la taille de `font` par `factor`, qu'elle soit en points ou en pixels."""
    if font.pointSizeF() > 0.0:
        font.setPointSizeF(font.pointSizeF() * factor)
    else:
        font.setPixelSize(max(1, round(font.pixelSize() * factor)))


def _sectionFont(font: QFont) -> QFont:
    """Police d'un titre de zone : en gras."""
    titleFont = QFont(font)
    titleFont.setBold(True)
    return titleFont


def _rule() -> QFrame:
    """Filet horizontal entre deux zones."""
    rule = QFrame()
    rule.setFrameShape(QFrame.Shape.HLine)
    rule.setFrameShadow(QFrame.Shadow.Sunken)
    return rule


def _formRows(form: QFormLayout, reasons: Mapping[QWidget, str]) -> list[tuple[str, str]]:
    """Les lignes d'un formulaire, visibles ou non : le libellé et le texte de la valeur.

    Un contrôle grisé ajoute sa raison, tirée de `reasons`.
    """
    rows = []
    for row in range(form.rowCount()):
        labelItem = form.itemAt(row, QFormLayout.ItemRole.LabelRole)
        fieldItem = form.itemAt(row, QFormLayout.ItemRole.FieldRole)
        label = labelItem.widget() if labelItem is not None else None
        field = fieldItem.widget() if fieldItem is not None else None
        if not isinstance(label, QLabel) or field is None:
            continue
        if isinstance(field, QLabel):
            value = field.text()
        elif isinstance(field, QComboBox):
            value = field.currentText()
        elif isinstance(field, QAbstractSpinBox):
            value = field.text()
        else:
            continue
        reason = reasons.get(field, "")
        if not field.isEnabled() and reason:
            value = f"{value} ({reason})"
        rows.append((label.text(), value))
    return rows


def _zoneToolTip(title: str, summary: str, groups: list[tuple[str, list[tuple[str, str]]]]) -> str:
    """L'infobulle d'une zone, par `panelToolTip` : le titre, la phrase, puis une ligne « libellé : valeur » par valeur.

    Un groupe qui a un titre le donne sur sa propre ligne, avant ses valeurs.
    """
    lines: list[str] = []
    for heading, rows in groups:
        if heading:
            lines.append(f"{heading}:")
        lines.extend(f"{label}: {value}" for label, value in rows)
    return panelToolTip(title, summary, detail="\n".join(lines))


def _lines(*parts: str) -> str:
    """Les textes non vides de *parts*, un par ligne : le détail d'une infobulle."""
    return "\n".join(part for part in parts if part)


def _itemTexts(combo: QComboBox) -> tuple[str, ...]:
    """Les textes des éléments de *combo*, dans l'ordre."""
    return tuple(combo.itemText(index) for index in range(combo.count()))


def _within(widget: QDoubleSpinBox, value: float) -> float | None:
    """*value* s'il tient entre les bornes de *widget*, sinon ``None`` : une valeur par défaut qu'il peut écrire."""
    return value if widget.minimum() <= value <= widget.maximum() else None


def _sameRows(pages: list[list[tuple[QLabel | None, QWidget]]],
              others: list[list[tuple[QLabel | None, QWidget]]]) -> bool:
    """Vrai si les deux listes de pages tiennent les mêmes widgets, page par page et dans le même ordre."""
    if [len(rows) for rows in pages] != [len(rows) for rows in others]:
        return False
    return all(widget is other for rows, otherRows in zip(pages, others) for row, otherRow in zip(rows, otherRows)
               for widget, other in zip(row, otherRow))


def _pageHeight(page: QWidget, width: int) -> int:
    """La hauteur de `page` dans la largeur `width`, si elle en dépend ; sinon, sa hauteur minimale."""
    height = page.heightForWidth(width) if page.hasHeightForWidth() else -1
    return height if height >= 0 else page.minimumSizeHint().height()


def _naturalWidth(page: QWidget) -> int:
    """La largeur naturelle de `page` : sa taille idéale, au moins sa taille minimale, comme la lui donne un layout."""
    return max(page.sizeHint().width(), page.minimumSizeHint().width())


def _wholeParts(text: str) -> str:
    """`text`, des parties séparées par « · », qui ne passe à la ligne qu'après un « · ».

    Chaque partie reste entière (`_unbreakable`), et l'espace qui précède
    le « · » devient insécable : le « · » reste en fin de ligne. Seul
    l'espace qui le suit permet un retour à la ligne.
    """
    return f"{_NoBreakSpace}{_PartSeparator} ".join(_unbreakable(part.strip()) for part in text.split(_PartSeparator))


def _unbreakable(text: str) -> str:
    """`text`, qui ne passe jamais à la ligne : ni à ses espaces, ni après une barre oblique ou un trait d'union.

    Les espaces deviennent insécables, et un gluon de mots (U+2060) bloque
    chaque autre point de coupure, celui de « steps/s » par exemple. Les
    points de coupure viennent des règles d'Unicode : une traduction reste
    entière, quel que soit son texte.
    """
    text = text.replace(" ", _NoBreakSpace)
    finder = QTextBoundaryFinder(QTextBoundaryFinder.BoundaryType.Line, text)
    cuts: list[int] = []
    position = finder.toNextBoundary()
    while 0 < position < len(text):
        cuts.append(position)
        position = finder.toNextBoundary()
    for position in reversed(cuts):
        text = text[:position] + _WordJoiner + text[position:]
    return text


def _rowTexts(rows: list[tuple[QLabel, QLabel]]) -> list[tuple[str, str]]:
    """Le texte des lignes « nom, valeur » : celui du nom et celui de la valeur."""
    return [(name.text(), field.text()) for name, field in rows]


def _rowsText(rows: list[tuple[QLabel, QLabel]]) -> str:
    """Texte des lignes « nom, valeur », une ligne « nom : valeur » par ligne."""
    return "\n".join(f"{name}: {value}" for name, value in _rowTexts(rows))


def _selectData(combo: QComboBox, value: int, customText: str) -> None:
    """Sélectionne l'élément qui porte `value`, en l'ajoutant au besoin avec le texte `customText`.

    Une valeur hors de la liste y prend un seul élément de plus, remplacé à
    chaque changement : la liste ne grandit jamais. L'élément ajouté reprend
    `customText` à chaque appel, écrit par exemple dans une autre langue.
    """
    for index in reversed(range(combo.count())):
        if combo.itemData(index, _CustomItemRole) and combo.itemData(index) != value:
            combo.removeItem(index)
    index = combo.findData(value)
    if index < 0:
        combo.addItem(customText, value)
        index = combo.count() - 1
        combo.setItemData(index, True, _CustomItemRole)
    elif combo.itemData(index, _CustomItemRole):
        combo.setItemText(index, customText)
    combo.setCurrentIndex(index)


def _periodRate(period: int) -> tuple[float, int]:
    """La fréquence d'une période en millisecondes, arrondie pour l'affichage, et son nombre de décimales.

    La fréquence garde une décimale au plus, sans zéro final : 16 ms donne
    62,5 Hz, et 20 ms donne 50 Hz. Une période de plus de 100 ms en garde
    davantage, juste assez pour que `periodForRate` rende la même période :
    150 ms donne 6,67 Hz, et non 6,7 Hz, qui reviendrait à 149 ms.
    """
    exact = 1000.0 / period
    decimals = 1
    hertz = round(exact, decimals)
    while periodForRate(hertz) != period and decimals < _MaximumRateDecimals:
        decimals += 1
        hertz = round(exact, decimals)
    while decimals > 0 and round(hertz, decimals - 1) == hertz:
        decimals -= 1
    return hertz, decimals
