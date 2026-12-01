"""Parcourir un domaine de valeurs depuis une barre de repères et de boutons.

`QDomainExplorerBox` est la classe à connaître. C'est une barre compacte, de la hauteur d'un
bouton, qui parcourt le domaine d'un autre widget : ses repères y sautent, ses boutons le ramènent
à sa valeur par défaut, en tirent une valeur au hasard ou le balaient pas à pas.

Les autres classes du module relient la barre à ce widget. `QDomainBinding` est le contrat de
cette liaison, et `QCallbackDomainBinding` en compose une à partir de fonctions, sans classe
dérivée. Les autres sont prêtes à l'emploi pour les widgets courants de Qt :
`QSliderDomainBinding`, `QSpinBoxDomainBinding`, `QDoubleSpinBoxDomainBinding`,
`QComboBoxDomainBinding`, `QListViewDomainBinding`, `QCurrentIndexDomainBinding`,
`QButtonDomainBinding` et `QButtonGroupDomainBinding`.

Dépendances locales : ``core/q_abstract_object``, pour `QAbstractObject`, la base qui
fait de `QDomainBinding` une classe abstraite. Pour le reste, le module ne dépend que de PySide6 et
de la bibliothèque standard. Le module ``shiboken6``, livré avec PySide6, sert à une seule chose :
savoir si l'objet C++ d'un pilote existe encore (``shiboken6.isValid``), quand Qt l'a détruit
pendant qu'un suiveur en garde une référence Python.
"""

from __future__ import annotations

import functools
import math
import random

import shiboken6
from abc import abstractmethod
from typing import Any, ClassVar, Final, Protocol, cast, override, runtime_checkable
from collections.abc import Callable, Hashable, Sequence
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal
from enum import Enum, auto
from dataclasses import dataclass

from PySide6.QtCore import (Qt, Signal, Slot,
                            QObject,QEvent,
                            QTimer, QElapsedTimer,
                            QPointF, QRect, QRectF, QSize,
                            )
from PySide6.QtGui import ( QEnterEvent, QFocusEvent, QHelpEvent, QKeyEvent, QMouseEvent, QPaintEvent,
                            QColor, QFont, QFontDatabase, QPalette, QPen, QPainter, QPainterPath,
                          )
from PySide6.QtWidgets import ( QWidget,
                                QSizePolicy, QStyle, QStyleOption, QStyleOptionButton, QStyleOptionFrame,
                                QToolTip,
                                QAbstractButton, QAbstractSlider, QButtonGroup, QComboBox,
                                QDoubleSpinBox, QListView, QSpinBox,
                              )

from ..core.q_abstract_object import QAbstractObject


