"""Vue de base d'une simulation : un widget qui dessine l'état du dernier instantané reçu.

`QSimulationView` réunit ce que toute vue d'un `QSimulationEngine` répète :
garder le dernier instantané, demander un dessin, mesurer ce dessin et
l'annoncer au panneau de commande. Une classe dérivée n'écrit que le dessin
de l'état.

Dépendances locales : la base abstraite d'edustem
(`edustem.pyside6.widgets.q_abstract_widget`), qui rend le dessin
obligatoire, et le contrat (`simulation_contract`, pour `Snapshot`).
"""

from __future__ import annotations

import time
from abc import abstractmethod
from typing import Any, Final, override

from PySide6.QtCore import QRectF, QSize, Signal, Slot
from PySide6.QtGui import QImage, QPainter, QPaintEvent, QTransform
from PySide6.QtWidgets import QWidget

from ..core.simulation_contract import Snapshot
from ...widgets.q_abstract_widget import QAbstractWidget


class QSimulationView[S](QAbstractWidget):
    """Base abstraite d'une vue qui dessine l'état du dernier instantané reçu.

    Une vue de simulation reçoit les instantanés du moteur et dessine le
    dernier, jamais la simulation : elle ne la lit pas, car la simulation vit
    dans le fil du moteur. `QSimulationView` fait tout ce travail, sauf le
    dessin de l'état lui-même : une classe dérivée fournit `paintState`, et
    rien d'autre n'est obligatoire. Le paramètre ``S`` est le type de l'état
    que la vue dessine.

    .. rubric:: Écrire une vue

    La classe dérivée passe le type de son état au constructeur de la base,
    puis dessine cet état dans `paintState`. Le peintre est déjà ouvert sur
    le widget, et se ferme après l'appel. Ici, une vue dessine l'aiguille
    d'une horloge, en unités du cadran, de rayon 1 ; `_fitInView` règle le
    peintre pour que le cadran tienne dans le widget : ::

        class QClockFaceView(QSimulationView[ClockHandState]):
            def __init__(self, parent: QWidget | None = None) -> None:
                super().__init__(ClockHandState, parent)

            @override
            def paintState(self, painter: QPainter, state: ClockHandState) -> None:
                self._fitInView(painter, QRectF(-1.25, -1.25, 2.5, 2.5), yUp=False)
                painter.rotate(state.angle)
                painter.drawLine(QLineF(0.0, 0.0, 0.0, -1.0))

    La vue se branche alors sur le moteur et sur le panneau de commande : ::

        engine.snapshotReady.connect(view.showSnapshot)
        panel.setView(view)

    .. rubric:: Les instantanés

    `showSnapshot` garde l'instantané, puis demande un dessin par
    `~QWidget.update`. Qt fusionne les demandes rapprochées : des
    instantanés reçus avant le dessin ne donnent qu'un dessin, celui du
    dernier. Des instantanés plus espacés donnent chacun un dessin, même
    plus souvent que l'écran ne se rafraîchit : Qt n'attend pas l'écran
    pour dessiner un widget. `snapshot` rend l'instantané gardé, par
    exemple pour lire le temps simulé.

    La vue ne garde que les instantanés dont l'état est une instance du
    type passé au constructeur, classes dérivées comprises. Elle ignore les
    autres, et garde alors le précédent. Un paramètre générique n'existe
    pas à l'exécution : c'est pourquoi le type passe aussi par le
    constructeur.

    .. rubric:: Le dessin et sa mesure

    `paintEvent` ouvre un `QPainter` sur le widget, appelle `paintState`
    avec l'état du dernier instantané, puis ferme le peintre, même si le
    dessin lève une exception. Il mesure la durée de tout ce travail et
    l'émet par `framePainted`. Le panneau de commande en tire les images
    par seconde et la part du dessin dans la charge du fil de l'interface.
    `paintEvent` n'est pas à redéfinir : le dessin propre à la vue va dans
    `paintState`.

    Avant le premier instantané, `paintState` n'est pas appelée : seul le
    fond du widget paraît. Ce fond est celui que Qt dessine, selon
    `~QWidget.autoFillBackground` et le rôle `QPalette.ColorRole.Window`
    de la palette. Une vue au fond uni le règle ainsi, plutôt que de le
    peindre dans `paintState` : ::

        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#10141c"))
        self.setPalette(palette)
        self.setAutoFillBackground(True)

    `framePainted` est émis à chaque dessin, avec ou sans instantané.

    .. rubric:: L'image de la vue

    `renderImage` dessine la vue dans une image de la taille demandée, par
    le même `paintState`, sans passer par l'écran. Elle réussit quel que
    soit l'état d'affichage : une vue jamais affichée, ou dans un onglet
    jamais visité, n'a pas encore été mise en page, et `QWidget.grab` y
    rendrait une image nulle ou de taille provisoire. Une application qui
    exporte la vue choisit la taille de l'image, la même sur tout écran : ::

        image = view.renderImage(QSize(800, 600))

    Le premier instantané arrive seul : le moteur le livre au tour de
    boucle d'événements qui suit sa construction. Une vue jamais lancée
    dessine donc l'état initial.

    .. rubric:: Des unités de la simulation aux pixels

    Une simulation compte en unités réelles, en mètres par exemple ; le
    peintre, en pixels, l'axe y vers le bas. `_fitInView` règle le peintre
    d'après une boîte de la simulation, comme `QGraphicsView.fitInView` avec
    `Qt.AspectRatioMode.KeepAspectRatio` : la boîte entière se centre dans
    le widget, sans distorsion, l'axe y vers le haut. `paintState` dessine
    ensuite en unités de la simulation. L'échelle rendue, en pixels par
    unité, convertit les tailles qui restent en pixels, comme le rayon d'un
    point : ::

        @override
        def paintState(self, painter: QPainter, state: BallsState) -> None:
            scale = self._fitInView(painter, QRectF(0.0, 0.0, 4.0, 3.0), margin=8.0)
            for x, y in zip(state.x, state.y):
                painter.drawEllipse(QPointF(x, y), 5.0 / scale, 5.0 / scale)

    Un stylo cosmétique (`QPen.setCosmetic`) garde lui aussi sa largeur en
    pixels, quelle que soit l'échelle.

    .. rubric:: Les autres vues

    La base convient à un widget qui dessine lui-même avec un `QPainter`.
    Une vue d'une autre nature, une `QGraphicsView` ou un graphique de
    PyQtGraph, reste branchée à la main : un slot qui reçoit les
    instantanés de `QSimulationEngine.snapshotReady`, et un signal de
    durée relié à `QSimulationControlPanel.countFrame`.

    See Also:
        `QSimulationEngine`, `QSimulationControlPanel`, `Snapshot`, `QAbstractWidget`.
    """

    framePainted = Signal(float, arguments=["seconds"])
    """Émis après chaque image dessinée.

    Args:
        seconds: La durée du dessin de l'image, en secondes.
    """

    def __init__(self, stateType: type[S], parent: QWidget | None = None) -> None:
        """Construit une vue vide.

        La vue attend un premier instantané dont l'état est un *stateType*.

        Args:
            stateType: Le type de l'état que la vue dessine.
            parent: Le widget parent.
        """
        super().__init__(parent)
        self.__stateType: type[S] = stateType
        self.__snapshot: Snapshot[S] | None = None

    # ====== API instantanés ======

    def snapshot(self) -> Snapshot[S] | None:
        """Le dernier instantané gardé, ou ``None`` avant le premier."""
        return self.__snapshot

    @Slot(Snapshot)
    def showSnapshot(self, snapshot: Snapshot[Any]) -> None:
        """Garde *snapshot* et demande un dessin, si son état est du type de la vue.

        Un instantané dont l'état n'est pas une instance du type passé au
        constructeur est ignoré : la vue garde le précédent.

        Args:
            snapshot: L'instantané livré par le moteur.
        """
        if isinstance(snapshot.state, self.__stateType):
            self.__snapshot = snapshot
            # update() only schedules a paintEvent(): a slot never paints by itself.
            self.update()

    # ====== API dessin ======

    @abstractmethod
    def paintState(self, painter: QPainter, state: S) -> None:
        """Dessine l'état *state* avec *painter*, déjà ouvert sur le widget.

        Seule méthode à fournir. Elle n'est appelée qu'avec l'état du
        dernier instantané gardé, jamais sans instantané. Le peintre se
        ferme après l'appel : ses transformations ne durent que le temps
        d'un dessin.

        Args:
            painter: Le peintre, ouvert sur le widget.
            state: L'état du dernier instantané gardé.
        """

    # ====== API image ======

    def renderImage(self, size: QSize | None = None) -> QImage:
        """Rend le dessin de la vue dans une image de taille *size*, sans passer par l'écran.

        L'image, au rapport de pixels 1, prend d'abord la couleur du fond de
        la vue, celle du rôle `~QWidget.backgroundRole` de la palette. Puis
        `paintState` y dessine l'état du dernier instantané, s'il y en a un.
        Pendant ce dessin, la vue prend la taille de l'image, puis reprend la
        sienne : `paintState` met en page pour la largeur et la hauteur de
        l'image. `framePainted` n'est pas émis. Ne se redéfinit pas : le
        dessin propre à la vue va dans `paintState`.

        Args:
            size: La taille de l'image, en pixels ; ``None`` pour celle du
                widget, ou sa `~QWidget.sizeHint` s'il n'a pas encore de
                taille, ou 640 × 480 si aucune n'est valide.

        Returns:
            Une image qui montre le fond, puis l'état du dernier instantané.

        Raises:
            ValueError: *size* est vide.
        """
        if size is not None and size.isEmpty():
            raise ValueError(f"renderImage needs a size that is not empty, not {size.width()} x {size.height()}")
        target = size if size is not None else self.__defaultImageSize()
        image = QImage(target, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(self.palette().color(self.backgroundRole()))
        if self.__snapshot is None:
            return image
        # paintState lays out for the size of the widget: the view takes the size of the image while it draws.
        previous = self.size()
        self.resize(target)
        try:
            with QPainter(image) as painter:
                self.paintState(painter, self.__snapshot.state)
        finally:
            self.resize(previous)
        return image

    # ====== événements ======

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        """Dessine l'état par `paintState`, puis émet `framePainted`.

        L'état est celui du dernier instantané gardé ; le signal porte la durée
        du dessin.
        """
        start = time.perf_counter()
        # The with block ends the painter when it closes,
        # even if an exception interrupts the drawing.
        with QPainter(self) as painter:
            if self.__snapshot is not None:
                self.paintState(painter, self.__snapshot.state)
        self.framePainted.emit(time.perf_counter() - start)

    # ====== protected ======

    def _fitInView(self, painter: QPainter, rect: QRectF, viewport: QRectF | None = None, margin: float = 0.0,
                   yUp: bool = True) -> float:
        """Règle *painter* pour que la boîte *rect* tienne dans *viewport*, centrée.

        *rect* est en unités de la simulation, *viewport* en pixels. La
        transformation remplace celle du peintre (`QPainter.setWorldTransform`).
        Elle a une seule échelle pour x et y, la plus grande qui fait tenir
        *rect* entière dans *viewport*, réduit de *margin* de chaque côté :
        une boîte plus large que l'espace laisse des bandes en haut et en
        bas, une boîte plus haute, à gauche et à droite. Le centre de *rect*
        tombe au centre de cet espace. C'est le comportement de
        `QGraphicsView.fitInView` avec `Qt.AspectRatioMode.KeepAspectRatio`.

        Une boîte de largeur nulle tient par sa hauteur seule, et une boîte
        de hauteur nulle, par sa largeur. Une boîte sans aucune étendue, ou
        un espace sans largeur ou sans hauteur, donne l'échelle ``1``, comme
        `QGraphicsView.fitInView` qui revient alors à l'échelle 1:1. Le
        centre de la boîte tombe là aussi au centre de l'espace.

        Un espace plus grand que le widget, ou décalé, agrandit ou déplace
        le dessin : c'est ainsi qu'une vue applique un zoom ou un
        déplacement. Un espace d'une autre taille que le widget sert à
        dessiner dans une image, par un peintre ouvert sur une `QImage`.

        Args:
            painter: Le peintre à régler.
            rect: La boîte de la simulation à montrer, en unités de la
                simulation. Une boîte de taille négative est normalisée.
            viewport: L'espace où la montrer, en pixels du peintre ;
                ``None`` pour tout le widget, `QWidget.rect`.
            margin: La marge laissée libre de chaque côté de l'espace, en
                pixels.
            yUp: Vrai pour l'axe y vers le haut, comme en physique ; faux
                pour l'axe y vers le bas, comme celui de Qt.

        Returns:
            L'échelle, en pixels par unité de la simulation, toujours
            strictement positive.
        """
        area = (QRectF(self.rect()) if viewport is None else viewport.normalized()).adjusted(
            margin, margin, -margin, -margin)
        box = rect.normalized()
        # Only the extents of the box that are not zero constrain the scale.
        ratios = [space / extent for space, extent in ((area.width(), box.width()), (area.height(), box.height()))
                  if extent > 0.0]
        scale = min(ratios) if ratios and area.width() > 0.0 and area.height() > 0.0 else 1.0
        transform = QTransform()
        transform.translate(area.center().x(), area.center().y())
        transform.scale(scale, -scale if yUp else scale)
        transform.translate(-box.center().x(), -box.center().y())
        painter.setWorldTransform(transform)
        return scale

    # ====== private ======

    _FallbackImageSize: Final[QSize] = QSize(640, 480)

    def __defaultImageSize(self) -> QSize:
        for size in (self.size(), self.sizeHint()):
            if size.isValid() and not size.isEmpty():
                return size
        return QSize(self._FallbackImageSize)