class QDomainExplorerBox(QWidget):
    """Widget qui parcourt un domaine de positions par des repères, des actions et des animations.

    Un `QSlider` ou un `QDoubleSpinBox` choisit une valeur, une à la fois. Explorer l'effet d'un
    paramètre demande plus : revenir à une valeur de référence, sauter à une extrémité, essayer une
    valeur au hasard, ou balayer toute la plage pour voir la réponse évoluer. `QDomainExplorerBox`
    réunit ces gestes dans une barre compacte, de la hauteur d'un bouton, que l'on place à côté du
    widget qu'elle pilote.

    La barre montre un axe à repères, encadré de boutons d'action. À gauche, deux actions
    instantanées : revenir à la valeur par défaut et tirer une position au hasard. À droite, deux
    animations qui parcourent le domaine pas à pas. Le widget ne connaît pas le domaine lui-même :
    un `QDomainBinding`, donné par `setBinding`, traduit chacun de ses gestes en un déplacement dans
    l'élément lié, par exemple la valeur d'un `QDoubleSpinBox`. Le module offre des bindings prêts à
    l'emploi pour les widgets courants de Qt.

    .. rubric:: Repères

    L'axe représente le domaine entier, normalisé de ``0.0`` (premier repère) à ``1.0`` (dernier).
    Les `markerCount` repères s'y répartissent uniformément : le repère *i* est à la position
    :math:`i / (n - 1)`, que donne `markerPosition`. Activer un repère, par un clic, au clavier ou
    par `activateMarker`, émet `markerActivated` avec son indice, puis `positionRequested` avec sa
    position. Le binding place alors le domaine à la position la plus proche.

    Seul le repère survolé, pressé ou qui a le focus affiche son glyphe ; les autres se confondent
    avec l'axe. `setMarkerVisible` masque un repère : il garde sa place sur l'axe, mais n'est plus ni
    dessiné ni activable. `setMarkerEnabled` le désactive sans le masquer.

    L'infobulle d'un repère se compose au moment où elle s'affiche, comme une vue demande
    ``ToolTipRole`` à son modèle. `markerToolTip` la rend, selon trois sources prises dans l'ordre.
    D'abord la liste de `setMarkerToolTips`, si elle compte un texte par repère : par exemple
    « Faux » et « Vrai » pour un domaine de deux positions. Ensuite le binding, par
    `QDomainBinding.markerToolTip` : un binding numérique y donne la valeur où mène le repère, lue
    dans son domaine courant. Enfin la position du repère en pourcentage, comme « go to 50% ».
    L'infobulle suit donc le domaine quand il change, sans rien recalculer.

    .. rubric:: Actions et animations

    Les boutons portent les valeurs de `Action`. `Action.ResetToDefault` et `Action.Randomize` sont
    instantanées : elles émettent `triggered`, et le binding ramène le domaine à sa valeur par défaut
    ou le place à une position tirée au hasard. `Action.AnimWrap` et `Action.AnimBounce` démarrent
    une animation, ou l'arrêtent si c'est la leur qui est en cours. Le bouton de l'animation en cours
    affiche ⏸.

    Une animation part de la position courante du domaine et l'avance d'une position à chaque pas,
    le premier aussitôt. `AnimationMode.Wrap` va vers la droite et reprend au début après la dernière
    position. `AnimationMode.Bounce` change de sens à chaque extrémité. Un curseur glisse sur l'axe
    d'une position à la suivante. Chaque pas émet `animationStepped`, et chaque démarrage ou arrêt
    émet `animationStateChanged`. Arrêter laisse le domaine où il est, et relancer reprend de là :
    arrêter puis relancer tient lieu de pause.

    Pendant une animation, activer un repère ou une action instantanée arrête d'abord l'animation,
    puis agit. Activer l'autre animation change de mode. La touche Échap arrête l'animation.

    `activateMarker` et `activateAction` suivent exactement le chemin d'un clic, avec les mêmes
    règles et les mêmes signaux, comme `QAbstractButton.click`. `startAnimation` et `stopAnimation`
    fixent plutôt un état, comme `QAbstractButton.setChecked` : démarrer l'animation déjà en cours ne
    change rien. `setActionVisible` masque un bouton, qui ne prend alors plus de largeur, et
    `setActionEnabled` le désactive.

    .. rubric:: Vitesse des animations

    Deux réglages fixent la cadence. `stepInterval` est le rythme de base, choisi par le programmeur :
    le temps entre deux pas à vitesse normale, 500 ms par défaut. `speedFactor` est l'ajustement de
    l'utilisateur pendant l'usage : les touches ``+`` et ``-`` le multiplient ou le divisent par
    `speedFactorStep`, dans les bornes de `speedFactorRange`. Un pas a lieu toutes les
    ``stepInterval() / speedFactor()`` millisecondes : à un facteur de ``2.0``, l'animation va deux
    fois plus vite.

    .. rubric:: Sans binding

    Sans binding, le widget suit une position à lui, sur ses propres repères. Un repère activé l'y
    place, `Action.ResetToDefault` la ramène au premier repère, `Action.Randomize` la tire au hasard,
    et une animation l'avance d'un repère par pas. Le curseur d'animation la suit. Le widget n'agit
    alors sur rien d'autre : c'est à l'appelant de se connecter à ses signaux.

    .. rubric:: Repliement

    Un bouton étroit, à gauche par défaut, replie la barre sur lui seul ou la déplie. Il porte
    l'indicateur de dépliage du style, celui des branches d'un arbre. Replier ne fait que cacher :
    une animation en cours continue, signalée par un point de couleur d'accent sur le bouton, et les
    repères et actions restent activables par programmation. `setCollapsed` replie le widget par
    programmation, et `collapsedChanged` signale chaque changement. `setCollapseButtonPosition` place
    le bouton à droite, et `setCollapsible` le retire.

    .. rubric:: Pilote et suiveurs

    Plusieurs explorateurs peuvent agir ensemble. `addFollower` fait d'un explorateur le pilote d'un
    autre, son suiveur : chaque geste sur le pilote, par la souris, le clavier ou le code, est rejoué
    chez chacun de ses suiveurs, avec leur propre binding. Le contrôle va dans un seul sens : un
    suiveur reste libre de ses gestes et n'agit jamais sur son pilote.

    .. list-table::
       :header-rows: 1
       :widths: 25 75

       * - Geste sur le pilote
         - Effet chez chaque suiveur
       * - Repère
         - Le suiveur active son repère le plus proche en position relative. Rien si ce repère y est
           masqué ou désactivé.
       * - Action instantanée
         - Le suiveur la rejoue : chacun revient à sa propre valeur par défaut, ou tire sa propre
           position. Rien si l'action y est masquée ou désactivée.
       * - Animation
         - Le pilote n'anime jamais lui-même : il démarre ou arrête l'animation de chaque suiveur.
           Son bouton affiche ⏸ tant qu'au moins un suiveur anime dans ce mode.
       * - Vitesse, repliement
         - Relayés. Un suiveur replié par son pilote reste dépliable à la main.

    `animationState` et `animationMode` d'un pilote résument ceux de ses suiveurs. Un explorateur est
    pilote ou suiveur, jamais les deux, et ne suit qu'un pilote : la dernière connexion l'emporte. Un
    suiveur détruit est retiré de lui-même, et `removeFollower` le retire à la main. Désactiver un
    pilote suspend ses commandes sans toucher ses suiveurs.

    .. rubric:: Clavier

    Tab et Maj+Tab passent d'un groupe d'éléments au suivant, dans l'ordre d'affichage : bouton de
    repliement, actions instantanées, repères, puis animations. Chaque groupe retient son dernier
    élément focalisé.

    .. list-table::
       :header-rows: 1
       :widths: 30 70

       * - Touche
         - Effet
       * - Flèches gauche et droite
         - Déplacent le focus dans le groupe, sans boucler.
       * - Origine, Fin
         - Placent le focus au début ou à la fin du groupe.
       * - Espace, Entrée
         - Activent l'élément qui a le focus, comme un clic.
       * - Échap
         - Arrête l'animation en cours. Sans animation, la touche passe au parent, par exemple à une
           boîte de dialogue.
       * - ``+``, ``-``
         - Multiplient ou divisent `speedFactor` par `speedFactorStep`.

    .. rubric:: Dimensions

    La hauteur est fixe : celle d'un bouton du style courant. En largeur, `minimumSizeHint`
    additionne les boutons visibles, de `buttonWidth` chacun, les repères, de `markerWidth` chacun,
    et le bouton de repliement. `sizeHint` vaut `preferredWidth` si elle est définie, sinon ce
    minimum. Toute largeur au-delà du minimum va à l'axe : les boutons gardent leur largeur, et les
    repères s'écartent.

    `preferredWidth` n'est qu'une suggestion à la mise en page. Pour imposer une largeur, on emploie
    `QWidget.setFixedWidth`, ou `QWidget.setMinimumWidth` et `QWidget.setMaximumWidth` pour des
    bornes.

    .. rubric:: Apparence

    Le fond est celui d'un champ de saisie du style courant, comme celui d'un `QSpinBox` voisin. Les
    couleurs viennent de la palette : `QPalette.ColorRole.Text` pour les glyphes,
    `QPalette.ColorRole.Accent` pour l'animation et le focus. Avec le style windows11, les glyphes
    viennent de sa police d'icônes ; avec les autres styles, ils sont tracés.

    See Also:
        `QDomainBinding`, `QDoubleSpinBoxDomainBinding`, `QCallbackDomainBinding`.
    """

    # -------------------------------------------------------------- enumerations

    class AnimationMode(Enum):
        """Le sens de parcours d'une animation. Voir `startAnimation`."""

        Wrap = auto()
        """Vers la droite ; après la dernière position, l'animation reprend à la première."""
        Bounce = auto()
        """Vers la droite puis vers la gauche, en changeant de sens à chaque extrémité. Le sens se conserve
        d'une animation à la suivante.
        """

        def action(self) -> QDomainExplorerBox.Action | None:
            """Rend le bouton qui déclenche ce mode.

            Returns:
                L'`Action` associée, ou ``None`` si aucun bouton ne déclenche ce mode.
            """
            return next((a for a in QDomainExplorerBox.Action if a.animationMode() is self), None)

    class AnimationState(Enum):
        """L'état de l'animation. Voir `animationState`."""

        Idle = auto()
        """Aucune animation en cours."""
        Running = auto()
        """Une animation est en cours ; pour un pilote, chez au moins un suiveur."""

    class Action(Enum):
        """Les boutons d'action, dans l'ordre d'affichage.

        Les actions instantanées, sans `animationMode`, se placent à gauche de l'axe ; les animations, à
        droite.
        """

        ResetToDefault = auto()
        """Ramène le domaine à sa valeur par défaut (voir `QDomainBinding.resetToDefault`), ou, sans
        binding, au premier repère.
        """
        Randomize = auto()
        """Place le domaine à une position tirée au hasard (voir `QDomainBinding.randomIndex`)."""
        AnimWrap = auto()
        """Démarre ou arrête une animation `AnimationMode.Wrap`."""
        AnimBounce = auto()
        """Démarre ou arrête une animation `AnimationMode.Bounce`."""

        def animationMode(self) -> QDomainExplorerBox.AnimationMode | None:
            """Rend le mode d'animation que déclenche ce bouton.

            Returns:
                L'`AnimationMode` correspondant, ou ``None`` pour une action instantanée.
            """
            match self:
                case QDomainExplorerBox.Action.AnimWrap:
                    return QDomainExplorerBox.AnimationMode.Wrap
                case QDomainExplorerBox.Action.AnimBounce:
                    return QDomainExplorerBox.AnimationMode.Bounce
                case _:
                    return None

    class CollapseButtonPosition(Enum):
        """Le côté du bouton de repliement. Voir `collapseButtonPosition`."""

        Left = auto()
        """À l'extrême gauche du widget."""
        Right = auto()
        """À l'extrême droite du widget."""

    # ------------------------------------------------------------------ signals

    collapsedChanged = Signal(bool, arguments=["collapsed"])
    """Émis quand le widget se replie ou se déplie.

    Args:
        collapsed: ``True`` si le widget vient de se replier.
    """
    markerActivated = Signal(int, arguments=["index"])
    """Émis quand un repère est activé, juste avant `positionRequested`.

    Args:
        index: L'indice du repère, de ``0`` à ``markerCount() - 1``.
    """
    positionRequested = Signal(float, arguments=["position"])
    """Émis quand un repère est activé, juste après `markerActivated`. Le binding y place le domaine.

    Args:
        position: La position normalisée du repère, de ``0.0`` à ``1.0``.
    """
    triggered = Signal(Action, arguments=["action"])
    """Émis quand une action instantanée est activée. Le binding l'exécute alors.

    Args:
        action: `Action.ResetToDefault` ou `Action.Randomize`.
    """
    animationStepped = Signal(AnimationMode, arguments=["mode"])
    """Émis à chaque pas d'une animation. Le binding y avance le domaine d'une position.

    Args:
        mode: Le mode de l'animation en cours.
    """
    animationStateChanged = Signal(AnimationState, arguments=["state"])
    """Émis quand une animation démarre ou s'arrête.

    Un changement de mode émet `AnimationState.Idle`, puis `AnimationState.Running`. Un pilote
    l'émet quand l'état résumé de ses suiveurs change.

    Args:
        state: Le nouvel état.
    """
    speedFactorChanged = Signal(float, arguments=["factor"])
    """Émis quand le facteur de vitesse change. Un pilote le relaie alors à ses suiveurs.

    Args:
        factor: Le nouveau facteur.
    """

    # ------------------------------------------------------- static information

    DefaultMarkerCount: Final[int] = 3
    """Le nombre de repères d'un nouveau widget : ``3``."""
    DefaultButtonWidth: Final[int] = 18
    """La largeur d'un bouton par défaut, en pixels, à la hauteur standard : ``18``."""
    MinimumButtonWidth: Final[int] = 16
    """La plus petite largeur d'un bouton ou d'un repère, en pixels, à la hauteur standard : ``16``."""
    RecommendedButtonWidthRange: Final[tuple[int, int]] = (16, 24)
    """La plage conseillée pour `setButtonWidth`, en pixels : de ``16`` à ``24``.

    ``24`` est la largeur d'une flèche de `QSpinBox` avec le style windows11. La plage n'est qu'une
    indication : seul le minimum est imposé.
    """

    # --------------------------------------------------------------------------

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit un explorateur de `DefaultMarkerCount` repères, sans binding.

        Args:
            parent: Le widget parent.
        """
        super().__init__(parent)
        self.__markerCount: int = self.DefaultMarkerCount
        self.__markerVisible: list[bool] = [True] * self.__markerCount
        self.__markerEnabled: list[bool] = [True] * self.__markerCount
        self.__markerToolTips: list[str] = []
        self.__actionVisible: dict[QDomainExplorerBox.Action, bool] = dict.fromkeys(QDomainExplorerBox.Action, True)
        self.__actionEnabled: dict[QDomainExplorerBox.Action, bool] = dict.fromkeys(QDomainExplorerBox.Action, True)
        self.__actionToolTips: dict[QDomainExplorerBox.Action, str] = self.__defaultToolTips()
        self.__preferredWidth: int | None = None
        self.__buttonWidth: int | None = None
        self.__markerWidth: int | None = None
        self.__binding: QDomainBinding[object, Any] | None = None
        self.__collapsible: bool = True
        self.__collapsed: bool = False
        self.__collapseButtonPosition: QDomainExplorerBox.CollapseButtonPosition = (
            QDomainExplorerBox.CollapseButtonPosition.Left)

        self.__hover: _QTarget | None = None
        self.__pressed: _QTarget | None = None
        self.__pressedByKey: bool = False
        self.__focus: _QTarget | None = None
        self.__lastInGroup: dict[int, _QTarget] = {}  # focus memory, per focus group (see __groupIndex)
        self.__animatedAction: QDomainExplorerBox.Action | None = None
        self.__cursorFrom: float = 0.0   # normalized positions the cursor glides between
        self.__cursorTo: float = 0.0
        self.__ownIndex: int = 0         # domain position followed without a binding (marker index)
        self.__ownDirection: int = 1

        self.__engine: QDomainExplorerBox._AnimationEngine = QDomainExplorerBox._AnimationEngine(self)
        self.__engine.stepped.connect(self.__advanceAnimation)
        self.__engine.frameRequested.connect(self.update)
        self.__engine.stateChanged.connect(self.__relayEngineState)
        self.__engine.speedFactorChanged.connect(self.speedFactorChanged)

        self.__leader: QDomainExplorerBox | None = None
        self.__followers: list[QDomainExplorerBox] = []
        self.__followerLinks: dict[QDomainExplorerBox, Callable[..., None]] = {}  # destroyed → forget
        self.__relayState: QDomainExplorerBox.AnimationState = QDomainExplorerBox.AnimationState.Idle
        self.markerActivated.connect(self.__relayMarker)
        self.triggered.connect(self.__relayAction)
        self.speedFactorChanged.connect(self.__relaySpeedFactor)
        self.collapsedChanged.connect(self.__relayCollapsed)

        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setMouseTracking(True)

    # ============================================================== API markers

    def markerCount(self) -> int:
        """Le nombre de repères de l'axe, au moins ``2``.

        Les repères se répartissent uniformément sur l'axe. Changer leur nombre garde l'état, visible et
        activable, des repères qui restent ; les nouveaux sont visibles et activables. Avec un binding,
        le nombre ne dépasse pas la taille du domaine, sans descendre sous ``2``, et `setBinding` le
        règle par `QDomainBinding.markerCountHint`.

        Par défaut : `DefaultMarkerCount`, soit ``3``.
        """
        return self.__markerCount

    @Slot(int)
    def setMarkerCount(self, count: int) -> None:
        """Change le nombre de repères.

        Args:
            count: Le nouveau nombre. Avec un binding, il est ramené à la taille du domaine, sans
                descendre sous ``2``.

        Raises:
            ValueError: Si *count* est inférieur à ``2``.
        """
        if count < 2:
            raise ValueError("markerCount must be >= 2")
        if self.__binding is not None:
            count = max(2, min(count, self.__binding.size()))
        if count == self.__markerCount:
            return
        keep = min(count, self.__markerCount)
        self.__markerVisible = self.__markerVisible[:keep] + [True] * (count - keep)
        self.__markerEnabled = self.__markerEnabled[:keep] + [True] * (count - keep)
        self.__markerCount = count
        self.__hover = self.__pressed = None
        if isinstance(self.__focus, int) and not self.__isEligible(self.__focus):
            self.__refocusAfterLoss(self.__focus)
        lastMarker = self.__lastInGroup.get(self._MarkerGroup)
        if isinstance(lastMarker, int) and lastMarker >= count:
            del self.__lastInGroup[self._MarkerGroup]
        self.__ownIndex = min(self.__ownIndex, count - 1)
        self.updateGeometry()
        self.update()

    def markerPosition(self, index: int) -> float:
        """Calcule la position normalisée du repère *index*, de ``0.0`` à ``1.0``.

        Args:
            index: L'indice du repère, de ``0`` à ``markerCount() - 1``.

        Returns:
            ``index / (markerCount() - 1)``.

        Raises:
            IndexError: Si *index* est hors de ``0`` à ``markerCount() - 1``.
        """
        return self.__checkedMarker(index) / (self.__markerCount - 1)

    def isMarkerVisible(self, index: int) -> bool:
        """Vrai si le repère d'indice *index* est visible.

        Un repère masqué garde sa place sur l'axe, mais n'est ni dessiné ni activable. Masquer le repère
        qui a le focus fait passer le focus à un autre élément. Un indice hors de ``0`` à
        ``markerCount() - 1`` lève `IndexError`, ici comme dans `setMarkerVisible`.

        Par défaut : ``True``.
        """
        return self.__markerVisible[self.__checkedMarker(index)]

    @Slot(int, bool)
    def setMarkerVisible(self, index: int, visible: bool) -> None:
        """Montre ou masque le repère d'indice *index*.

        Args:
            index: L'indice du repère.
            visible: ``True`` pour le montrer.

        Raises:
            IndexError: Si *index* est hors de ``0`` à ``markerCount() - 1``.
        """
        index = self.__checkedMarker(index)
        if self.__markerVisible[index] != visible:
            self.__markerVisible[index] = visible
            self.__forgetIneligible(index)
            self.update()

    def isMarkerEnabled(self, index: int) -> bool:
        """Vrai si le repère d'indice *index* est activable.

        Un repère désactivé reste visible, grisé au survol, mais ne s'active pas. Un indice hors de
        ``0`` à ``markerCount() - 1`` lève `IndexError`, ici comme dans `setMarkerEnabled`.

        Par défaut : ``True``.
        """
        return self.__markerEnabled[self.__checkedMarker(index)]

    @Slot(int, bool)
    def setMarkerEnabled(self, index: int, enabled: bool) -> None:
        """Rend activable, ou non, le repère d'indice *index*.

        Args:
            index: L'indice du repère.
            enabled: ``True`` pour le rendre activable.

        Raises:
            IndexError: Si *index* est hors de ``0`` à ``markerCount() - 1``.
        """
        index = self.__checkedMarker(index)
        if self.__markerEnabled[index] != enabled:
            self.__markerEnabled[index] = enabled
            self.__forgetIneligible(index)
            self.update()

    def markerToolTip(self, index: int) -> str:
        """Rend l'infobulle du repère *index*, composée à l'instant de l'appel.

        Le widget l'appelle au survol du repère : le texte suit ainsi le domaine du binding, même
        s'il a changé depuis l'attachement.

        Args:
            index: L'indice du repère.

        Returns:
            Le texte donné par `setMarkerToolTips`, si cette liste compte autant de textes que de
            repères. Sinon, celui de `QDomainBinding.markerToolTip`, si un binding est attaché et
            qu'il en rend un. Sinon, la position du repère en pourcentage, comme « go to 50% ».

        Raises:
            IndexError: Si *index* est hors de ``0`` à ``markerCount() - 1``.
        """
        index = self.__checkedMarker(index)
        if len(self.__markerToolTips) == self.__markerCount:
            return self.__markerToolTips[index]
        if self.__binding is not None:
            text = self.__binding.markerToolTip(index, self.__markerCount)
            if text is not None:
                return text
        return self.tr("go to {}%").format(f"{self.markerPosition(index) * 100:g}")

    @Slot(object)
    def setMarkerToolTips(self, toolTips: Sequence[str]) -> None:
        """Remplace l'infobulle de chaque repère.

        La position en pourcentage ne parle pas toujours : pour un domaine de deux positions, « Faux » et
        « Vrai » disent plus que « 0 % » et « 100 % ». La liste ne sert que si elle compte autant de
        textes que de repères. Sinon, elle est ignorée, sans erreur, jusqu'à ce que le nombre de repères
        lui corresponde de nouveau. Quand elle sert, elle a priorité sur les infobulles du binding.
        `setBinding` l'oublie : un nouveau binding donne ses propres infobulles.

        Args:
            toolTips: Un texte par repère, dans l'ordre des indices.
        """
        self.__markerToolTips = list(toolTips)

    @Slot()
    def resetMarkerToolTips(self) -> None:
        """Oublie la liste de `setMarkerToolTips`.

        Les repères reprennent l'infobulle du binding, ou à défaut leur position en pourcentage.
        """
        self.__markerToolTips = []

    @Slot(int)
    def activateMarker(self, index: int) -> None:
        """Active le repère *index*, exactement comme un clic.

        Une animation en cours s'arrête d'abord. Puis `markerActivated` et `positionRequested` sont
        émis. Sans effet si l'indice est hors de l'axe, si le repère est masqué ou désactivé, ou si le
        widget est désactivé.

        Args:
            index: L'indice du repère.
        """
        if 0 <= index < self.__markerCount:
            self.__activate(index)

    # ============================================================== API buttons

    def isActionVisible(self, action: QDomainExplorerBox.Action) -> bool:
        """Vrai si le bouton de l'action *action* est visible.

        Un bouton masqué ne prend plus de largeur : `minimumSizeHint` diminue d'autant, et l'axe
        s'allonge si la largeur du widget est imposée. Masquer le bouton de l'animation en cours
        l'arrête.

        Par défaut : ``True``.
        """
        return self.__actionVisible[action]

    @Slot(Action, bool)
    def setActionVisible(self, action: QDomainExplorerBox.Action, visible: bool) -> None:
        if self.__actionVisible[action] != visible:
            self.__actionVisible[action] = visible
            self.__forgetIneligible(action)
            self.updateGeometry()
            self.update()

    def isActionEnabled(self, action: QDomainExplorerBox.Action) -> bool:
        """Vrai si le bouton de l'action *action* est activable.

        Désactiver le bouton de l'animation en cours l'arrête.

        Par défaut : ``True``.
        """
        return self.__actionEnabled[action]

    @Slot(Action, bool)
    def setActionEnabled(self, action: QDomainExplorerBox.Action, enabled: bool) -> None:
        if self.__actionEnabled[action] != enabled:
            self.__actionEnabled[action] = enabled
            self.__forgetIneligible(action)
            self.update()

    def actionToolTip(self, action: QDomainExplorerBox.Action) -> str:
        """L'infobulle du bouton de l'action *action*.

        Pendant l'animation de ce bouton, l'infobulle affichée ajoute « click to stop ».

        Par défaut : un texte anglais, traduisible par `QObject.tr` : « reset », « randomize »,
        « anim wrap » ou « anim bounce ».
        """
        return self.__actionToolTips[action]

    @Slot(Action, str)
    def setActionToolTip(self, action: QDomainExplorerBox.Action, text: str) -> None:
        self.__actionToolTips[action] = text

    @Slot()
    def resetActionToolTips(self) -> None:
        """Rend à chaque bouton son infobulle par défaut."""
        self.__actionToolTips = self.__defaultToolTips()

    @Slot(Action)
    def activateAction(self, action: QDomainExplorerBox.Action) -> None:
        """Active le bouton de l'action *action*, exactement comme un clic.

        Une action instantanée arrête d'abord l'animation en cours, puis émet `triggered`. Une action
        d'animation arrête l'animation si c'est la sienne qui est en cours ; sinon, elle la démarre,
        quitte à arrêter l'autre. Pour un pilote, l'action d'animation arrête les suiveurs qui animent
        dans ce mode, ou, si aucun n'anime ainsi, démarre ce mode chez tous. Sans effet si le bouton est
        masqué ou désactivé, ou si le widget est désactivé.

        Args:
            action: L'action à activer.
        """
        self.__activate(action)

    # ============================================================ API dimensions

    def preferredWidth(self) -> int | None:
        """La largeur que le widget suggère à sa mise en page, en pixels, ou ``None``.

        C'est la largeur qu'annonce `sizeHint`, jamais moins que `minimumSizeHint`. Elle donne à l'axe
        plus de longueur que le strict minimum, sans figer la largeur du widget : la mise en page reste
        libre de l'élargir ou de le rétrécir, selon sa politique horizontale et les bornes
        `QWidget.minimumWidth` et `QWidget.maximumWidth`. Replié, le widget l'ignore. Pour imposer une
        largeur, on emploie plutôt `QWidget.setFixedWidth`.

        Par défaut : ``None``. `sizeHint` vaut alors `minimumSizeHint`.
        """
        return self.__preferredWidth

    @Slot(object)
    def setPreferredWidth(self, width: int | None) -> None:
        self.__preferredWidth = width
        self.updateGeometry()

    def buttonWidth(self) -> int:
        """La largeur d'un bouton d'action, en pixels.

        La largeur ne descend jamais sous `MinimumButtonWidth`, le minimum pour que le glyphe reste
        dessinable et cliquable. Aucun maximum n'est imposé, mais `RecommendedButtonWidthRange` donne la
        plage qui s'accorde avec les autres contrôles du style. Au-delà de la hauteur standard, avec une
        police agrandie, le défaut et le minimum grandissent comme les glyphes.

        Par défaut : `DefaultButtonWidth`, soit ``18``. `setButtonWidth` reçoit ``None`` pour y revenir.
        """
        m = _QMetrics.forHeight(self.__buttonHeight())
        requested = m.defaultButtonWidth() if self.__buttonWidth is None else self.__buttonWidth
        return max(math.ceil(m.minimumGlyphWidth()), requested)

    @Slot(object)
    def setButtonWidth(self, width: int | None) -> None:
        self.__buttonWidth = width
        self.updateGeometry()
        self.update()

    def markerWidth(self) -> int:
        """La largeur minimale d'un repère, en pixels.

        Un bouton a une largeur fixe, mais les repères s'étirent pour occuper la longueur de l'axe. Cette
        valeur n'est donc que leur minimum, qui entre dans `minimumSizeHint`. Une valeur trop petite est
        ramenée au minimum dessinable.

        Par défaut : `buttonWidth`. `setMarkerWidth` reçoit ``None`` pour y revenir.
        """
        requested = self.buttonWidth() if self.__markerWidth is None else self.__markerWidth
        minimum = math.ceil(_QMetrics.forHeight(self.__buttonHeight()).minimumGlyphWidth())
        return max(minimum, math.ceil(requested))

    @Slot(object)
    def setMarkerWidth(self, width: int | None) -> None:
        self.__markerWidth = width
        self.updateGeometry()
        self.update()

    # ============================================================ API animation

    def animationState(self) -> QDomainExplorerBox.AnimationState:
        """L'état de l'animation.

        Pour un pilote, l'état résumé de ses suiveurs : `AnimationState.Running` si au moins un suiveur
        anime.
        """
        if self.__followers:
            running = any(f.animationState() is QDomainExplorerBox.AnimationState.Running for f in self.__followers)
        else:
            running = self.__engine.isActive()
        return QDomainExplorerBox.AnimationState.Running if running else QDomainExplorerBox.AnimationState.Idle

    def animationMode(self) -> QDomainExplorerBox.AnimationMode | None:
        """Rend le mode de l'animation en cours, ou ``None`` sans animation.

        Pour un pilote, c'est le mode commun aux suiveurs qui animent, ou ``None`` s'ils animent dans des
        modes différents.
        """
        if self.__followers:
            modes = {f.animationMode() for f in self.__followers} - {None}
            return modes.pop() if len(modes) == 1 else None
        return self.__animatedAction.animationMode() if self.__animatedAction is not None else None

    @Slot(AnimationMode, result=bool)
    def startAnimation(self, mode: QDomainExplorerBox.AnimationMode) -> bool:
        """Démarre l'animation *mode* depuis la position courante du domaine.

        Le premier pas est immédiat. La fonction fixe un état, comme `QAbstractButton.setChecked` : si ce
        mode est déjà en cours, rien ne change. Si l'autre mode est en cours, il s'arrête d'abord, et
        `animationStateChanged` émet `AnimationState.Idle` puis `AnimationState.Running`. Un pilote
        n'anime jamais lui-même : il démarre ce mode chez chacun de ses suiveurs.

        Args:
            mode: Le mode de l'animation.

        Returns:
            ``True`` si l'animation est en cours au retour, chez au moins un suiveur pour un pilote.
            ``False`` si le bouton de ce mode est masqué ou désactivé, ou si le widget est désactivé.
        """
        action = mode.action()
        if action is None or not (self.isEnabled() and self.__isEligible(action)):
            return False
        if self.__followers:
            return any([f.startAnimation(mode) for f in self.followers()])  # list: start them all
        if self.__engine.isActive():
            if action is self.__animatedAction:
                return True
            self.stopAnimation()
        self.__animatedAction = action
        self.__cursorFrom = self.__cursorTo = self.__domainPosition()
        self.__engine.start()
        return True

    @Slot()
    def stopAnimation(self) -> None:
        """Arrête l'animation en cours. Sans effet si aucune n'est en cours.

        Le domaine reste à sa position courante. Un pilote arrête l'animation de chacun de ses suiveurs.
        """
        self.__engine.stop()
        for follower in self.followers():
            follower.stopAnimation()

    # =========================================================== API followers

    def leader(self) -> QDomainExplorerBox | None:
        """Rend le pilote que suit ce widget, ou ``None``.

        Un pilote que Qt a détruit n'est plus rendu : la fonction rend alors ``None``.
        """
        if self.__leader is not None and not shiboken6.isValid(self.__leader):
            self.__leader = None
        return self.__leader

    def isLeader(self) -> bool:
        """Vrai si ce widget pilote au moins un suiveur."""
        return bool(self.__followers)

    def isFollower(self) -> bool:
        """Vrai si ce widget suit un pilote."""
        return self.leader() is not None

    def followers(self) -> list[QDomainExplorerBox]:
        """Rend une copie de la liste des suiveurs, dans l'ordre d'ajout."""
        return list(self.__followers)

    @Slot('QDomainExplorerBox')
    def addFollower(self, follower: QDomainExplorerBox) -> None:
        """Fait de ce widget le pilote de *follower*.

        Chaque geste sur le pilote est alors rejoué chez le suiveur, selon les règles de la description
        détaillée (« Pilote et suiveurs »). Un widget n'est jamais à la fois pilote et suiveur, et ne
        suit qu'un pilote : la dernière connexion l'emporte. Ce widget quitte donc son propre pilote, et
        *follower* quitte le sien et libère ses propres suiveurs. Un pilote cesse d'animer dès son
        premier suiveur. Un suiveur détruit est retiré de lui-même.

        Args:
            follower: Le futur suiveur. Sans effet s'il suit déjà ce widget.

        Raises:
            ValueError: Si *follower* est ce widget lui-même.
        """
        if follower is self:
            raise ValueError("a QDomainExplorerBox cannot follow itself")
        if follower in self.__followers:
            return
        if (leader := self.leader()) is not None:
            leader.removeFollower(self)
        for own in follower.followers():
            follower.removeFollower(own)
        if (previous := follower.leader()) is not None:
            previous.removeFollower(follower)
        if not self.__followers:
            self.__engine.stop()  # from now on, a pure relay
        self.__followers.append(follower)
        follower.__leader = self
        forget = functools.partial(self.__forgetFollower, follower)
        self.__followerLinks[follower] = forget
        follower.destroyed.connect(forget)
        follower.animationStateChanged.connect(self.__relayAnimationState)
        self.__relayAnimationState()

    @Slot('QDomainExplorerBox')
    def removeFollower(self, follower: QDomainExplorerBox) -> None:
        """Retire le suiveur *follower*, qui garde son état : son animation continue.

        Args:
            follower: Le suiveur à retirer. Sans effet s'il ne suit pas ce widget.
        """
        if follower not in self.__followers:
            return
        follower.destroyed.disconnect(self.__followerLinks.pop(follower))
        follower.animationStateChanged.disconnect(self.__relayAnimationState)
        follower.__leader = None
        self.__followers.remove(follower)
        self.__relayAnimationState()

    def stepInterval(self) -> float:
        """Le temps entre deux pas d'animation à vitesse normale, en millisecondes.

        C'est le rythme de base, choisi par le programmeur. L'utilisateur l'ajuste par `speedFactor` :
        un pas a lieu toutes les ``stepInterval() / speedFactor()`` millisecondes. Une nouvelle valeur
        prend effet dès le pas suivant, même pendant une animation. Une valeur sous ``10`` y est
        ramenée. Un pilote ne la relaie pas : chaque suiveur garde la sienne.

        Par défaut : ``500.0``.
        """
        return self.__engine.stepInterval()

    @Slot(float)
    def setStepInterval(self, ms: float) -> None:
        self.__engine.setStepInterval(ms)

    def speedFactor(self) -> float:
        """Le facteur de vitesse des animations, réglé par l'utilisateur.

        À ``2.0``, l'animation va deux fois plus vite que son rythme de base, `stepInterval`. Les touches
        ``+`` et ``-`` le multiplient ou le divisent par `speedFactorStep`. Une valeur hors de
        `speedFactorRange` y est ramenée. Un pilote relaie chaque changement à ses suiveurs.

        Par défaut : ``1.0``.
        """
        return self.__engine.speedFactor()

    @Slot(float)
    def setSpeedFactor(self, factor: float) -> None:
        self.__engine.setSpeedFactor(factor)

    def speedFactorStep(self) -> float:
        """Le facteur par lequel les touches ``+`` et ``-`` multiplient ou divisent `speedFactor`.

        Par défaut : ``1.25``.
        """
        return self.__engine.speedFactorStep()

    @Slot(float)
    def setSpeedFactorStep(self, step: float) -> None:
        """Change le facteur des touches ``+`` et ``-``.

        Args:
            step: Le nouveau facteur, strictement supérieur à ``1.0``.

        Raises:
            ValueError: Si *step* est inférieur ou égal à ``1.0``.
        """
        self.__engine.setSpeedFactorStep(step)

    def speedFactorRange(self) -> tuple[float, float]:
        """Les bornes de `speedFactor`, un couple (minimum, maximum).

        Par défaut : ``(0.01, 100.0)``.
        """
        return self.__engine.speedFactorRange()

    @Slot(float, float)
    def setSpeedFactorRange(self, minimum: float, maximum: float) -> None:
        """Change les bornes de `speedFactor`, qui y est ramené au besoin.

        Args:
            minimum: La borne inférieure, strictement positive.
            maximum: La borne supérieure, au moins égale à *minimum*.

        Raises:
            ValueError: Si les bornes ne vérifient pas ``0 < minimum <= maximum``.
        """
        self.__engine.setSpeedFactorRange(minimum, maximum)

    # ============================================================= API binding

    def binding(self) -> QDomainBinding[object, Any] | None:
        """Le binding qui relie le widget à son domaine, ou ``None``.

        Par défaut : ``None``. Le widget suit alors une position à lui, sur ses propres repères.
        """
        return self.__binding

    @Slot('QDomainBinding')
    def setBinding(self, binding: QDomainBinding[object, Any] | None) -> None:
        """Relie le widget au domaine de *binding*, ou le détache avec ``None``.

        Un seul binding est actif à la fois : l'ancien est détaché, puis détruit par
        `QObject.deleteLater`. Le nouveau devient un enfant du widget. Le nombre de repères prend la
        valeur de `QDomainBinding.markerCountHint`. La liste de `setMarkerToolTips` est oubliée : les
        infobulles des repères viennent alors du binding. `markerToolTip` les lui demande à chaque
        affichage, et non à l'attachement : elles suivent un changement du domaine ou de
        `markerCount`.

        Args:
            binding: Le nouveau binding, ou ``None``.
        """
        if binding is self.__binding:
            return
        if self.__binding is not None:
            self.__binding._QDomainBinding__detach(self)  # pyright: ignore[reportPrivateUsage]
            self.__binding.deleteLater()
        self.__binding = binding
        if binding is not None:
            binding.setParent(self)
            binding._QDomainBinding__attach(self)  # pyright: ignore[reportPrivateUsage]
            self.setMarkerCount(binding.markerCountHint())
        self.resetMarkerToolTips()

    # ============================================================ API collapse

    def isCollapsible(self) -> bool:
        """Vrai si le widget offre un bouton de repliement.

        Rendre le widget non repliable le déplie d'abord.

        Par défaut : ``True``.
        """
        return self.__collapsible

    @Slot(bool)
    def setCollapsible(self, collapsible: bool) -> None:
        if collapsible == self.__collapsible:
            return
        if not collapsible:
            self.setCollapsed(False)
        self.__collapsible = collapsible
        self.__forgetIneligible(_Part.CollapseToggle)
        self.updateGeometry()
        self.update()

    def isCollapsed(self) -> bool:
        """Vrai si le widget est replié : seul son bouton de repliement est affiché.

        Replier ne fait que cacher : une animation en cours continue, signalée par un point de couleur
        d'accent sur le bouton, et les repères et actions restent activables par programmation, donc par
        un pilote. `setCollapsed` est sans effet sur un widget non repliable, comme
        `QAbstractButton.setChecked` sur un bouton non cochable.

        Par défaut : ``False``.
        """
        return self.__collapsed

    @Slot(bool)
    def setCollapsed(self, collapsed: bool) -> None:
        collapsed = collapsed and self.__collapsible
        if collapsed == self.__collapsed:
            return
        self.__collapsed = collapsed
        self.__hover = self.__pressed = None
        self.__pressedByKey = False
        if collapsed and self.__focus is not None:
            self.__setFocus(_Part.CollapseToggle)
        self.updateGeometry()
        self.update()
        self.collapsedChanged.emit(collapsed)

    def collapseButtonPosition(self) -> QDomainExplorerBox.CollapseButtonPosition:
        """Le côté du bouton de repliement.

        Par défaut : `CollapseButtonPosition.Left`.
        """
        return self.__collapseButtonPosition

    @Slot(CollapseButtonPosition)
    def setCollapseButtonPosition(self, position: QDomainExplorerBox.CollapseButtonPosition) -> None:
        if position is not self.__collapseButtonPosition:
            self.__collapseButtonPosition = position
            self.__hover = None
            self.update()

    # ==================================================================== size

    @override
    def sizeHint(self) -> QSize:
        """La taille suggérée : en largeur, `preferredWidth` si elle est définie, sinon `minimumSizeHint`.

        La largeur n'est jamais moindre que celle de `minimumSizeHint`. Replié, le widget ignore
        `preferredWidth`. La hauteur est celle d'un bouton du style.
        """
        minimum = self.minimumSizeHint()
        if self.__preferredWidth is None or self.__collapsed:
            return minimum
        return QSize(max(self.__preferredWidth, minimum.width()), minimum.height())

    @override
    def minimumSizeHint(self) -> QSize:
        """La plus petite taille où tout le contenu tient.

        La largeur additionne les boutons visibles, de `buttonWidth` chacun, les repères, de
        `markerWidth` chacun, et le bouton de repliement. Replié, c'est la largeur de ce seul bouton.
        """
        height = self.__buttonHeight()
        m = _QMetrics.forHeight(height)
        toggle = m.toggleWidth() if self.__collapsible else 0.0
        if self.__collapsed:
            return QSize(math.ceil(m.minimumWidth(0, 0, 0.0, 0.0) + toggle), height)
        width = toggle + m.minimumWidth(self.__markerCount, len(self.__visibleActions()),
                                        self.buttonWidth(), self.markerWidth())
        return QSize(math.ceil(width), height)

    # ==================================================================== events

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        g = self.__geometry()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.__paintPanel(p, g)
        active = self.__activeTarget()
        self.__paintHighlight(p, g, active)
        self.__paintAxis(p, g)
        self.__paintMarkerGlyph(p, g, active)
        self.__paintActionGlyphs(p, g)
        self.__paintCollapseToggle(p, g)
        self.__paintAnimationMarker(p, g)
        self.__paintFocus(p, g)

    @override
    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ToolTip and isinstance(event, QHelpEvent):
            target = self.__targetAt(event.pos().x())
            if target is not None and self.__isShown(target):
                QToolTip.showText(event.globalPos(), self.__toolTipText(target), self)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)

    @override
    def changeEvent(self, event: QEvent) -> None:
        """Arrête l'animation quand le widget est désactivé, sans toucher les suiveurs d'un pilote."""
        match event.type():
            case QEvent.Type.EnabledChange if not self.isEnabled():
                self.__engine.stop()
                self.__pressed = None
            case QEvent.Type.FontChange | QEvent.Type.StyleChange:
                self.updateGeometry()
            case _:
                pass
        self.update()
        super().changeEvent(event)

    @override
    def enterEvent(self, event: QEnterEvent) -> None:
        self.__setHover(event.position().x())
        super().enterEvent(event)

    @override
    def leaveEvent(self, event: QEvent) -> None:
        self.__hover = None
        self.update()
        super().leaveEvent(event)

    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        self.__setHover(event.position().x())
        super().mouseMoveEvent(event)

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() is not Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        event.accept()
        target = self.__targetAt(event.position().x())
        if target is not None and self.__isEligible(target):
            self.__pressed = target
            self.__pressedByKey = False
            self.__setFocus(target)

    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() is not Qt.MouseButton.LeftButton:
            super().mouseReleaseEvent(event)
            return
        event.accept()
        pressed, self.__pressed = self.__pressed, None
        self.update()
        if pressed is None or not self.rect().contains(event.position().toPoint()):
            return
        if self.__targetAt(event.position().x()) == pressed:
            self.__activate(pressed)

    @override
    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = Qt.Key(event.key())
        match key:
            case Qt.Key.Key_Plus | Qt.Key.Key_Equal:
                self.__engine.speedUp()
            case Qt.Key.Key_Minus | Qt.Key.Key_Underscore:
                self.__engine.slowDown()
            case Qt.Key.Key_Escape if self.animationState() is QDomainExplorerBox.AnimationState.Running:
                self.stopAnimation()
            case Qt.Key.Key_Space:
                if not event.isAutoRepeat() and self.__focus is not None:
                    self.__pressed = self.__focus
                    self.__pressedByKey = True
                    self.update()
            case Qt.Key.Key_Return | Qt.Key.Key_Enter:
                if not event.isAutoRepeat() and self.__focus is not None:
                    self.__activate(self.__focus)
            case Qt.Key.Key_Left:
                self.__moveWithinGroup(-1)
            case Qt.Key.Key_Right:
                self.__moveWithinGroup(+1)
            case Qt.Key.Key_Home | Qt.Key.Key_End if self.__focus is not None:
                if group := self.__groupOf(self.__focus):
                    self.__setFocus(group[0] if key is Qt.Key.Key_Home else group[-1])
            case _:
                super().keyPressEvent(event)  # Esc outside of an animation → parent (dialog)
                return
        event.accept()

    @override
    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        if (event.key() == Qt.Key.Key_Space and not event.isAutoRepeat()
                and self.__pressedByKey):
            target, self.__pressed, self.__pressedByKey = self.__pressed, None, False
            self.update()
            if target is not None:
                self.__activate(target)
            event.accept()
            return
        super().keyReleaseEvent(event)

    @override
    def focusNextPrevChild(self, next: bool) -> bool:
        if self.hasFocus() and self.__focus is not None:
            groups = self.__focusGroups()
            keys = [key for key, _ in groups]
            current = self.__groupIndex(self.__focus)
            if current in keys:
                at = keys.index(current)
                for key, group in (groups[at + 1:] if next else reversed(groups[:at])):
                    if group:
                        self.__setFocus(self.__remembered(key, group))
                        return True
        return super().focusNextPrevChild(next)

    @override
    def focusInEvent(self, event: QFocusEvent) -> None:
        nonEmpty = [(key, group) for key, group in self.__focusGroups() if group]
        match event.reason():
            case Qt.FocusReason.TabFocusReason if nonEmpty:
                self.__setFocus(self.__remembered(*nonEmpty[0]))
            case Qt.FocusReason.BacktabFocusReason if nonEmpty:
                self.__setFocus(self.__remembered(*nonEmpty[-1]))
            case _ if (self.__focus is None or not self.__isEligible(self.__focus)) and nonEmpty:
                self.__setFocus(nonEmpty[0][1][0])
            case _:
                pass
        self.update()
        super().focusInEvent(event)

    @override
    def focusOutEvent(self, event: QFocusEvent) -> None:
        if self.__pressedByKey:
            self.__pressed, self.__pressedByKey = None, False
        self.update()
        super().focusOutEvent(event)

    # ============================================================ implementation
    #
    # Everything below is private: internal type and constants, then the
    # helpers, rendering, the other private methods, and finally the names
    # reached from outside the class.

    class _AnimationEngine(QObject):
        """Moteur d'animation : une seule horloge pilote les pas et leur progression.

        Le temps écoulé (mesuré, pas supposé) est multiplié par le facteur de
        vitesse, puis accumulé dans le compteur de pas. `stepProgress()` donne
        la fraction écoulée du pas en cours, de quoi faire glisser un curseur
        d'une position à la suivante. Changer la vitesse ne reconfigure aucun
        timer : pas et glissement restent cohérents. Le moteur ignore les
        énumérations du widget : il ne connaît que marche et arrêt.
        """

        stepped = Signal()          # a data step is due
        frameRequested = Signal()   # the rendering must be refreshed
        stateChanged = Signal()     # isActive() changed
        speedFactorChanged = Signal(float)

        FrameIntervalMs: Final[int] = 16
        MaxStepsPerFrame: Final[int] = 4

        def __init__(self, parent: QObject | None = None) -> None:
            super().__init__(parent)
            self.__active: bool = False

            self.__stepInterval: float = 500.0
            self.__speedFactor: float = 1.0
            self.__speedFactorMin: float = 0.01
            self.__speedFactorMax: float = 100.0
            self.__speedFactorStep: float = 1.25

            self.__stepAccumulator: float = 0.0  # ms

            self.__clock: QElapsedTimer = QElapsedTimer()
            self.__timer: QTimer = QTimer(self)
            self.__timer.setTimerType(Qt.TimerType.PreciseTimer)
            self.__timer.setInterval(self.FrameIntervalMs)
            self.__timer.timeout.connect(self.__emitDueSteps)

        # ----------------------------------------------------------- state

        def isActive(self) -> bool:
            return self.__active

        def start(self) -> None:
            """Démarre (ou redémarre) ; le premier pas est immédiat."""
            self.__timer.stop()
            self.__stepAccumulator = 0.0
            self.__clock.start()
            self.__timer.start()
            self.__setActive(True)
            self.stepped.emit()

        def stop(self) -> None:
            if self.__active:
                self.__timer.stop()
                self.__setActive(False)

        # ------------------------------------------------------------ parameters

        def stepInterval(self) -> float:
            return self.__stepInterval

        def setStepInterval(self, ms: float) -> None:
            self.__stepInterval = max(10.0, float(ms))

        def speedFactor(self) -> float:
            return self.__speedFactor

        def setSpeedFactor(self, factor: float) -> None:
            clamped = min(self.__speedFactorMax, max(self.__speedFactorMin, float(factor)))
            if not math.isclose(clamped, self.__speedFactor):
                self.__speedFactor = clamped
                self.speedFactorChanged.emit(clamped)

        def speedFactorRange(self) -> tuple[float, float]:
            return self.__speedFactorMin, self.__speedFactorMax

        def setSpeedFactorRange(self, minimum: float, maximum: float) -> None:
            if not 0.0 < minimum <= maximum:
                raise ValueError("0 < minimum <= maximum required")
            self.__speedFactorMin, self.__speedFactorMax = float(minimum), float(maximum)
            self.setSpeedFactor(self.__speedFactor)

        def speedFactorStep(self) -> float:
            return self.__speedFactorStep

        def setSpeedFactorStep(self, step: float) -> None:
            if step <= 1.0:
                raise ValueError("speedFactorStep must be > 1.0")
            self.__speedFactorStep = float(step)

        def speedUp(self) -> None:
            self.setSpeedFactor(self.__speedFactor * self.__speedFactorStep)

        def slowDown(self) -> None:
            self.setSpeedFactor(self.__speedFactor / self.__speedFactorStep)

        # -------------------------------------------------------------- progress

        def stepProgress(self) -> float:
            """Fraction écoulée du pas en cours, dans [0, 1]."""
            return min(1.0, self.__stepAccumulator / self.__stepInterval)

        # -------------------------------------------------------------- private

        def __setActive(self, active: bool) -> None:
            if active != self.__active:
                self.__active = active
                self.stateChanged.emit()

        @Slot()
        def __emitDueSteps(self) -> None:
            dt = float(self.__clock.restart())
            if self.__active:
                self.__stepAccumulator += dt * self.__speedFactor
                emitted = 0
                while (self.__stepAccumulator >= self.__stepInterval
                       and emitted < self.MaxStepsPerFrame):
                    self.__stepAccumulator -= self.__stepInterval
                    emitted += 1
                    self.stepped.emit()
                    if not self.__active:  # stopped by a client
                        return
                self.__stepAccumulator %= self.__stepInterval  # catch-up dropped
            self.frameRequested.emit()

    _HoverAlpha: Final[float] = 0.08
    _PressAlpha: Final[float] = 0.14
    _AnimatedAlpha: Final[float] = 0.25
    _AxisAlpha: Final[float] = 0.70
    _AxisAnimatedAlpha: Final[float] = 0.40
    _SecondaryAlpha: Final[float] = 0.45
    _MinimumSecondaryContrast: Final[float] = 0.20  # lightness gap between PlaceholderText and Base
    _ToggleGroup: Final[int] = -1
    _LeadingGroup: Final[int] = 0
    _MarkerGroup: Final[int] = 1
    _TrailingGroup: Final[int] = 2
    # Value assigned after the class, once the drawing functions (private,
    # at the end of the file) are defined: see `QDomainExplorerBox._ActionGlyphs = {...}`.
    _ActionGlyphs: ClassVar[dict[QDomainExplorerBox.Action, _QGlyphFn]]

    # ================================================================ helpers

    def __visibleActions(self) -> tuple[QDomainExplorerBox.Action, ...]:
        """Rend les actions dont le bouton est visible, dans l'ordre d'affichage."""
        return tuple(a for a in QDomainExplorerBox.Action if self.__actionVisible[a])

    def __isShown(self, target: _QTarget) -> bool:
        """Vrai si l'élément *target* est affiché : repère ou bouton visible, ou bouton de repliement."""
        if target is _Part.CollapseToggle:
            return self.__collapsible
        if isinstance(target, QDomainExplorerBox.Action):
            return self.__actionVisible[target]
        return self.__markerVisible[target]

    def __isEligible(self, target: _QTarget) -> bool:
        """Vrai si l'élément *target* est activable : affiché et activé."""
        if target is _Part.CollapseToggle:
            return self.__collapsible
        if isinstance(target, QDomainExplorerBox.Action):
            return self.__actionVisible[target] and self.__actionEnabled[target]
        return self.__markerVisible[target] and self.__markerEnabled[target]

    @classmethod
    def __groupIndex(cls, target: _QTarget) -> int:
        """Rend le groupe de focus de *target* : repliement, actions instantanées, repères ou animations."""
        if target is _Part.CollapseToggle:
            return cls._ToggleGroup
        if not isinstance(target, QDomainExplorerBox.Action):
            return cls._MarkerGroup
        return cls._LeadingGroup if target.animationMode() is None else cls._TrailingGroup

    def __focusGroups(self) -> list[tuple[int, list[_QTarget]]]:
        """Rend les groupes de focus de gauche à droite, chacun avec ses éléments activables."""
        groups: dict[int, list[_QTarget]] = {}
        for target in self.__displayOrder():
            group = groups.setdefault(self.__groupIndex(target), [])
            if self.__isEligible(target):
                group.append(target)
        return list(groups.items())

    def __groupOf(self, target: _QTarget) -> list[_QTarget]:
        """Rend les éléments activables du groupe de focus de *target*."""
        return dict(self.__focusGroups()).get(self.__groupIndex(target), [])

    def __displayOrder(self) -> list[_QTarget]:
        """Rend les éléments de gauche à droite, masqués compris ; replié, le seul bouton de repliement."""
        toggle: list[_QTarget] = [_Part.CollapseToggle] if self.__collapsible else []
        if self.__collapsed:
            return toggle
        actions = list(QDomainExplorerBox.Action)
        body: list[_QTarget] = [a for a in actions if self.__groupIndex(a) == self._LeadingGroup]
        body.extend(range(self.__markerCount))
        body.extend(a for a in actions if self.__groupIndex(a) == self._TrailingGroup)
        if self.__collapseButtonPosition is QDomainExplorerBox.CollapseButtonPosition.Left:
            return toggle + body
        return body + toggle

    def __geometry(self) -> _QStripGeometry:
        """Calcule la disposition des éléments dans le rectangle courant du widget."""
        visible = self.__visibleActions()
        return _QStripGeometry.build(
            QRectF(self.rect()), self.__markerCount,
            [a for a in visible if self.__groupIndex(a) == self._LeadingGroup],
            [a for a in visible if self.__groupIndex(a) == self._TrailingGroup],
            self.buttonWidth(),
            self.__collapseButtonPosition if self.__collapsible else None,
            self.__collapsed)

    def __targetAt(self, x: float) -> _QTarget | None:
        """Rend l'élément sous l'abscisse *x*, ou ``None`` hors du panneau."""
        cell = self.__geometry().cellUnder(x)
        return cast(_QTarget, cell.target) if cell is not None else None

    def __isAnimating(self, action: QDomainExplorerBox.Action) -> bool:
        """Vrai si le bouton *action* montre son animation en cours ; pour un pilote, chez un suiveur."""
        if (mode := action.animationMode()) is None:
            return False
        if self.__followers:
            return any(f.animationMode() is mode for f in self.__followers)
        return self.__engine.isActive() and action is self.__animatedAction

    def __animationCursor(self) -> float | None:
        """Rend la position normalisée du curseur d'animation, ou ``None`` hors animation."""
        if not self.__engine.isActive():
            return None
        t = self.__engine.stepProgress()
        return self.__cursorFrom + (self.__cursorTo - self.__cursorFrom) * t

    def __isPressShown(self) -> bool:
        """Vrai si l'élément pressé paraît enfoncé : touche Espace tenue, ou souris encore dessus."""
        return self.__pressed is not None and (
            self.__pressedByKey or self.__hover == self.__pressed)

    def __activeTarget(self) -> _QTarget | None:
        """Rend l'élément rehaussé par l'interaction : pressé, sinon survolé, sinon celui du focus."""
        if self.__isPressShown():
            return self.__pressed
        if self.__hover is not None:
            return self.__hover
        return self.__focus if self.hasFocus() else None

    def __toolTipText(self, target: _QTarget) -> str:
        """Compose l'infobulle de *target*, avec « click to stop » ou « (disabled) » au besoin."""
        if target is _Part.CollapseToggle:
            text = self.tr("expand") if self.__collapsed else self.tr("collapse")
        elif isinstance(target, QDomainExplorerBox.Action):
            text = self.__actionToolTips[target]
            if self.__isAnimating(target):
                return f"{text} · {self.tr('click to stop')}"
        else:
            text = self.markerToolTip(target)
        if not self.__isEligible(target) or not self.isEnabled():
            text += f" ({self.tr('disabled')})"
        return text

    def __activate(self, target: _QTarget) -> None:
        """Active *target* : le chemin commun à la souris, au clavier et à la programmation."""
        if not (self.isEnabled() and self.__isEligible(target)):
            return
        if target is _Part.CollapseToggle:  # display only: a running animation goes on
            self.setCollapsed(not self.__collapsed)
            return
        if isinstance(target, QDomainExplorerBox.Action) and (mode := target.animationMode()) is not None:
            if not self.__isAnimating(target):
                self.startAnimation(mode)
            elif self.__followers:  # stop the followers running this mode only
                for follower in self.followers():
                    if follower.animationMode() is mode:
                        follower.stopAnimation()
            else:
                self.stopAnimation()
            return
        self.__engine.stop()  # local only: each follower stops its own when the gesture reaches it
        if isinstance(target, int):
            self.__ownIndex = target
            self.markerActivated.emit(target)
            self.positionRequested.emit(self.markerPosition(target))
        else:
            match target:
                case QDomainExplorerBox.Action.ResetToDefault:
                    self.__ownIndex = 0
                case QDomainExplorerBox.Action.Randomize:
                    self.__ownIndex = random.randrange(self.__markerCount)
                case _:
                    pass
            self.triggered.emit(target)

    # ------------------------------------------------------------- rendering

    def __color(self, role: QPalette.ColorRole, enabled: bool = True) -> QColor:
        """Rend la couleur *role* de la palette, dans le groupe désactivé au besoin."""
        group = (QPalette.ColorGroup.Active if enabled and self.isEnabled()
                 else QPalette.ColorGroup.Disabled)
        return self.palette().color(group, role)

    def __ink(self, enabled: bool) -> _QInk:
        """Rend l'encre des glyphes, normale ou désactivée."""
        color = self.__color(QPalette.ColorRole.Text, enabled)
        return _QInk(color, self.__secondaryInk(color, enabled), _iconFontFor(self.style()))

    def __accentInk(self) -> _QInk:
        """Rend l'encre d'accent, celle de l'animation en cours."""
        accent = self.__color(QPalette.ColorRole.Accent)
        return _QInk(accent, accent, _iconFontFor(self.style()))

    def __secondaryInk(self, ink: QColor, enabled: bool) -> QColor:
        """Rend l'encre atténuée du thème, ou *ink* atténuée si celle du thème se voit mal sur le fond."""
        placeholder = self.__color(QPalette.ColorRole.PlaceholderText, enabled)
        base = self.__color(QPalette.ColorRole.Base, enabled)
        if abs(placeholder.lightnessF() - base.lightnessF()) < self._MinimumSecondaryContrast:
            return _withAlpha(ink, self._SecondaryAlpha)
        return placeholder

    def __highlightRect(self, g: _QStripGeometry, target: _QTarget) -> QRectF | None:
        """Calcule la zone rehaussée de *target* : le motif d'un repère, ou le bouton entier."""
        cell = g.cellOf(target)
        if cell is None:
            return None
        m = g.metrics
        half = m.highlightHalfHeight()
        if isinstance(target, int):
            width = m.markerMotifWidth()
            return QRectF(cell.centerX() - width / 2.0, g.axisY - half, width, 2.0 * half)
        return QRectF(cell.rect.left() + 1.0, g.axisY - half, cell.rect.width() - 2.0, 2.0 * half)

    def __paintPanel(self, p: QPainter, g: _QStripGeometry) -> None:
        """Peint le fond, celui d'un champ de saisie du style courant."""
        option = QStyleOptionFrame()
        option.initFrom(self)
        if g.collapsed:
            option.rect = g.frame.adjusted(-0.5, -0.5, 0.5, 0.5).toRect()
        option.lineWidth = self.style().pixelMetric(QStyle.PixelMetric.PM_DefaultFrameWidth, option, self)
        option.state &= ~(QStyle.StateFlag.State_MouseOver | QStyle.StateFlag.State_HasFocus)
        self.style().drawPrimitive(QStyle.PrimitiveElement.PE_PanelLineEdit, option, p, self)

    def __paintHighlight(self, p: QPainter, g: _QStripGeometry, active: _QTarget | None) -> None:
        """Peint le rehaussement du bouton animé, puis celui de l'élément actif."""
        radius = g.metrics.cornerRadius()
        p.setPen(Qt.PenStyle.NoPen)
        for cell in g.buttons:
            action = cast(QDomainExplorerBox.Action, cell.target)
            if self.__isAnimating(action) and (rect := self.__highlightRect(g, action)) is not None:
                p.setBrush(_withAlpha(self.__color(QPalette.ColorRole.Accent), self._AnimatedAlpha))
                p.drawRoundedRect(rect, radius, radius)
        if active is None or not self.isEnabled() or not self.__isEligible(active):
            return
        if (rect := self.__highlightRect(g, active)) is not None:
            alpha = self._PressAlpha if self.__isPressShown() else self._HoverAlpha
            p.setBrush(_withAlpha(self.__color(QPalette.ColorRole.Text), alpha))
            p.drawRoundedRect(rect, radius, radius)

    def __paintAxis(self, p: QPainter, g: _QStripGeometry) -> None:
        """Peint l'axe et ses butées."""
        if g.collapsed:
            return
        m = g.metrics
        alpha = self._AxisAnimatedAlpha if self.__engine.isActive() else self._AxisAlpha
        pen = QPen(_withAlpha(self.__color(QPalette.ColorRole.Text), alpha), m.pen)
        pen.setCapStyle(Qt.PenCapStyle.FlatCap)
        p.setPen(pen)
        p.drawLine(QPointF(g.axisLeft, g.axisY), QPointF(g.axisRight, g.axisY))
        half = m.barHalf()
        for x in (g.axisLeft, g.axisRight):  # end stops always visible
            p.drawLine(QPointF(x, g.axisY - half), QPointF(x, g.axisY + half))

    def __paintMarkerGlyph(self, p: QPainter, g: _QStripGeometry, active: _QTarget | None) -> None:
        """Peint le glyphe du repère actif."""
        if not isinstance(active, int) or active >= len(g.markers) or not self.__isShown(active):
            return
        _drawMarker(p, QPointF(g.markers[active].centerX(), g.axisY), g.metrics,
                    self.__ink(self.__isEligible(active)),
                    first=active == 0, last=active == self.__markerCount - 1)

    def __paintActionGlyphs(self, p: QPainter, g: _QStripGeometry) -> None:
        """Peint le glyphe de chaque bouton visible, ou ⏸ pour l'animation en cours."""
        for cell in g.buttons:
            action = cast(QDomainExplorerBox.Action, cell.target)
            if self.__isAnimating(action):
                _drawPause(p, cell.rect, g.metrics, self.__accentInk())  # what a click does now
            else:
                self._ActionGlyphs[action](p, cell.rect, g.metrics, self.__ink(self.__isEligible(action)))

    def __paintCollapseToggle(self, p: QPainter, g: _QStripGeometry) -> None:
        """Peint l'indicateur de repliement, et le point d'une animation qui continue, repliée."""
        if g.toggle is None:
            return
        m, c = g.metrics, g.toggle.rect.center()
        size = round(m.toggleIndicatorSize())
        option = QStyleOption()
        option.initFrom(self)
        option.rect = QRect(round(c.x() - size / 2.0), round(g.axisY - size / 2.0), size, size)
        option.state |= QStyle.StateFlag.State_Children
        if not self.__collapsed:
            option.state |= QStyle.StateFlag.State_Open
        self.style().drawPrimitive(QStyle.PrimitiveElement.PE_IndicatorBranch, option, p, self)
        if self.__collapsed and self.__engine.isActive():
            radius = m.activityDotRadius()
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(self.__color(QPalette.ColorRole.Accent))
            p.drawEllipse(QPointF(c.x(), g.axisY + m.highlightHalfHeight() - 2.0 * radius), radius, radius)

    def __paintAnimationMarker(self, p: QPainter, g: _QStripGeometry) -> None:
        """Peint le curseur d'animation sur l'axe."""
        if g.collapsed or (cursor := self.__animationCursor()) is None:
            return
        x, half = g.positionX(cursor), g.metrics.cursorHalf()
        pen = QPen(self.__color(QPalette.ColorRole.Accent), g.metrics.pen * 2.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawLine(QPointF(x, g.axisY - half), QPointF(x, g.axisY + half))

    def __paintFocus(self, p: QPainter, g: _QStripGeometry) -> None:
        """Peint le cadre de focus autour de l'élément qui l'a."""
        if not self.hasFocus() or self.__focus is None:
            return
        rect = self.__highlightRect(g, self.__focus)
        if rect is None:
            return
        radius = g.metrics.cornerRadius()
        p.setPen(QPen(self.__color(QPalette.ColorRole.Accent), g.metrics.pen))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)

    # ================================================================ private

    def __defaultToolTips(self) -> dict[QDomainExplorerBox.Action, str]:
        return {
            QDomainExplorerBox.Action.ResetToDefault: self.tr("reset"),
            QDomainExplorerBox.Action.Randomize: self.tr("randomize"),
            QDomainExplorerBox.Action.AnimWrap: self.tr("anim wrap"),
            QDomainExplorerBox.Action.AnimBounce: self.tr("anim bounce"),
        }

    def __checkedMarker(self, index: int) -> int:
        """The marker index, checked: a negative index does not count from the end."""
        if not 0 <= index < self.__markerCount:
            raise IndexError(f"marker index {index} out of range 0..{self.__markerCount - 1}")
        return index

    def __buttonHeight(self) -> int:
        """Hauteur d'un QPushButton sans texte, selon le style courant."""
        opt = QStyleOptionButton()
        opt.initFrom(self)
        content = self.fontMetrics().size(Qt.TextFlag.TextShowMnemonic, "XXXX")
        opt.rect.setSize(content)
        return self.style().sizeFromContents(
            QStyle.ContentsType.CT_PushButton, opt, content, self).height()

    def __remembered(self, groupIndex: int, group: list[_QTarget]) -> _QTarget:
        last = self.__lastInGroup.get(groupIndex)
        return last if last is not None and last in group else group[0]

    def __setHover(self, x: float) -> None:
        target = self.__targetAt(x)
        if target is not None and not self.__isShown(target):
            target = None  # hidden marker: inert slice
        if target != self.__hover:
            self.__hover = target
            self.update()

    def __setFocus(self, target: _QTarget) -> None:
        self.__focus = target
        self.__lastInGroup[self.__groupIndex(target)] = target
        self.setAccessibleName(self.tr("Navigation: {}").format(self.__toolTipText(target)))
        self.update()

    def __moveWithinGroup(self, step: int) -> None:
        """Flèches : déplacement dans le groupe courant, sans boucler."""
        if self.__focus is None:
            return
        group = self.__groupOf(self.__focus)
        if self.__focus not in group:
            return
        i = group.index(self.__focus) + step
        if 0 <= i < len(group):
            self.__setFocus(group[i])

    def __refocusAfterLoss(self, lost: _QTarget) -> None:
        """Repli du focus : même groupe d'abord, puis les autres dans l'ordre d'affichage."""
        groups = self.__focusGroups()
        same = self.__groupIndex(lost)
        candidates = ([t for key, g in groups if key == same for t in g]
                      + [t for key, g in groups if key != same for t in g])
        self.__focus = candidates[0] if candidates else None

    def __forgetIneligible(self, target: _QTarget) -> None:
        if self.__isEligible(target):
            return
        if target == self.__animatedAction:
            self.stopAnimation()
        if target == self.__pressed:
            self.__pressed, self.__pressedByKey = None, False
        if target == self.__hover and not self.__isShown(target):
            self.__hover = None
        if target == self.__focus:
            self.__refocusAfterLoss(target)

    def __domainPosition(self) -> float:
        """Position normalisée courante du domaine : celle du binding, sinon la position interne."""
        if self.__binding is not None:
            size = self.__binding.size()
            if size <= 1:
                return 0.0
            return min(max(self.__binding.index(), 0), size - 1) / (size - 1)
        return self.markerPosition(self.__ownIndex)

    def __advanceOwnIndex(self, mode: QDomainExplorerBox.AnimationMode) -> None:
        n = self.__markerCount
        match mode:
            case QDomainExplorerBox.AnimationMode.Wrap:
                self.__ownIndex = (self.__ownIndex + 1) % n
            case QDomainExplorerBox.AnimationMode.Bounce:
                if not 0 <= self.__ownIndex + self.__ownDirection < n:
                    self.__ownDirection = -self.__ownDirection
                self.__ownIndex += self.__ownDirection

    @Slot()
    def __advanceAnimation(self) -> None:
        if (mode := self.animationMode()) is None:
            return
        if self.__binding is None:
            self.__advanceOwnIndex(mode)
        self.animationStepped.emit(mode)  # a binding moves its domain here, synchronously
        position = self.__domainPosition()
        # A step backwards while wrapping is the return to the start: jump, do not glide across.
        wrapped = mode is QDomainExplorerBox.AnimationMode.Wrap and position < self.__cursorTo
        self.__cursorFrom = position if wrapped else self.__cursorTo
        self.__cursorTo = position

    @Slot(int)
    def __relayMarker(self, index: int) -> None:
        last = self.__markerCount - 1
        for follower in self.followers():
            follower.activateMarker(round(index / last * (follower.markerCount() - 1)))

    @Slot(Action)
    def __relayAction(self, action: QDomainExplorerBox.Action) -> None:
        for follower in self.followers():
            follower.activateAction(action)

    @Slot(float)
    def __relaySpeedFactor(self, factor: float) -> None:
        for follower in self.followers():
            follower.setSpeedFactor(factor)

    @Slot(bool)
    def __relayCollapsed(self, collapsed: bool) -> None:
        for follower in self.followers():
            follower.setCollapsed(collapsed)

    def __forgetFollower(self, follower: QDomainExplorerBox, *_: object) -> None:
        """Retrait d'un suiveur en cours de destruction : sans appel vers lui."""
        if shiboken6.isValid(self) and follower in self.__followers:  # the leader may be gone first
            self.__followers.remove(follower)
            self.__followerLinks.pop(follower, None)
            self.__relayAnimationState()

    @Slot()
    def __relayAnimationState(self) -> None:
        """Recalcule l'état agrégé d'un pilote ; émet `animationStateChanged` s'il change."""
        state = self.animationState() if self.__followers else QDomainExplorerBox.AnimationState.Idle
        if state is not self.__relayState:
            self.__relayState = state
            self.animationStateChanged.emit(state)
        self.update()

    @Slot()
    def __relayEngineState(self) -> None:
        state = self.animationState()
        if state is QDomainExplorerBox.AnimationState.Idle:
            self.__animatedAction = None
        self.animationStateChanged.emit(state)
        self.update()

    # -- Reached by their mangled name ---------------------------------------------
    # The tests reach some private helpers. Python mangles a private name with the class it is
    # written in: outside this class, `__geometry` is `_QDomainExplorerBox__geometry`. Pyright
    # does not mangle: each line below, a no-op at run time, declares the mangled name to it.
    # Like a friend declaration, the list says who reaches in.

    # By the tests only.
    _QDomainExplorerBox__animationCursor = __animationCursor
    _QDomainExplorerBox__geometry = __geometry
    _QDomainExplorerBox__isAnimating = __isAnimating
    _QDomainExplorerBox__toolTipText = __toolTipText


class QDomainBinding[T, V = int](QAbstractObject):
    """Le contrat d'un binding : il relie un `QDomainExplorerBox` au domaine d'un autre élément.

    L'explorateur ne connaît pas le domaine qu'il parcourt. Le binding fait le lien : il traduit
    chaque geste de l'explorateur en un déplacement dans l'élément lié, par exemple la valeur d'un
    `QSpinBox` ou la ligne courante d'une `QListView`. L'élément est souvent un widget, mais tout
    objet convient, du moment que le binding sait lire et changer sa position.

    On construit un binding à part, puis on le donne à l'explorateur par
    `QDomainExplorerBox.setBinding`. L'explorateur en devient le parent, et le détruit quand un
    autre binding le remplace. Le module offre des bindings prêts à l'emploi pour les widgets
    courants de Qt, et `QCallbackDomainBinding` en compose un à partir de fonctions, sans classe
    dérivée.

    .. rubric:: Index et valeur

    Le binding parle deux langues. L'index est celle de l'explorateur : une position entière du
    domaine, de ``0`` à ``size() - 1``. La valeur est celle de l'élément lié : ce qu'il contient à
    cette position, par exemple le réel d'un `QDoubleSpinBox`. `valueFromIndex` et `indexFromValue`
    traduisent de l'une à l'autre, comme `QStyle.sliderValueFromPosition` et
    `QStyle.sliderPositionFromValue`. Par défaut, la valeur est l'index lui-même : c'est le cas d'un
    domaine sans valeur propre, comme les lignes d'une liste ou les onglets d'un `QTabWidget`.

    Les deux paramètres de type suivent cette distinction. ``T`` est le type de l'élément lié, que
    rend `element`. ``V`` est le type d'une valeur ; il vaut `int` par défaut, quand la valeur est
    l'index.

    .. rubric:: L'effet de chaque geste

    .. list-table::
       :header-rows: 1
       :widths: 35 65

       * - Geste sur l'explorateur
         - Effet sur le domaine
       * - Repère à la position normalisée *t*
         - ``setIndex(round(t * (size() - 1)))`` : la position la plus proche.
       * - `QDomainExplorerBox.Action.ResetToDefault`
         - `resetToDefault` : la position par défaut.
       * - `QDomainExplorerBox.Action.Randomize`
         - ``setIndex(randomIndex())``.
       * - Pas d'animation `QDomainExplorerBox.AnimationMode.Wrap`
         - La position suivante ; après la dernière, la première.
       * - Pas d'animation `QDomainExplorerBox.AnimationMode.Bounce`
         - La position voisine, en changeant de sens à chaque extrémité. Le sens se conserve d'une
           animation à la suivante.

    Une animation part de la position courante, `index`. Si l'élément n'est à aucune position,
    `index` rend un nombre négatif, et l'animation part de la première. Sur un domaine vide, les
    repères, la valeur par défaut, le tirage au hasard et les animations sont sans effet.

    .. rubric:: Valeur par défaut

    `QDomainExplorerBox.Action.ResetToDefault` ramène le domaine à sa valeur par défaut. Tant
    qu'elle n'est pas définie, c'est la valeur de la première position, relue à chaque usage : elle
    suit le domaine quand il change. `setDefaultValue`, ou le paramètre *defaultValue* du
    constructeur, la fixe. Elle est alors gardée telle quelle, sans arrondi ni bornage, et
    `unsetDefaultValue` l'oublie.

    Seule la valeur est gardée. `defaultIndex` en déduit la position à chaque lecture : la position
    la plus proche, bornée au domaine. Elle reste donc juste si la plage de l'élément change. Sur un
    `QSpinBox` de plage 10 à 14, la valeur par défaut ``12`` est la position ``2`` ; si la plage
    devient 0 à 20, elle est la position ``12``. `setDefaultIndex` est une commodité : elle garde la
    valeur de la position donnée, lue à cet instant.

    .. rubric:: Écrire un binding

    `QDomainBinding` est une classe abstraite, dérivée de `QAbstractObject`. Une classe dérivée
    fournit au moins `index`, `setIndex` et `size`, ses trois fonctions abstraites. S'il lui en
    manque une, Python refuse de l'instancier et lève `TypeError`, qui nomme les fonctions
    manquantes. Si une position porte une valeur autre que son index, elle redéfinit aussi
    `valueFromIndex` et `indexFromValue`, ensemble, et fixe ``V``. Elle peut encore redéfinir
    `resetToDefault`, `randomIndex`, `markerCountHint`, et l'une des deux sources d'infobulles :
    `markerToolTip`, qui compose le texte d'un repère au survol, ou `markerToolTips`, une liste d'un
    texte par repère.

    Le binding ne garde aucune position à lui : `index` et `size` lisent l'élément à chaque appel, si
    bien que le domaine peut changer en cours de route. `setIndex` doit tolérer une position hors du
    domaine, sans erreur.

    See Also:
        `QDomainExplorerBox`, `QCallbackDomainBinding`.
    """

    defaultValueChanged = Signal(object, arguments=["value"])
    """Émis quand un mutateur change la valeur par défaut.

    Une valeur non définie qui suit un changement du domaine ne l'émet pas.

    Args:
        value: La nouvelle valeur par défaut, de type ``V``.
    """

    def __init__(self, element: T, *, defaultValue: V | None = None, parent: QObject | None = None) -> None:
        """Construit un binding pour l'élément *element*.

        Args:
            element: L'élément lié, gardé tel quel. Voir `element`.
            defaultValue: La valeur par défaut, dans la langue de l'élément, ou ``None`` pour la laisser
                non définie.
            parent: L'objet parent. L'explorateur le remplace à l'attachement.
        """
        super().__init__(parent)
        self.__element: T = element
        self.__defaultValue: V | None = defaultValue
        self.__widget: QDomainExplorerBox | None = None
        self.__bounceDirection: int = 1

    def element(self) -> T:
        """Rend l'élément lié, celui que reçoit le constructeur."""
        return self.__element

    def widget(self) -> QDomainExplorerBox | None:
        """Rend l'explorateur auquel le binding est attaché, ou ``None``."""
        return self.__widget

    @abstractmethod
    def index(self) -> int:
        """La position courante du domaine, de ``0`` à ``size() - 1``.

        Un nombre négatif signifie que l'élément n'est à aucune position, comme une liste sans ligne
        courante. Une animation part alors de la première. Le binding ne garde pas de position à lui, et
        la lit dans l'élément à chaque appel. Une classe dérivée doit fournir cette fonction.

        Par défaut : celle de l'élément lié.
        """

    @abstractmethod
    @Slot(int)
    def setIndex(self, index: int) -> None:
        """Place le domaine à la position *index*.

        Une classe dérivée doit fournir cette fonction. Elle doit tolérer une position hors du
        domaine, sans erreur.

        Args:
            index: La nouvelle position, de ``0`` à ``size() - 1``.
        """

    @abstractmethod
    def size(self) -> int:
        """Rend le nombre de positions du domaine.

        Le nombre est relu à chaque usage : il peut changer, comme le nombre de lignes d'une liste. Une
        classe dérivée doit fournir cette fonction.

        Returns:
            Le nombre de positions, ``0`` pour un domaine vide.
        """

    # ============================================================== API default

    def valueFromIndex(self, index: int) -> V:
        """Rend la valeur que porte la position *index*.

        Une classe dérivée la redéfinit avec `indexFromValue`, sa réciproque, quand une position porte
        une valeur autre que son index. Une position hors du domaine n'est pas une erreur : la valeur
        rendue prolonge alors le domaine, quand cela a un sens.

        Args:
            index: La position.

        Returns:
            La valeur à cette position. Ici, l'index lui-même.
        """
        return cast(V, index)

    def indexFromValue(self, value: V) -> int:
        """Rend la position la plus proche de la valeur *value*.

        C'est la réciproque de `valueFromIndex` : pour toute position *i* du domaine,
        ``indexFromValue(valueFromIndex(i))`` vaut *i*. L'inverse n'est pas garanti, car une valeur
        entre deux positions est arrondie. La position rendue n'a pas à être bornée au domaine :
        `defaultIndex` s'en charge.

        Args:
            value: La valeur, dans la langue de l'élément lié.

        Returns:
            La position la plus proche. Ici, la valeur elle-même.
        """
        return cast(int, value)

    def defaultValue(self) -> V:
        """La valeur par défaut du domaine, celle où `resetToDefault` le ramène.

        Une valeur fixée est gardée telle quelle, sans arrondi ni bornage : elle reste celle demandée si
        l'élément change de plage ou de précision. `defaultValueChanged` n'est émis que si un mutateur
        change la valeur rendue.

        Par défaut : non définie. C'est alors la valeur de la première position,
        ``valueFromIndex(0)``, relue à chaque appel.
        """
        if self.__defaultValue is None:
            return self.valueFromIndex(0)
        return self.__defaultValue

    @Slot(object)
    def setDefaultValue(self, value: V) -> None:
        self.__storeDefaultValue(value)

    @Slot()
    def unsetDefaultValue(self) -> None:
        """Oublie la valeur par défaut, qui redevient celle de la première position.

        Émet `defaultValueChanged` si la valeur rendue par `defaultValue` change.
        """
        self.__storeDefaultValue(None)

    def defaultIndex(self) -> int:
        """La position par défaut du domaine, déduite de `defaultValue` à chaque lecture.

        C'est la position la plus proche de la valeur par défaut, bornée de ``0`` à ``size() - 1``.

        Par défaut : ``0``, la première position, tant que la valeur par défaut n'est pas définie.
        """
        if self.__defaultValue is None:
            return 0
        return max(0, min(self.indexFromValue(self.__defaultValue), self.size() - 1))

    @Slot(int)
    def setDefaultIndex(self, index: int) -> None:
        """Fixe la valeur par défaut à celle de la position *index*, lue maintenant.

        Équivaut à ``setDefaultValue(valueFromIndex(index))``. Si la plage de l'élément change ensuite,
        le défaut reste cette valeur, et non cette position.

        Args:
            index: La position.
        """
        self.setDefaultValue(self.valueFromIndex(index))

    @Slot()
    def resetToDefault(self) -> None:
        """Place le domaine à sa position par défaut, `defaultIndex`.

        C'est l'effet de `QDomainExplorerBox.Action.ResetToDefault`. Sans effet sur un domaine vide. Une
        classe dérivée dont l'élément accepte des valeurs entre deux positions peut la redéfinir pour
        restaurer `defaultValue` exactement, comme `QDoubleSpinBoxDomainBinding`.
        """
        if self.size() > 0:
            self.setIndex(self.defaultIndex())

    # =============================================================== API hints

    def randomIndex(self) -> int:
        """Rend la position où `QDomainExplorerBox.Action.Randomize` place le domaine.

        Returns:
            Une position tirée uniformément de ``0`` à ``size() - 1``, ou ``0`` pour un domaine vide.
        """
        n = self.size()
        return random.randrange(n) if n > 0 else 0

    def markerCountHint(self) -> int:
        """Rend le nombre de repères que l'explorateur prend à l'attachement.

        `QDomainExplorerBox.setBinding` l'applique toujours. Un `QDomainExplorerBox.setMarkerCount`
        ultérieur reprend la main.

        Returns:
            La taille du domaine, bornée de ``2`` à `QDomainExplorerBox.DefaultMarkerCount`.
        """
        return max(2, min(self.size(), QDomainExplorerBox.DefaultMarkerCount))

    def markerToolTips(self, markerCount: int) -> Sequence[str] | None:
        """Rend les infobulles des repères, une par repère, ou ``None``.

        C'est la forme la plus simple pour une classe dérivée : une liste complète. `markerToolTip`
        la lit à chaque survol, avec le nombre de repères du moment, et en prend le texte du repère
        survolé. Une liste d'une autre longueur que *markerCount* est ignorée : les repères gardent
        leur position en pourcentage.

        Args:
            markerCount: Le nombre de repères de l'explorateur, `QDomainExplorerBox.markerCount`.

        Returns:
            Une séquence de *markerCount* textes, ou ``None`` pour garder les pourcentages. Ici,
            ``None``.
        """
        return None

    def markerToolTip(self, index: int, markerCount: int) -> str | None:
        """Rend l'infobulle du repère *index*, ou ``None`` pour garder son pourcentage.

        `QDomainExplorerBox.markerToolTip` l'appelle au survol du repère, et non à l'attachement,
        comme une vue demande ``ToolTipRole`` à son modèle. Le texte suit ainsi le domaine courant :
        une classe dérivée le compose à partir de l'élément, lu à cet instant. `_markerIndex` donne
        la position du domaine où mène le repère.

        Args:
            index: L'indice du repère, de ``0`` à ``markerCount - 1``.
            markerCount: Le nombre de repères de l'explorateur, `QDomainExplorerBox.markerCount`.

        Returns:
            Le texte du repère. Ici, celui de rang *index* dans `markerToolTips`, si cette liste
            compte *markerCount* textes, sinon ``None``.
        """
        toolTips = self.markerToolTips(markerCount)
        if toolTips is None or len(toolTips) != markerCount or not 0 <= index < markerCount:
            return None
        return toolTips[index]

    def _markerIndex(self, index: int, markerCount: int) -> int | None:
        """Rend la position du domaine où mène le repère *index*, ou ``None`` sur un domaine vide.

        C'est la position où le binding place le domaine quand le repère est activé : la plus proche
        de sa position normalisée, ``index / (markerCount - 1)``.

        Args:
            index: L'indice du repère.
            markerCount: Le nombre de repères de l'explorateur, au moins ``2``.

        Returns:
            La position, de ``0`` à ``size() - 1``, ou ``None`` si le domaine est vide.
        """
        n = self.size()
        if n <= 0:
            return None
        t = index / (markerCount - 1) if markerCount > 1 else 0.0
        return round(t * (n - 1))

    def _genericMarkerToolTips(self, markerCount: int) -> list[str]:
        """Compose des infobulles génériques : « go to first », « go to middle » et « go to last ».

        Elles ne dépendent pas du contenu de l'élément, seulement du nombre de repères.

        Args:
            markerCount: Le nombre de repères.

        Returns:
            Un texte par repère.
        """
        if markerCount <= 1:
            return [self.tr("go to first")]
        return [
            self.tr("go to first") if i == 0
            else self.tr("go to last") if i == markerCount - 1
            else self.tr("go to middle")
            for i in range(markerCount)
        ]

    def __attach(self, widget: QDomainExplorerBox) -> None:
        """Relie le binding aux signaux de *widget*. Seul `QDomainExplorerBox.setBinding` l'appelle."""
        self.__widget = widget
        widget.positionRequested.connect(self.__moveToPosition)
        widget.triggered.connect(self.__runAction)
        widget.animationStepped.connect(self.__stepIndex)

    def __detach(self, widget: QDomainExplorerBox) -> None:
        """Défait les liens de `__attach`. Seul `QDomainExplorerBox.setBinding` l'appelle."""
        widget.positionRequested.disconnect(self.__moveToPosition)
        widget.triggered.disconnect(self.__runAction)
        widget.animationStepped.disconnect(self.__stepIndex)
        self.__widget = None

    def __storeDefaultValue(self, value: V | None) -> None:
        previous = self.defaultValue()
        self.__defaultValue = value
        current = self.defaultValue()
        if current != previous:
            self.defaultValueChanged.emit(current)

    @Slot(float)
    def __moveToPosition(self, t: float) -> None:
        n = self.size()
        if n <= 0:
            return
        self.setIndex(round(t * (n - 1)))

    @Slot(QDomainExplorerBox.Action)
    def __runAction(self, action: QDomainExplorerBox.Action) -> None:
        match action:
            case QDomainExplorerBox.Action.ResetToDefault:
                self.resetToDefault()
            case QDomainExplorerBox.Action.Randomize:
                if self.size() > 0:
                    self.setIndex(self.randomIndex())
            case _:
                pass  # any additional instantaneous actions: ignored here

    @Slot(QDomainExplorerBox.AnimationMode)
    def __stepIndex(self, mode: QDomainExplorerBox.AnimationMode) -> None:
        n = self.size()
        if n <= 0:
            return
        row = self.index()
        match mode:
            case QDomainExplorerBox.AnimationMode.Wrap:
                row = (row + 1) % n
            case QDomainExplorerBox.AnimationMode.Bounce:
                if n > 1:
                    if not 0 <= row + self.__bounceDirection < n:
                        self.__bounceDirection = -self.__bounceDirection
                    row += self.__bounceDirection
                # n == 1: only one valid position, the bounce just stays there (nothing to do).
        self.setIndex(row)

    # -- Reached by their mangled name ---------------------------------------------
    # As `QWidget.setLayout` installs a layout, `QDomainExplorerBox.setBinding` attaches and
    # detaches its binding through these private methods. Outside this class, `__attach` is
    # `_QDomainBinding__attach`. Pyright does not mangle: each line below, a no-op at run time,
    # declares the mangled name to it. Like a friend declaration, the list says who reaches in.
    # Pyright still reads the mangled name as a protected one used outside its class: each call
    # keeps its `reportPrivateUsage` ignore.

    # By `QDomainExplorerBox.setBinding`.
    _QDomainBinding__attach = __attach
    _QDomainBinding__detach = __detach


class QCallbackDomainBinding[T, V = int](QDomainBinding[T, V]):
    """Un binding fait de fonctions : il relie un élément sans écrire de classe dérivée.

    Chaque fonction que redéfinirait une classe dérivée de `QDomainBinding` devient un paramètre du
    constructeur. Une méthode liée de l'élément convient souvent telle quelle, comme
    ``rows.currentRow``, sans fonction intermédiaire.

    Trois fonctions sont obligatoires. Elles décrivent le domaine en positions : *index* rend la
    position courante, *setIndex* place le domaine à une position, et *size* rend le nombre de
    positions. Elles suffisent : la valeur d'une position est alors son index, et la valeur par
    défaut est une position. Ici, le retour à la valeur par défaut sélectionne la deuxième ligne : ::

        rows = QListWidget()
        rows.addItems(["Low", "Medium", "High"])
        binding = QCallbackDomainBinding(rows, index=rows.currentRow, setIndex=rows.setCurrentRow,
                                         size=rows.count, defaultValue=1)
        explorer.setBinding(binding)

    Deux fonctions sont optionnelles, et vont toujours ensemble. Elles donnent à chaque position une
    valeur propre : *valueFromIndex* rend la valeur d'une position, et *indexFromValue* la position
    la plus proche d'une valeur. La valeur par défaut s'exprime alors en valeur, et ``V`` est le type
    de ces valeurs. Ici, la valeur par défaut est un facteur de zoom : ::

        zooms = [0.5, 1.0, 2.0, 4.0]
        combo = QComboBox()
        combo.addItems([f"×{zoom:g}" for zoom in zooms])
        binding = QCallbackDomainBinding(
            combo, index=combo.currentIndex, setIndex=combo.setCurrentIndex, size=combo.count,
            valueFromIndex=zooms.__getitem__, indexFromValue=zooms.index, defaultValue=1.0)
        binding.defaultIndex()  # 1

    La valeur par défaut suit les règles de `QDomainBinding` : gardée telle quelle, et modifiable
    ensuite par `setDefaultValue`, `setDefaultIndex` et `unsetDefaultValue`. Ce n'est jamais une
    fonction : un défaut qui doit changer se fixe de nouveau par ces fonctions. La fonction
    optionnelle *randomIndex* remplace le tirage uniforme de `QDomainExplorerBox.Action.Randomize`.

    .. rubric:: Infobulles des repères

    La fonction optionnelle *markerToolTip* donne l'infobulle d'un repère. Elle reçoit la position
    du domaine où mène le repère, et non l'indice du repère : le binding fait la conversion, par la
    règle de `QDomainBinding._markerIndex`. Elle rend le texte de cette position, ou ``None`` pour
    garder le pourcentage du repère. Elle est appelée au survol, si bien que le texte suit le
    domaine. Ici, chaque repère montre le texte de la ligne où il mène : ::

        binding = QCallbackDomainBinding(
            rows, index=rows.currentRow, setIndex=rows.setCurrentRow, size=rows.count,
            markerToolTip=lambda row: rows.item(row).text())

    See Also:
        `QDomainBinding`.
    """

    def __init__(
        self,
        element: T,
        *,
        index: Callable[[], int],
        setIndex: Callable[[int], None],
        size: Callable[[], int],
        valueFromIndex: Callable[[int], V] | None = None,
        indexFromValue: Callable[[V], int] | None = None,
        defaultValue: V | None = None,
        randomIndex: Callable[[], int] | None = None,
        markerToolTip: Callable[[int], str | None] | None = None,
        parent: QObject | None = None,
    ) -> None:
        """Construit un binding à partir des fonctions qui lisent et changent l'élément lié.

        Args:
            element: L'élément lié, gardé tel quel. Voir `element`.
            index: La fonction qui rend la position courante.
            setIndex: La fonction qui place le domaine à une position.
            size: La fonction qui rend le nombre de positions.
            valueFromIndex: La fonction qui rend la valeur d'une position, ou ``None`` si la valeur est
                l'index.
            indexFromValue: La fonction qui rend la position la plus proche d'une valeur, ou ``None`` si
                la valeur est l'index.
            defaultValue: La valeur par défaut, ou ``None`` pour la laisser non définie. Sans les deux
                conversions, c'est une position.
            randomIndex: La fonction qui rend une position au hasard, ou ``None`` pour un tirage
                uniforme.
            markerToolTip: La fonction qui rend l'infobulle d'une position du domaine, ou ``None``
                pour l'infobulle par défaut, le pourcentage du repère.
            parent: L'objet parent.

        Raises:
            ValueError: Si une seule des deux conversions est donnée.
        """
        super().__init__(element, defaultValue=defaultValue, parent=parent)
        if (valueFromIndex is None) != (indexFromValue is None):
            raise ValueError("valueFromIndex and indexFromValue must be given together")
        self.__index: Callable[[], int] = index
        self.__setIndex: Callable[[int], None] = setIndex
        self.__size: Callable[[], int] = size
        self.__valueFromIndex: Callable[[int], V] | None = valueFromIndex
        self.__indexFromValue: Callable[[V], int] | None = indexFromValue
        self.__randomIndex: Callable[[], int] | None = randomIndex
        self.__markerToolTip: Callable[[int], str | None] | None = markerToolTip

    @override
    def index(self) -> int:
        """La position courante, que rend la fonction *index* du constructeur.

        Par défaut : celle de l'élément lié, lue à chaque appel.
        """
        return self.__index()

    @override
    @Slot(int)
    def setIndex(self, index: int) -> None:
        self.__setIndex(index)

    @override
    def size(self) -> int:
        """Rend le nombre de positions, que donne la fonction *size* du constructeur."""
        return self.__size()

    @override
    def valueFromIndex(self, index: int) -> V:
        """Rend la valeur de la position *index*, par la fonction *valueFromIndex* du constructeur.

        Sans cette fonction, la valeur est l'index lui-même.
        """
        return super().valueFromIndex(index) if self.__valueFromIndex is None else self.__valueFromIndex(index)

    @override
    def indexFromValue(self, value: V) -> int:
        """Rend la position la plus proche de *value*, par la fonction *indexFromValue* du constructeur.

        Sans cette fonction, la position est la valeur elle-même.
        """
        return super().indexFromValue(value) if self.__indexFromValue is None else self.__indexFromValue(value)

    @override
    def randomIndex(self) -> int:
        """Rend une position au hasard, par la fonction *randomIndex* du constructeur.

        Sans cette fonction, la position est tirée uniformément, comme dans `QDomainBinding`.
        """
        return super().randomIndex() if self.__randomIndex is None else self.__randomIndex()

    @override
    def markerToolTip(self, index: int, markerCount: int) -> str | None:
        """Rend l'infobulle du repère *index*, par la fonction *markerToolTip* du constructeur.

        La fonction reçoit la position du domaine où mène le repère. Sans cette fonction, ou sur un
        domaine vide, l'infobulle est celle de `QDomainBinding.markerToolTip`.
        """
        position = self._markerIndex(index, markerCount)
        if self.__markerToolTip is None or position is None:
            return super().markerToolTip(index, markerCount)
        return self.__markerToolTip(position)


class QSliderDomainBinding(QDomainBinding[QAbstractSlider, int]):
    """Le binding d'un `QAbstractSlider` : `QSlider`, `QDial` ou `QScrollBar`.

    Le domaine est la plage du curseur, de `QAbstractSlider.minimum` à `QAbstractSlider.maximum`,
    une position par entier. La position *i* porte la valeur ``minimum() + i`` : la valeur par
    défaut se donne donc comme une valeur du curseur. L'infobulle d'un repère est la valeur où il
    mène, comme ``42``, lue dans la plage courante.

    See Also:
        `QSpinBoxDomainBinding`.
    """

    @override
    def index(self) -> int:
        """La position de la valeur du curseur : ``value() - minimum()``.

        Par défaut : celle de la valeur courante du curseur.
        """
        return self.indexFromValue(self.element().value())

    @override
    @Slot(int)
    def setIndex(self, index: int) -> None:
        self.element().setValue(self.valueFromIndex(index))

    @override
    def size(self) -> int:
        """Rend le nombre de positions : ``maximum() - minimum() + 1``."""
        return self.element().maximum() - self.element().minimum() + 1

    @override
    def valueFromIndex(self, index: int) -> int:
        """Rend la valeur du curseur à la position *index* : ``minimum() + index``."""
        return self.element().minimum() + index

    @override
    def indexFromValue(self, value: int) -> int:
        """Rend la position de la valeur *value* du curseur : ``value - minimum()``."""
        return value - self.element().minimum()

    @override
    def markerToolTip(self, index: int, markerCount: int) -> str | None:
        """Rend la valeur du curseur où mène le repère *index*, comme ``42``."""
        position = self._markerIndex(index, markerCount)
        return None if position is None else str(self.valueFromIndex(position))


class QButtonDomainBinding(QDomainBinding[QAbstractButton, bool]):
    """Le binding d'un bouton cochable : `QCheckBox`, `QRadioButton`, ou tout bouton rendu cochable.

    Le domaine a deux positions : ``0`` pour non coché, ``1`` pour coché. La valeur d'une position
    est l'état coché, un booléen : la valeur par défaut se donne comme ``True`` ou ``False``. Les
    infobulles des repères sont « unchecked » et « checked ». Sur un bouton non cochable,
    `setIndex` est sans effet, comme `QAbstractButton.setChecked`.

    See Also:
        `QButtonGroupDomainBinding`.
    """

    @override
    def index(self) -> int:
        """La position de l'état du bouton : ``1`` s'il est coché, ``0`` sinon.

        Par défaut : celle de l'état courant du bouton.
        """
        return self.indexFromValue(self.element().isChecked())

    @override
    @Slot(int)
    def setIndex(self, index: int) -> None:
        self.element().setChecked(self.valueFromIndex(index))

    @override
    def size(self) -> int:
        """Rend ``2`` : une position pour non coché, une pour coché."""
        return 2

    @override
    def valueFromIndex(self, index: int) -> bool:
        """Rend l'état coché de la position *index* : ``False`` pour ``0``, ``True`` sinon."""
        return bool(index)

    @override
    def indexFromValue(self, value: bool) -> int:
        """Rend la position de l'état *value* : ``1`` pour ``True``, ``0`` pour ``False``."""
        return int(value)

    @override
    def markerToolTips(self, markerCount: int) -> Sequence[str] | None:
        """Rend les infobulles « unchecked » et « checked », quel que soit *markerCount*."""
        return [self.tr("unchecked"), self.tr("checked")]


class QComboBoxDomainBinding(QDomainBinding[QComboBox]):
    """Le binding d'un `QComboBox` : une position par élément de la liste.

    La valeur d'une position est son index : la valeur par défaut se donne comme une position.
    L'infobulle d'un repère est le texte de l'élément où il mène, `QComboBox.itemText`, lu au
    survol. Un élément sans texte garde une infobulle générique : « go to first », « go to middle »
    ou « go to last ».
    """

    @override
    def index(self) -> int:
        """La position de l'élément courant, ``-1`` s'il n'y en a pas.

        Par défaut : celle de l'élément courant de la liste.
        """
        return self.element().currentIndex()

    @override
    @Slot(int)
    def setIndex(self, index: int) -> None:
        self.element().setCurrentIndex(index)

    @override
    def size(self) -> int:
        """Rend le nombre d'éléments de la liste."""
        return self.element().count()

    @override
    def markerToolTips(self, markerCount: int) -> Sequence[str] | None:
        """Rend des infobulles génériques : « go to first », « go to middle » et « go to last »."""
        return self._genericMarkerToolTips(markerCount)

    @override
    def markerToolTip(self, index: int, markerCount: int) -> str | None:
        """Rend le texte de l'élément où mène le repère *index*, ou à défaut l'infobulle générique."""
        position = self._markerIndex(index, markerCount)
        text = "" if position is None else self.element().itemText(position)
        return text or super().markerToolTip(index, markerCount)


class QListViewDomainBinding(QDomainBinding[QListView]):
    """Le binding d'une `QListView`, ou d'un `QListWidget` : une position par ligne.

    Le binding passe par le modèle de la vue, `QAbstractItemView.model`, commun aux deux classes.
    Sans modèle, le domaine est vide. La valeur d'une position est son index : la valeur par défaut
    se donne comme une position.

    L'infobulle d'un repère est le texte de la ligne où il mène, son rôle
    ``Qt.ItemDataRole.DisplayRole`` dans le modèle, lu au survol. Une ligne sans texte garde une
    infobulle générique : « go to first », « go to middle » ou « go to last ».

    Le binding ne couvre pas `QTableView` ni `QTreeView`. Un domaine à deux dimensions, ou
    hiérarchique, ne se ramène à une suite de positions que par un ordre arbitraire, sans doute
    trompeur.
    """

    @override
    def index(self) -> int:
        """La ligne de l'élément courant de la vue, ``-1`` s'il n'y en a pas.

        Par défaut : celle de l'élément courant de la vue.
        """
        return self.element().currentIndex().row()

    @override
    @Slot(int)
    def setIndex(self, index: int) -> None:
        # model() is actually Optional: the PySide6 stubs omit it, but
        # QAbstractItemView.model() does return None with no model assigned (verified
        # at runtime), hence this guard despite what pyright infers.
        model = self.element().model()
        if model is not None:  # pyright: ignore[reportUnnecessaryComparison]
            self.element().setCurrentIndex(model.index(index, 0))

    @override
    def size(self) -> int:
        """Rend le nombre de lignes du modèle de la vue, ``0`` sans modèle."""
        model = self.element().model()
        return model.rowCount() if model is not None else 0  # pyright: ignore[reportUnnecessaryComparison]

    @override
    def markerToolTips(self, markerCount: int) -> Sequence[str] | None:
        """Rend des infobulles génériques : « go to first », « go to middle » et « go to last »."""
        return self._genericMarkerToolTips(markerCount)

    @override
    def markerToolTip(self, index: int, markerCount: int) -> str | None:
        """Rend le texte de la ligne où mène le repère *index*, ou à défaut l'infobulle générique."""
        position = self._markerIndex(index, markerCount)
        model = self.element().model()
        data = None if position is None else model.index(position, 0).data(Qt.ItemDataRole.DisplayRole)
        text = "" if data is None else str(data)
        return text or super().markerToolTip(index, markerCount)


class QSpinBoxDomainBinding(QDomainBinding[QSpinBox, int]):
    """Le binding d'un `QSpinBox` : une position par entier de sa plage.

    La position *i* porte la valeur ``minimum() + i``, quel que soit le pas des flèches,
    `QSpinBox.singleStep`. La valeur par défaut se donne donc comme une valeur de la boîte
    numérique. L'infobulle d'un repère est la valeur où il mène, écrite comme l'écrit la boîte
    numérique, préfixe et suffixe compris.

    See Also:
        `QDoubleSpinBoxDomainBinding`, `QSliderDomainBinding`.
    """

    @override
    def index(self) -> int:
        """La position de la valeur de la boîte numérique : ``value() - minimum()``.

        Par défaut : celle de la valeur courante de la boîte numérique.
        """
        return self.indexFromValue(self.element().value())

    @override
    @Slot(int)
    def setIndex(self, index: int) -> None:
        self.element().setValue(self.valueFromIndex(index))

    @override
    def size(self) -> int:
        """Rend le nombre de positions : ``maximum() - minimum() + 1``."""
        return self.element().maximum() - self.element().minimum() + 1

    @override
    def valueFromIndex(self, index: int) -> int:
        """Rend la valeur de la boîte numérique à la position *index* : ``minimum() + index``."""
        return self.element().minimum() + index

    @override
    def indexFromValue(self, value: int) -> int:
        """Rend la position de la valeur *value* de la boîte numérique : ``value - minimum()``."""
        return value - self.element().minimum()

    @override
    def markerToolTip(self, index: int, markerCount: int) -> str | None:
        """Rend la valeur où mène le repère *index*, écrite par `QSpinBox.textFromValue`.

        Le préfixe et le suffixe de la boîte numérique l'encadrent, comme à l'affichage.
        """
        position = self._markerIndex(index, markerCount)
        if position is None:
            return None
        element = self.element()
        return element.prefix() + element.textFromValue(self.valueFromIndex(position)) + element.suffix()


class QDoubleSpinBoxDomainBinding(QDomainBinding[QDoubleSpinBox, float]):
    """Le binding d'un `QDoubleSpinBox`, dont il découpe la plage selon un pas.

    Un `QDoubleSpinBox` n'a pas de position entière : le binding découpe sa plage par un pas. Par
    défaut, c'est `QDoubleSpinBox.singleStep`, le pas des flèches. Ce n'est pas la précision
    affichée, `QDoubleSpinBox.decimals`, qui donnerait un domaine démesuré : 10 001 positions pour
    deux décimales sur la plage 0 à 100. Le paramètre *step* du constructeur fixe un autre pas, par
    exemple ``10 ** -spin.decimals()`` pour suivre la précision affichée.

    .. rubric:: Positions

    La position *i* porte la valeur ``minimum() + i * step``, sans dépasser
    `QDoubleSpinBox.maximum`. La dernière position est toujours le maximum. Si la plage n'est pas un
    multiple du pas, le dernier intervalle est plus court, comme avec les flèches de la boîte
    numérique : sur la plage 0 à 1, au pas de 0.3, les positions portent 0, 0.3, 0.6, 0.9 et 1.

    Une valeur entre deux positions appartient à la plus proche, et à la suivante quand elle est à
    mi-chemin. Les calculs se font sur l'écriture décimale des nombres, et non sur leur
    approximation binaire : au pas de 0.1, la valeur 0.25 est bien à mi-chemin. Sans pas
    utilisable, avec un `QDoubleSpinBox.singleStep` nul, le domaine est vide et aucun geste n'a
    d'effet.

    .. rubric:: Valeur par défaut

    La valeur par défaut se donne comme un réel. Le pas du domaine est en général plus grossier que
    la précision de la boîte numérique, si bien qu'une valeur par défaut peut tomber entre deux
    positions, comme 0.25 au pas de 0.1. `resetToDefault` restaure alors la valeur exacte.
    `defaultIndex` rend la position la plus proche.

    .. rubric:: Infobulles des repères

    L'infobulle d'un repère est la valeur où il mène, écrite comme l'écrit la boîte numérique : avec
    ses décimales, son préfixe et son suffixe, comme ``1.50 rad/s``. Elle est composée au survol, et
    suit donc un changement de plage, de pas ou de décimales.

    See Also:
        `QSpinBoxDomainBinding`.
    """

    def __init__(self, element: QDoubleSpinBox, *, step: float | None = None,
                 defaultValue: float | None = None, parent: QObject | None = None) -> None:
        """Construit le binding de la boîte numérique *element*.

        Args:
            element: La boîte numérique liée.
            step: Le pas du domaine, strictement positif, ou ``None`` pour suivre
                `QDoubleSpinBox.singleStep`.
            defaultValue: La valeur par défaut, un réel, ou ``None`` pour la laisser non définie.
            parent: L'objet parent.

        Raises:
            ValueError: Si *step* n'est pas un nombre fini strictement positif.
        """
        super().__init__(element, defaultValue=defaultValue, parent=parent)
        if step is not None and not (math.isfinite(step) and step > 0.0):
            raise ValueError("step must be a finite, strictly positive number")
        self.__step: float | None = step

    @override
    def index(self) -> int:
        """La position la plus proche de la valeur de la boîte numérique.

        Par défaut : celle de la valeur courante de la boîte numérique.
        """
        return self.indexFromValue(self.element().value())

    @override
    @Slot(int)
    def setIndex(self, index: int) -> None:
        if self.size() > 0:
            self.element().setValue(self.valueFromIndex(index))

    @override
    def size(self) -> int:
        """Rend le nombre de positions : les pas qu'il faut pour couvrir la plage, plus un.

        Le nombre de pas est arrondi à l'entier supérieur. Sans pas utilisable, le domaine est vide.
        """
        steps = self.__stepsTo(self.element().maximum())
        return 0 if steps is None else int(steps.to_integral_value(rounding=ROUND_CEILING)) + 1

    @override
    def valueFromIndex(self, index: int) -> float:
        """Rend la valeur de la position *index* : ``minimum() + index * step``, sans dépasser le maximum.

        Sans pas utilisable, c'est le minimum.
        """
        element = self.element()
        step = self.__usableStep()
        if step is None:
            return element.minimum()
        return min(float(_decimalOf(element.minimum()) + index * step), element.maximum())

    @override
    def indexFromValue(self, value: float) -> int:
        """Rend la position la plus proche de *value*, bornée au domaine.

        À mi-chemin entre deux positions, c'est la suivante. Une valeur ``nan`` donne la position ``0``.
        """
        if math.isnan(value):
            return 0
        if value >= self.element().maximum():
            return max(0, self.size() - 1)
        if value <= self.element().minimum():
            return 0
        steps = self.__stepsTo(value)
        return 0 if steps is None else int(steps.to_integral_value(rounding=ROUND_HALF_UP))

    @override
    @Slot()
    def resetToDefault(self) -> None:
        """Donne à la boîte numérique sa valeur par défaut exacte, même entre deux positions.

        La boîte numérique l'arrondit à sa précision et la borne à sa plage, par
        `QDoubleSpinBox.setValue`. Sans effet sur un domaine vide.
        """
        if self.size() > 0:
            self.element().setValue(self.defaultValue())

    @override
    def markerToolTip(self, index: int, markerCount: int) -> str | None:
        """Rend la valeur où mène le repère *index*, écrite par `QDoubleSpinBox.textFromValue`.

        Le préfixe et le suffixe de la boîte numérique l'encadrent, comme à l'affichage. Sans pas
        utilisable, le domaine est vide, et l'infobulle reste le pourcentage du repère.
        """
        position = self._markerIndex(index, markerCount)
        if position is None:
            return None
        element = self.element()
        return element.prefix() + element.textFromValue(self.valueFromIndex(position)) + element.suffix()

    def __usableStep(self) -> Decimal | None:
        """Le pas du domaine, ou None s'il ne permet pas de discrétiser la plage."""
        step = self.__step if self.__step is not None else self.element().singleStep()
        return _decimalOf(step) if math.isfinite(step) and step > 0.0 else None

    def __stepsTo(self, value: float) -> Decimal | None:
        """La distance du minimum à `value`, en pas ; None sans pas utilisable."""
        step = self.__usableStep()
        return None if step is None else (_decimalOf(value) - _decimalOf(self.element().minimum())) / step


class _QCurrentIndexElement(Protocol):
    """La forme qu'attend `QCurrentIndexDomainBinding` : ``currentIndex``, ``setCurrentIndex``, ``count``.

    `QTabBar`, `QTabWidget` et `QToolBox` la partagent, sans ancêtre commun dans Qt au-delà de
    `QWidget`.
    """

    def currentIndex(self) -> int: ...
    def setCurrentIndex(self, index: int, /) -> None: ...
    def count(self) -> int: ...


class QCurrentIndexDomainBinding[T: _QCurrentIndexElement](QDomainBinding[T]):
    """Le binding d'un élément à page courante : `QTabBar`, `QTabWidget` ou `QToolBox`.

    Ces classes n'ont pas d'ancêtre commun dans Qt au-delà de `QWidget`, mais partagent trois
    fonctions : ``currentIndex()``, ``setCurrentIndex()`` et ``count()``. Le binding accepte tout
    élément qui les offre. Le domaine compte une position par page. La valeur d'une position est son
    index : la valeur par défaut se donne comme une position.

    L'infobulle d'un repère est le titre de la page où il mène, lu au survol : `QTabBar.tabText`
    et `QTabWidget.tabText`, ou `QToolBox.itemText`. Une page sans titre, ou un élément qui n'offre
    aucune de ces deux fonctions, garde une infobulle générique : « go to first », « go to middle »
    ou « go to last ».
    """

    @override
    def index(self) -> int:
        """La position de la page courante.

        Par défaut : celle de la page courante de l'élément.
        """
        return self.element().currentIndex()

    @override
    @Slot(int)
    def setIndex(self, index: int) -> None:
        self.element().setCurrentIndex(index)

    @override
    def size(self) -> int:
        """Rend le nombre de pages de l'élément, que donne ``count()``."""
        return self.element().count()

    @override
    def markerToolTips(self, markerCount: int) -> Sequence[str] | None:
        """Rend des infobulles génériques : « go to first », « go to middle » et « go to last »."""
        return self._genericMarkerToolTips(markerCount)

    @override
    def markerToolTip(self, index: int, markerCount: int) -> str | None:
        """Rend le titre de la page où mène le repère *index*, ou à défaut l'infobulle générique."""
        position = self._markerIndex(index, markerCount)
        element = self.element()
        text = ""
        if position is not None:
            if isinstance(element, _QTabTextElement):
                text = element.tabText(position)
            elif isinstance(element, _QItemTextElement):
                text = element.itemText(position)
        return text or super().markerToolTip(index, markerCount)


class QButtonGroupDomainBinding(QDomainBinding[QButtonGroup]):
    """Le binding d'un `QButtonGroup` : un choix exclusif entre plusieurs boutons.

    `QButtonDomainBinding` relie un seul bouton, à deux positions. Ce binding-ci compte une position
    par bouton du groupe : la position d'un bouton est son rang dans `QButtonGroup.buttons`, soit
    l'ordre d'ajout au groupe. Ce n'est pas son identifiant, `QButtonGroup.id`, qui vaut souvent
    ``-1`` ou que l'appelant choisit librement : il donnerait un ordre de parcours peu fiable.

    Sans bouton coché, `index` rend ``-1``, comme `QComboBox.currentIndex` sans élément courant : une
    animation part alors du premier bouton. `setIndex` ignore une position hors du domaine. La
    valeur d'une position est son index : la valeur par défaut se donne comme une position.
    """

    @override
    def index(self) -> int:
        """Le rang du bouton coché dans le groupe, ``-1`` sans bouton coché.

        Par défaut : celui du bouton coché.
        """
        checked = self.element().checkedButton()
        return self.element().buttons().index(checked) if checked is not None else -1

    @override
    @Slot(int)
    def setIndex(self, index: int) -> None:
        buttons = self.element().buttons()
        if 0 <= index < len(buttons):
            buttons[index].setChecked(True)

    @override
    def size(self) -> int:
        """Rend le nombre de boutons du groupe."""
        return len(self.element().buttons())






type _QGlyphFn = Callable[[QPainter, QRectF, "_QMetrics", "_QInk"], None]
class _Part(Enum):
    """Tranches du widget qui ne sont ni un repère ni une `Action`."""

    CollapseToggle = auto()


type _QTarget = int | QDomainExplorerBox.Action | _Part  # int = marker index


def _withAlpha(color: QColor, alpha: float) -> QColor:
    c = QColor(color)
    c.setAlphaF(c.alphaF() * alpha)
    return c


# ----------------------------------------------------------------- glyphs
#
# Each glyph has two renderings: a character of the icon font that the
# windows11 style uses for its own arrows (so that the chevrons match those of
# a neighbouring QSpinBox), or an equivalent QPainter stroke drawing with any
# other style. The wrap loop has no font equivalent and is always drawn.

_FluentStyle: Final[str] = "windows11"
_FluentFamily: Final[str] = "Segoe Fluent Icons"
_ChevronChars: Final[dict[tuple[int, int], str]] = {
    (0, -1): "", (0, 1): "", (-1, 0): "", (1, 0): "",
}
_ShuffleChar: Final[str] = ""
_SwitchChar: Final[str] = ""
_PauseChar: Final[str] = ""


@dataclass(frozen=True, slots=True)
class _QInk:
    """Couleurs et mode de rendu d'un glyphe."""

    color: QColor
    secondary: QColor     # attenuated stroke (return line of the wrap loop)
    iconFont: str | None  # icon font family, or None for the QPainter rendering


@functools.cache
def _isFontInstalled(family: str) -> bool:
    return family in QFontDatabase.families()


def _iconFontFor(style: QStyle) -> str | None:
    """Police d'icônes à utiliser avec ce style, ou None pour le rendu QPainter."""
    if style.name().lower() != _FluentStyle or not _isFontInstalled(_FluentFamily):
        return None
    return _FluentFamily


def _drawChar(p: QPainter, center: QPointF, char: str, color: QColor, family: str, px: float) -> None:
    font = QFont(family)
    font.setPixelSize(max(1, round(px)))
    p.setFont(font)
    p.setPen(color)
    p.drawText(QRectF(center.x() - px, center.y() - px, 2.0 * px, 2.0 * px),
               Qt.AlignmentFlag.AlignCenter, char)


def _strokePen(color: QColor, width: float, join: Qt.PenJoinStyle = Qt.PenJoinStyle.RoundJoin) -> QPen:
    pen = QPen(color, width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap if join is Qt.PenJoinStyle.RoundJoin else Qt.PenCapStyle.FlatCap)
    pen.setJoinStyle(join)
    return pen


def _line(p: QPainter, color: QColor, width: float, a: QPointF, b: QPointF) -> None:
    p.setPen(_strokePen(color, width))
    p.drawLine(a, b)


def _strokeChevron(p: QPainter, tip: QPointF, dx: float, dy: float, depth: float, half: float,
                   color: QColor, width: float) -> None:
    """Chevron ouvert tracé, pointe `tip` orientée selon le vecteur unitaire (dx, dy)."""
    bx, by = tip.x() - dx * depth, tip.y() - dy * depth
    px, py = -dy * half, dx * half
    path = QPainterPath(QPointF(bx + px, by + py))
    path.lineTo(tip)
    path.lineTo(QPointF(bx - px, by - py))
    p.setPen(_strokePen(color, width))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(path)


def _chevron(p: QPainter, center: QPointF, dx: int, dy: int, m: _QMetrics, ink: _QInk) -> None:
    """Chevron de taille canonique, centré sur `center`, orienté selon (dx, dy)."""
    if ink.iconFont is not None:
        _drawChar(p, center, _ChevronChars[(dx, dy)], ink.color, ink.iconFont, m.chevronPx())
        return
    depth = m.chevronDepth()
    tip = QPointF(center.x() + dx * depth / 2.0, center.y() + dy * depth / 2.0)
    _strokeChevron(p, tip, dx, dy, depth, m.chevronHalf(), ink.color, m.pen)


def _drawConvergence(p: QPainter, c: QPointF, ux: int, uy: int, m: _QMetrics, ink: _QInk,
                     before: bool = True, after: bool = True) -> None:
    """Dessine deux chevrons qui convergent, le long de (ux, uy), vers une barre perpendiculaire.

    C'est le motif commun au reset (˅—˄) et au repère (›|‹). *before* et *after* tracent le chevron
    du côté négatif et du côté positif de la barre.
    """
    bar, offset = m.barHalf(), m.chevronOffset()
    _line(p, ink.color, m.pen, QPointF(c.x() + uy * bar, c.y() - ux * bar),
          QPointF(c.x() - uy * bar, c.y() + ux * bar))
    if before:
        _chevron(p, QPointF(c.x() - ux * offset, c.y() - uy * offset), ux, uy, m, ink)
    if after:
        _chevron(p, QPointF(c.x() + ux * offset, c.y() + uy * offset), -ux, -uy, m, ink)


def _drawMarker(p: QPainter, c: QPointF, m: _QMetrics, ink: _QInk, first: bool, last: bool) -> None:
    """›|‹ sur l'axe. Aux extrémités, un seul chevron, tourné vers la butée."""
    _drawConvergence(p, c, 1, 0, m, ink, before=not first, after=not last)


def _drawReset(p: QPainter, rect: QRectF, m: _QMetrics, ink: _QInk) -> None:
    """˅—˄ : converger vers la valeur par défaut."""
    _drawConvergence(p, rect.center(), 0, 1, m, ink)


def _drawRandomize(p: QPainter, rect: QRectF, m: _QMetrics, ink: _QInk) -> None:
    """Deux trajectoires croisées (lecture aléatoire)."""
    c = rect.center()
    if ink.iconFont is not None:
        _drawChar(p, c, _ShuffleChar, ink.color, ink.iconFont, m.iconPx())
        return
    s = m.iconHalf()
    for sign in (1, -1):
        a = QPointF(c.x() - s, c.y() + sign * s * 0.7)
        tip = QPointF(c.x() + s, c.y() - sign * s * 0.7)
        _line(p, ink.color, m.pen, a, tip)
        vx, vy = tip.x() - a.x(), tip.y() - a.y()
        norm = math.hypot(vx, vy)
        _strokeChevron(p, tip, vx / norm, vy / norm, m.chevronDepth(), m.chevronHalf() * 0.8, ink.color, m.pen)


def _drawBounce(p: QPainter, rect: QRectF, m: _QMetrics, ink: _QInk) -> None:
    """⇄ : aller vers la droite, revenir vers la gauche."""
    c = rect.center()
    if ink.iconFont is not None:
        _drawChar(p, c, _SwitchChar, ink.color, ink.iconFont, m.iconPx())
        return
    s, dy = m.iconHalf(), m.iconHalf() * 0.45
    for y, direction in ((c.y() - dy, 1), (c.y() + dy, -1)):
        _line(p, ink.color, m.pen, QPointF(c.x() - s, y), QPointF(c.x() + s, y))
        _strokeChevron(p, QPointF(c.x() + direction * s, y), direction, 0, m.chevronDepth(),
                       m.chevronHalf() * 0.8, ink.color, m.pen)


def _drawWrap(p: QPainter, rect: QRectF, m: _QMetrics, ink: _QInk) -> None:
    """Boucle en équerre : → en haut, retour atténué par le bas, qui ne remonte qu'à gauche."""
    c, s = rect.center(), m.iconHalf()
    top, bottom = c.y() - s * 0.45, c.y() + s * 0.75
    _line(p, ink.color, m.pen, QPointF(c.x() - s, top), QPointF(c.x() + s, top))
    _strokeChevron(p, QPointF(c.x() + s, top), 1, 0, s * 0.55, s * 0.5, ink.color, m.pen)
    back = QPainterPath(QPointF(c.x() + s, bottom))
    back.lineTo(c.x() - s, bottom)
    back.lineTo(c.x() - s, top + m.pen / 2.0)
    p.setPen(_strokePen(ink.secondary, m.pen, Qt.PenJoinStyle.MiterJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(back)


def _drawPause(p: QPainter, rect: QRectF, m: _QMetrics, ink: _QInk) -> None:
    """⏸ : affiché par le bouton de l'animation en cours, qu'un clic arrête."""
    c = rect.center()
    if ink.iconFont is not None:
        _drawChar(p, c, _PauseChar, ink.color, ink.iconFont, m.pausePx())
        return
    s = m.iconHalf()
    width, gap = s * 0.55, s * 0.45
    p.setPen(_strokePen(ink.color, m.pen))
    p.setBrush(Qt.BrushStyle.NoBrush)
    for x in (c.x() - gap - width, c.x() + gap):
        p.drawRoundedRect(QRectF(x, c.y() - s * 0.85, width, s * 1.7), m.pen, m.pen)


QDomainExplorerBox._ActionGlyphs = {  # pyright: ignore[reportPrivateUsage]
    QDomainExplorerBox.Action.ResetToDefault: _drawReset,
    QDomainExplorerBox.Action.Randomize: _drawRandomize,
    QDomainExplorerBox.Action.AnimWrap: _drawWrap,
    QDomainExplorerBox.Action.AnimBounce: _drawBounce,
}


# -----------------------------------------------------------------------------
#     internal utilities (pure geometry: panel, n-marker axis, buttons)
# -----------------------------------------------------------------------------
#
# Placed here, at the end of the file, and not as inner classes of QDomainExplorerBox:
# `_QStripGeometry.build()` builds `_QMetrics`/`_QCell`, and `QDomainExplorerBox`
# builds `_QMetrics`/`_QStripGeometry`. A class used from SEVERAL different
# classes is simpler to reference at module level. `_AnimationEngine` above is
# the opposite case: it belongs to `QDomainExplorerBox` alone and is therefore
# nested inside it. A double underscore (`__Metrics`) would have triggered Python's
# name-mangling here (any `__spam` identifier written literally in ONE class
# body is rewritten to `_ThatClass__spam`, including a bare reference to a
# module-level name) on its very first bare use (`_QMetrics.forHeight(...)`) from
# `QDomainExplorerBox`'s or `_QStripGeometry`'s own methods. Hence a single
# underscore.


@dataclass(frozen=True, slots=True)
class _QMetrics:
    """Dimensions dérivées de la hauteur du widget.

    Les glyphes sont dessinés pour `ReferenceHeight`, la hauteur d'un bouton
    du style windows11 à la police par défaut ; `scale` est le rapport entre
    la hauteur réelle et celle-ci.
    """

    ReferenceHeight: ClassVar[float] = 26.0

    height: float
    padding: float
    scale: float
    pen: float    # stroke thickness

    @staticmethod
    def forHeight(height: float) -> _QMetrics:
        scale = height / _QMetrics.ReferenceHeight
        return _QMetrics(
            height=height,
            padding=max(2.0, round(height * 0.12)),
            scale=scale,
            pen=max(1.0, round(scale * 2.0) / 2.0),
        )

    def chevronPx(self) -> float:
        """Taille de police d'un chevron, celle des flèches d'un spin box."""
        return 8.0 * self.scale

    def iconPx(self) -> float:
        return 11.0 * self.scale

    def pausePx(self) -> float:
        return 10.0 * self.scale

    def chevronDepth(self) -> float:
        return 2.0 * self.scale

    def chevronHalf(self) -> float:
        return 2.8 * self.scale

    def chevronOffset(self) -> float:
        """Distance entre la barre du motif ˅—˄ / ›|‹ et le centre de chaque chevron."""
        return 4.0 * self.scale

    def barHalf(self) -> float:
        return 4.5 * self.scale

    def iconHalf(self) -> float:
        return 4.5 * self.scale

    def cursorHalf(self) -> float:
        return 6.0 * self.scale

    def highlightHalfHeight(self) -> float:
        return 9.0 * self.scale

    def cornerRadius(self) -> float:
        return 3.0 * self.scale

    def toggleWidth(self) -> float:
        """Largeur du bouton de repliement : son indicateur et une marge."""
        return 14.0 * self.scale

    def toggleIndicatorSize(self) -> float:
        return 10.0 * self.scale

    def activityDotRadius(self) -> float:
        return 1.5 * self.scale

    def markerMotifWidth(self) -> float:
        """Largeur du motif ›|‹ d'un repère, zone rehaussée comprise."""
        return 16.0 * self.scale

    def scaledWidth(self, width: int) -> int:
        """Largeur donnée à la hauteur standard, agrandie avec le widget, jamais réduite."""
        return math.ceil(width * max(1.0, self.scale))

    def defaultButtonWidth(self) -> int:
        return self.scaledWidth(QDomainExplorerBox.DefaultButtonWidth)

    def minimumGlyphWidth(self) -> float:
        """Rend la largeur minimale d'un élément, repère ou bouton, où son glyphe reste net et cliquable.

        C'est le minimum commun de `QDomainExplorerBox.buttonWidth` et de
        `QDomainExplorerBox.markerWidth` : toute largeur demandée plus petite y est ramenée. Il couvre le
        motif ›|‹ d'un repère (`markerMotifWidth`).
        """
        return max(float(self.scaledWidth(QDomainExplorerBox.MinimumButtonWidth)), self.markerMotifWidth())

    def minimumWidth(self, markerCount: int, buttonCount: int, buttonWidth: float, markerWidth: float) -> float:
        return 2.0 * self.padding + 1.0 + markerCount * markerWidth + buttonCount * buttonWidth

    def axisEndMargin(self) -> float:
        """Rend l'espace entre un repère d'extrémité et le bord de la zone de l'axe.

        C'est la moitié du motif ›|‹ : sa zone rehaussée ne déborde pas sur le bouton voisin.
        """
        return self.markerMotifWidth() / 2.0


@dataclass(frozen=True, slots=True)
class _QCell:
    """Tranche cliquable : un repère de l'axe ou un bouton."""

    target: Hashable
    rect: QRectF  # slice within the content area (glyph, focus)
    band: QRectF  # full-height slice, extended to the edges (background, hit-test)

    def centerX(self) -> float:
        return self.rect.center().x()


@dataclass(frozen=True, slots=True)
class _QStripGeometry:
    frame: QRectF
    content: QRectF
    metrics: _QMetrics
    axisY: float
    axisLeft: float   # center of the first marker
    axisRight: float  # center of the last marker
    markers: tuple[_QCell, ...]  # all markers, hidden ones included (fixed width w / n)
    leading: tuple[_QCell, ...]  # visible buttons left of the axis
    trailing: tuple[_QCell, ...]  # visible buttons right of the axis
    toggle: _QCell | None  # collapse button, if any
    collapsed: bool  # only the collapse button is laid out

    @classmethod
    def build(cls, rect: QRectF, markerCount: int, leadingKeys: Sequence[Hashable],
              trailingKeys: Sequence[Hashable], buttonWidth: float,
              toggleSide: QDomainExplorerBox.CollapseButtonPosition | None = None,
              collapsed: bool = False) -> _QStripGeometry:
        m = _QMetrics.forHeight(rect.height())
        frame = rect.adjusted(0.5, 0.5, -0.5, -0.5)
        content = frame.adjusted(m.padding, m.padding, -m.padding, -m.padding)
        top, h = content.top(), content.height()
        axisY = content.center().y()

        # The collapse button takes its width off one side of the content; the
        # rest of the layout ignores it, its edges (`bodyLeft`, `bodyRight`)
        # standing in for those of the frame.
        toggle: _QCell | None = None
        bodyLeft, bodyRight = frame.left(), frame.right()
        if toggleSide is not None:
            width = m.toggleWidth()
            if toggleSide is QDomainExplorerBox.CollapseButtonPosition.Left:
                r = QRectF(content.left(), top, width, h)
                bodyLeft = r.right()
                toggle = _QCell(_Part.CollapseToggle, r, QRectF(frame.left(), frame.top(), bodyLeft - frame.left(), frame.height()))
                content = content.adjusted(width, 0.0, 0.0, 0.0)
            else:
                r = QRectF(content.right() - width, top, width, h)
                bodyRight = r.left()
                toggle = _QCell(_Part.CollapseToggle, r, QRectF(bodyRight, frame.top(), frame.right() - bodyRight, frame.height()))
                content = content.adjusted(0.0, 0.0, -width, 0.0)
        if collapsed and toggle is not None:
            # A layout may give more width than sizeHint(): the panel shrinks to
            # the button, against its side, and the remaining width stays inert.
            width = 2.0 * m.padding + m.toggleWidth()
            left = frame.left() if toggleSide is QDomainExplorerBox.CollapseButtonPosition.Left else frame.right() - width
            frame = QRectF(left, frame.top(), width, frame.height())
            r = QRectF(left + m.padding, top, m.toggleWidth(), h)
            toggle = _QCell(_Part.CollapseToggle, r, frame)
            return cls(frame=frame, content=r, metrics=m, axisY=axisY, axisLeft=0.0, axisRight=0.0,
                       markers=(), leading=(), trailing=(), toggle=toggle, collapsed=True)

        nl, nt = len(leadingKeys), len(trailingKeys)
        axisRegionLeft = content.left() + nl * buttonWidth
        axisRegionRight = content.right() - nt * buttonWidth
        leftBoundary = axisRegionLeft if nl else bodyLeft
        rightBoundary = axisRegionRight if nt else bodyRight

        # Markers are POINTS regularly spaced along the axis. Both end stops touch
        # the edges of the axis region (save for `axisEndMargin()`). Centering them
        # in a full-width slice, like the inner markers, would leave a
        # disproportionate gap outside.
        endMargin = min(m.axisEndMargin(), (axisRegionRight - axisRegionLeft) / (2.0 * markerCount))
        axisLeft = axisRegionLeft + endMargin
        axisRight = axisRegionRight - endMargin
        step = (axisRight - axisLeft) / (markerCount - 1)  # spacing between two markers
        half = step / 2.0

        markers: list[_QCell] = []
        for i in range(markerCount):
            cx = axisLeft + i * step
            r = QRectF(cx - half, top, step, h)
            x0 = leftBoundary if i == 0 else r.left()
            x1 = rightBoundary if i == markerCount - 1 else r.right()
            markers.append(_QCell(i, r, QRectF(x0, frame.top(), x1 - x0, frame.height())))

        def buttonCells(keys: Sequence[Hashable], left: float, x0First: float, x1Last: float) -> tuple[_QCell, ...]:
            cells: list[_QCell] = []
            for j, key in enumerate(keys):
                r = QRectF(left + j * buttonWidth, top, buttonWidth, h)
                x0 = x0First if j == 0 else r.left()
                x1 = x1Last if j == len(keys) - 1 else r.right()
                cells.append(_QCell(key, r, QRectF(x0, frame.top(), x1 - x0, frame.height())))
            return tuple(cells)

        leading = buttonCells(leadingKeys, content.left(), bodyLeft, leftBoundary)
        trailing = buttonCells(trailingKeys, content.right() - nt * buttonWidth, rightBoundary, bodyRight)

        return cls(
            frame=frame,
            content=content,
            metrics=m,
            axisY=axisY,
            axisLeft=axisLeft,
            axisRight=axisRight,
            markers=tuple(markers),
            leading=leading,
            trailing=trailing,
            toggle=toggle,
            collapsed=False,
        )

    @property
    def buttons(self) -> tuple[_QCell, ...]:
        """Boutons visibles, de gauche à droite."""
        return self.leading + self.trailing

    def positionX(self, t: float) -> float:
        """Abscisse d'une position normalisée [0, 1] sur l'axe."""
        return self.axisLeft + t * (self.axisRight - self.axisLeft)

    def cells(self) -> tuple[_QCell, ...]:
        """Toutes les tranches, de gauche à droite."""
        body = self.leading + self.markers + self.trailing
        if self.toggle is None:
            return body
        return (self.toggle,) + body if self.toggle.band.left() <= self.frame.left() else body + (self.toggle,)

    def cellUnder(self, x: float) -> _QCell | None:
        """Tranche sous l'abscisse `x`, ou None hors du panneau (widget replié)."""
        cell = self.cellAt(x)
        return cell if self.frame.left() <= x <= self.frame.right() else None

    def cellAt(self, x: float) -> _QCell:
        cells = self.cells()
        for cell in cells:
            if cell.band.left() <= x < cell.band.right():
                return cell
        return cells[0] if x < self.frame.center().x() else cells[-1]

    def cellOf(self, target: Hashable) -> _QCell | None:
        return next((c for c in self.cells() if c.target == target), None)


def _decimalOf(x: float) -> Decimal:
    """Le nombre décimal qu'écrit `x` : 0.1 donne exactement 1/10, pas son approximation binaire."""
    return Decimal(repr(x))


@runtime_checkable
class _QTabTextElement(Protocol):
    """Un élément à pages titrées par ``tabText`` : `QTabBar`, `QTabWidget`."""

    def tabText(self, index: int, /) -> str: ...


@runtime_checkable
class _QItemTextElement(Protocol):
    """Un élément à pages titrées par ``itemText`` : `QToolBox`."""

    def itemText(self, index: int, /) -> str: ...
