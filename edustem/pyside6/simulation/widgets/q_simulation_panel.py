"""Panneau de simulation de Simulab : la base abstraite de chaque onglet.

`QSimulationPanel` est la classe dont dérive chaque panneau. Elle
porte le moteur de la simulation et déclare ce que l'application attend d'un
panneau. La fenêtre de Simulab ne connaît que cette base.

Dépendances locales : le moteur (`core/q_simulation_engine.py`), la
vérification (`core/simulation_check.py`), le contrat
(`core/simulation_contract.py`), la vue de base (`q_simulation_view`) et
`widgets/q_abstract_widget.py` d'edustem, qui rend effectives les méthodes
abstraites d'un widget.
"""

from __future__ import annotations

import copy
import re
import unicodedata
from abc import abstractmethod
from typing import Any, final

import numpy as np
from PySide6.QtCore import Signal, Slot
from PySide6.QtGui import QIcon, QImage
from PySide6.QtWidgets import QWidget

from ...widgets.q_abstract_widget import QAbstractWidget
from ..core.q_simulation_engine import QSimulationEngine
from ..core.simulation_check import check_simulation
from ..core.simulation_contract import Simulation
from .q_simulation_view import QSimulationView


class QSimulationPanel[Sim: Simulation[Any]](QAbstractWidget):
    """La base d'un panneau de Simulab : un onglet qui porte une simulation, son moteur et son interface.

    Simulab montre plusieurs simulations, une par onglet. Chaque onglet est un
    panneau, écrit pour sa simulation : la simulation, sa vue, ses réglages et
    ses graphiques. L'application, elle, fournit ce qui est commun : les menus,
    le contrôle du moteur, la barre d'état, les exportations. Pour cela, elle
    a besoin de quelques renseignements sur chaque panneau, et le moteur
    impose quelques règles. `QSimulationPanel` réunit les deux : on en dérive
    pour écrire un panneau.

    La base est mince. Elle crée le moteur et le garde. Elle n'ajoute aucun
    widget et n'impose aucune disposition : le panneau organise son interface
    comme il le veut. Seul un en-tête, ajouté par l'application au-dessus
    du panneau, montre `summary` et ouvre `description`.

    .. rubric:: Les trois sortes de méthodes

    En Python, une classe dérivée peut redéfinir toute méthode. Ce qui compte
    est donc l'intention de la base, que dit un décorateur. Chaque docstring
    de méthode commence par sa sorte : **Abstraite.**, **Redéfinissable.** ou
    **Fournie.**

    .. list-table::
       :header-rows: 1

       * - Sorte
         - Dans la base
         - Dans le panneau
         - Si on l'oublie
         - Méthodes
       * - **abstraite** : à redéfinir
         - ``@abstractmethod``, corps vide
         - obligatoire, avec ``@override``
         - Python refuse d'instancier le panneau et nomme la méthode
         - `shortTitle`, `longTitle`, `summary`, `description`, `view`,
           `updateSettings`, `exportStateTable`, `exportPlotTables`,
           `exportImages`, `exportParameters`, `importParameters`
       * - **redéfinissable** : comportement par défaut
         - un corps qui fait le défaut
         - facultative, avec ``@override`` ; peut appeler ``super()``
         - le défaut s'applique
         - `icon`, `exportedFilePrefix`
       * - **fournie** : à ne pas redéfinir
         - ``@final``
         - jamais redéfinie, seulement appelée
         - sans objet
         - `engine`, `checkSimulation`, `shutdown`

    ``@final`` n'empêche rien à l'exécution. Il documente l'intention, et un
    vérificateur de types (Pylance, pyright) signale la redéfinition. Dans le
    panneau, ``@override`` marque chaque redéfinition : un nom mal écrit
    devient une erreur signalée, au lieu d'une méthode de plus que
    l'application n'appelle jamais.

    Une méthode abstraite qui rend une valeur peut rendre ``None`` quand le
    panneau n'offre pas ce service : rien à exporter, aucune vue comptée,
    aucun paramètre. Les quatre textes d'identité font exception : `shortTitle`,
    `longTitle`, `summary` et `description` rendent toujours un texte.

    .. rubric:: Construire un panneau

    Le constructeur du panneau crée sa simulation, avec les arguments de son
    choix, et la passe à la base en premier. La base crée alors le moteur et
    le garde : `engine` le rend. Elle garde aussi une copie de la simulation
    de départ, pour `checkSimulation`. Le reste est libre : widgets,
    disposition, connexions, y compris aux signaux du moteur. ::

        class QBouncingBallsPanel(QSimulationPanel[BouncingBalls]):
            def __init__(self, parent: QWidget | None = None) -> None:
                super().__init__(BouncingBalls(200), parent)
                self.__view = QBouncingBallsView()
                self.engine().snapshotReady.connect(self.__view.showSnapshot)

    Deux panneaux complets, rangés chacun à côté de son exemple, servent de
    modèles : celui des balles,
    `~edustem.pyside6.simulation.examples.bouncing_balls.q_bouncing_balls_panel.QBouncingBallsPanel`,
    et celui du trafic,
    `~edustem.pyside6.simulation.examples.traffic.q_traffic_panel.QTrafficPanel`.
    Ils rendent ``None`` pour ce qu'ils n'offrent pas.

    Le panneau ne garde aucune référence à la simulation qu'il passe. La
    simulation vit ensuite dans le fil du moteur, et l'interface n'y touche
    que par `QSimulationEngine.modify`. Le paramètre de type *Sim*, la
    classe de la simulation, sert au vérificateur de types : il connaît
    alors la classe que reçoit une modification.

    .. rubric:: Modifier la simulation

    Un réglage change la simulation par ``engine().modify(...)``. La fonction
    passée s'exécute dans le fil du moteur : elle capture une valeur, jamais
    un widget. Un paramètre de l'état initial, comme un nombre de nœuds,
    réinitialise la simulation avec *reset* vrai : le moteur s'arrête
    (`QSimulationEngine.RunState.Stopped`) et revient à l'état initial. Un
    paramètre lu à chaque pas,
    comme la gravité, s'applique en direct. Après chaque modification, le
    panneau émet `parameterChanged`, que la barre d'état annonce : ::

        @Slot(float)
        def __applyLength(self, length: float) -> None:
            self.engine().modify(lambda pendulum: pendulum.set_length(length), reset=True)
            self.parameterChanged.emit("Longueur", f"{length:.2f} m")

    La base ne peut pas forcer l'émission d'un signal : `check_panel` la
    vérifie dans les tests du panneau. Il compte les appels de
    ``self.engine().modify`` et les émissions de `parameterChanged` pendant
    `importParameters`. Le panneau appelle donc ``self.engine().modify`` au
    moment du changement, sans garder la méthode de côté, et émet le signal
    aussitôt après, sans délai.

    .. rubric:: Réglages actifs ou grisés

    La base relie `QSimulationEngine.runStateChanged` à `updateSettings`, et
    l'application l'appelle une première fois à l'ajout du panneau. Le
    panneau y active ou grise ses widgets selon l'état de marche. Lui seul
    sait quels réglages réinitialisent sa simulation. La règle découle
    du moteur, et `check_panel` la vérifie :

    .. list-table::
       :header-rows: 1

       * - État de marche
         - Réglages qui réinitialisent
         - Réglages en direct
         - Raison
       * - `QSimulationEngine.RunState.Stopped`, en pause comprise
         - actifs
         - actifs
         - l'utilisateur a lui-même interrompu la course : tout changement
           est sûr
       * - `QSimulationEngine.RunState.Running`
         - grisés
         - actifs
         - une réinitialisation arrête le moteur et revient à l'état
           initial : un clic effacerait la course sous les yeux de
           l'utilisateur
       * - `QSimulationEngine.RunState.Error`
         - grisés
         - grisés
         - le moteur ignore toute modification ; seule une réinitialisation
           en sort

    .. rubric:: Exportations et importations

    Le panneau rend le contenu, l'application fait le fichier : nom, dossier,
    écriture et erreurs. Le nom d'une méthode d'exportation commence par
    ``export``, celui d'une méthode d'importation par ``import``.
    `exportStateTable` rend l'état en une table, `exportPlotTables` une table
    par graphique, `exportImages` les images du panneau, `exportParameters`
    ses paramètres. Ces derniers reviennent par `importParameters`, à
    l'importation d'un fichier ou pour rétablir les valeurs par défaut.
    `exportedFilePrefix` donne le début du nom des fichiers exportés.

    Une table est un dictionnaire de tableaux numpy à une dimension, tous de
    même longueur. Chaque entrée est un champ : sa clé nomme le champ, son
    tableau en donne les valeurs. L'application écrit une table dans un
    fichier CSV, un champ par colonne et une ligne par élément, comme un
    nœud, une balle ou un pas de temps.

    .. rubric:: Les valeurs par défaut

    La commande *Restore default parameters* remet le panneau tel qu'il
    était à son ajout dans la fenêtre. Elle rétablit deux choses, que la
    fenêtre retient juste après la construction du panneau :

    - les rythmes du moteur, ceux que règle le contrôle : la vitesse, la
      période du tic, la période et le flux de livraison ;
    - les paramètres du panneau, tels que les rend `exportParameters`.

    Les valeurs par défaut sont donc celles que laisse le constructeur. Un
    panneau qui veut d'autres rythmes que ceux du moteur les fixe dans son
    constructeur, par exemple ``engine().setTickPeriod(periodForRate(60.0))``.
    Les rythmes ne font pas partie des paramètres exportés : ils changent
    l'allure de la simulation, pas son résultat.

    .. rubric:: Vérifier un panneau

    `check_panel` exerce un panneau comme l'application et rend la liste des
    règles enfreintes. Les tests du panneau dérivent de
    `~edustem.pyside6.simulation.widgets.panel_test_case.PanelTestCase`,
    qui fournit l'application Qt et arrête le moteur après chaque test. Son
    assertion appelle `check_panel` : ::

        class BallsPanelTest(PanelTestCase):

            def test_follows_the_contract(self) -> None:
                panel = self.track(QBallsPanel())
                self.assert_follows_contract(panel, changes={"count": 5})

    `checkSimulation` vérifie la simulation de départ contre le contrat du
    moteur, sans toucher la simulation en cours.

    See Also:
        `QSimulationEngine`, `QSimulationView`, `check_panel`,
        `~edustem.pyside6.simulation.widgets.panel_test_case.PanelTestCase`, `check_simulation`.
    """

    parameterChanged = Signal(str, str, arguments=["label", "value"])
    """Émis par le panneau après chaque ``engine().modify(...)``. Obligatoire.

    La barre d'état l'annonce par un message temporaire, comme « Longueur :
    1,20 m ».

    Args:
        label: Le nom du paramètre, tel que l'utilisateur le lit.
        value: La nouvelle valeur, mise en forme, avec son unité.
    """
    messageRequested = Signal(str, arguments=["text"])
    """Émis par le panneau pour annoncer une action qui lui est propre. Facultatif.

    La barre d'état l'affiche par un message temporaire, comme « Trace effacée ».

    Args:
        text: Le message, sur une ligne.
    """

    def __init__(self, simulation: Sim, parent: QWidget | None = None) -> None:
        """Construit un panneau qui exécute *simulation* dans son propre moteur.

        La base garde une copie de *simulation* pour `checkSimulation`, puis
        crée le moteur, arrêté, et relie son `QSimulationEngine.runStateChanged`
        à `updateSettings`. Le moteur part avec ses rythmes par défaut : le
        panneau les change au besoin dans son constructeur, par exemple par
        ``engine().setTickPeriod(periodForRate(60.0))``. Les rythmes que
        laisse le constructeur deviennent ceux de *Restore default
        parameters*.

        Args:
            simulation: La simulation, créée par le panneau. Le moteur la
                possède : le panneau n'en garde aucune référence.
            parent: Le parent Qt du panneau.
        """
        super().__init__(parent)
        # Copied before the engine takes it: the copy is the simulation as it starts.
        self.__initialSimulation: Sim = copy.deepcopy(simulation)
        self.__engine: QSimulationEngine[Sim] = QSimulationEngine(simulation, self)
        self.__engine.runStateChanged.connect(self.updateSettings)

    # ====== API identité ======

    @abstractmethod
    def shortTitle(self) -> str:
        """**Abstraite.** Le titre court, de quelques mots.

        L'application l'affiche dans l'onglet, dans le menu *Affichage* et
        dans la barre d'état. Jamais vide.
        """

    @abstractmethod
    def longTitle(self) -> str:
        """**Abstraite.** Le titre complet, sur une ligne.

        L'application l'affiche dans l'infobulle de l'onglet et dans le titre
        de la fenêtre des détails. Jamais vide.
        """

    @abstractmethod
    def summary(self) -> str:
        """**Abstraite.** Le sommaire : ce que le panneau permet d'observer, en une phrase.

        L'application l'affiche dans l'en-tête du panneau, sur une seule
        ligne. Jamais vide, sans saut de ligne.
        """

    @abstractmethod
    def description(self) -> str:
        """**Abstraite.** La description complète du panneau, en Markdown.

        L'application l'affiche dans une fenêtre, par le bouton « Détails… »
        de l'en-tête et par le menu *Aide*. Jamais vide. Un texte long se lit
        souvent d'un fichier ``description.md`` placé à côté du module.
        """

    def icon(self) -> QIcon | None:
        """**Redéfinissable.** L'icône du panneau, ou ``None`` pour aucune icône.

        L'application l'affiche dans l'onglet et dans le menu *Affichage*.
        Par défaut : ``None``.
        """
        return None

    def exportedFilePrefix(self) -> str:
        """**Redéfinissable.** Le préfixe du nom des fichiers exportés.

        Un fichier exporté se nomme ``<préfixe>_<date>_<heure>_<suffixe>``.
        Par défaut : `shortTitle` en minuscules, sans accents, chaque suite
        d'autres caractères qu'une lettre ou un chiffre remplacée par un
        trait d'union. « Pendule à N nœuds » donne ``pendule-a-n-noeuds``.
        """
        return _filePrefixFromTitle(self.shortTitle())

    # ====== API moteur ======

    @final
    def engine(self) -> QSimulationEngine[Sim]:
        """**Fournie.** Le moteur du panneau, seul chemin vers la simulation.

        Le panneau s'en sert pour modifier la simulation
        (`QSimulationEngine.modify`) et pour suivre ses instantanés
        (`QSimulationEngine.snapshotReady`). L'application s'en sert pour le
        contrôle, les commandes du menu et la barre d'état.
        """
        return self.__engine

    @abstractmethod
    def view(self) -> QSimulationView[Any] | None:
        """**Abstraite.** La vue de la simulation, ou ``None``.

        Le contrôle compte les images que dessine cette vue, pour afficher
        leur fréquence. ``None`` : aucune image n'est comptée, par exemple
        pour une vue qui ne dérive pas de `QSimulationView`.
        """

    @Slot(QSimulationEngine.RunState)
    @abstractmethod
    def updateSettings(self, runState: QSimulationEngine.RunState) -> None:
        """**Abstraite.** Active ou grise les réglages du panneau selon l'état de marche du moteur.

        La base l'appelle à chaque `QSimulationEngine.runStateChanged`, et
        l'application une première fois à l'ajout du panneau. La règle à
        suivre, que vérifie `check_panel`, est dans la description de la
        classe.

        Args:
            runState: L'état de marche que vient d'atteindre le moteur.
        """

    @final
    def checkSimulation(self) -> list[str]:
        """**Fournie.** Vérifie la simulation de départ contre le contrat du moteur et rend les problèmes.

        La vérification porte sur une copie neuve de la simulation passée au
        constructeur, avec ses paramètres de départ. La simulation du moteur
        n'est ni touchée ni suspendue : `check_simulation` la ferait avancer
        et la réinitialiserait, depuis le mauvais fil.

        Returns:
            Les problèmes trouvés par `check_simulation`, une phrase en
            anglais chacun ; une liste vide si aucun.
        """
        return check_simulation(copy.deepcopy(self.__initialSimulation))

    @final
    @Slot()
    def shutdown(self) -> None:
        """**Fournie.** Arrête le moteur et son fil, pour de bon.

        L'application l'appelle à la fermeture de la fenêtre. Le moteur
        n'accepte ensuite plus aucune commande.
        """
        self.__engine.shutdown()

    # ====== API exportations et importations ======

    @abstractmethod
    def exportStateTable(self, state: Any) -> dict[str, np.ndarray] | None:
        """**Abstraite.** L'état de la simulation en une table, ou ``None`` si le panneau n'exporte pas d'état.

        L'application l'appelle pour *Exporter l'état*, avec l'état figé du
        dernier instantané. Chaque champ de la table devient une colonne du
        fichier CSV, nommée par sa clé. Tous les champs ont la même
        longueur : une ligne par élément, comme un nœud, une balle ou une
        particule.

        Args:
            state: L'état figé du dernier instantané, `Snapshot.state`.

        Returns:
            La table, dont les champs sont des tableaux numpy à une dimension de
            même longueur, ou ``None`` si le panneau n'exporte pas d'état.
        """

    @abstractmethod
    def exportPlotTables(self) -> dict[str, dict[str, np.ndarray]] | None:
        """**Abstraite.** Les tables des graphiques du panneau, ou ``None`` s'il n'en a pas.

        L'application l'appelle pour *Exporter les données des graphiques* :
        un fichier CSV par graphique. La clé d'un graphique est le suffixe de
        son fichier. Si le panneau exporte aussi ses images, la même clé
        range ``energy-plot.csv`` à côté de ``energy-plot.png``. Chaque
        graphique rend sa table, comme `exportStateTable` : un nom par champ,
        des tableaux numpy à une dimension, de même longueur dans une table.
        Ce sont les données que le graphique montre, par exemple le temps et
        une énergie à chaque pas. ::

            return {"energy-plot": {"time": time, "kinetic": kinetic, "potential": potential}}

        Returns:
            Pour chaque graphique, sa table ; ``None`` si le panneau n'a
            aucun graphique.
        """

    @abstractmethod
    def exportImages(self) -> dict[str, QImage] | None:
        """**Abstraite.** Les images du panneau, ou ``None`` s'il n'en exporte pas.

        L'application l'appelle pour *Exporter les images*, un fichier PNG
        par entrée, dont la clé est le suffixe du nom. *Copier l'image* prend
        la première. Le panneau rend ses images comme il veut : par
        `QWidget.grab`, ou par un rendu à part, à plus haute résolution.

        `QWidget.grab` rend une image nulle pour un widget de taille nulle,
        par exemple un enfant d'un panneau jamais affiché, comme dans un
        test. `check_panel` refuse cette image. Un rendu à part, à une taille
        fixée, n'a pas ce défaut.
        """

    @abstractmethod
    def exportParameters(self) -> dict[str, object] | None:
        """**Abstraite.** Les paramètres courants, ou ``None`` si le panneau n'en a pas.

        Un dictionnaire qui s'écrit en JSON : des clés textuelles, et des
        valeurs faites de nombres, de textes, de booléens, de listes ou de
        dictionnaires. Il couvre tous les paramètres que `importParameters`
        accepte. L'application l'appelle pour *Exporter les paramètres*, et
        à l'ajout du panneau pour retenir les valeurs par défaut. ``None``
        grise l'importation et l'exportation des paramètres ; *Rétablir les
        paramètres par défaut* ne rétablit alors que les rythmes du moteur.
        """

    @abstractmethod
    def importParameters(self, values: dict[str, object]) -> None:
        """**Abstraite.** Applique des paramètres, tels que les rend `exportParameters`.

        L'application l'appelle pour *Importer les paramètres* et pour
        *Rétablir les paramètres par défaut*, jamais si `exportParameters` rend
        ``None``, et seulement à l'arrêt : un paramètre peut réinitialiser la
        simulation. Chaque valeur passe par ``engine().modify(...)`` et émet
        `parameterChanged`, comme un changement fait à la main. Un
        dictionnaire partiel ne change que ses clés.

        Args:
            values: Les paramètres à appliquer, lus d'un fichier JSON.

        Raises:
            ValueError: Une clé est inconnue ou une valeur invalide. Les
                paramètres déjà appliqués restent.
        """


def _filePrefixFromTitle(title: str) -> str:
    """Le titre en minuscules, sans accents, chaque suite d'autres caractères remplacée par un trait d'union."""
    # NFKD splits an accented letter into the letter and its accent; the ligatures need their own spelling.
    text = unicodedata.normalize("NFKD", title.casefold())
    text = "".join(character for character in text if not unicodedata.combining(character))
    text = text.replace("œ", "oe").replace("æ", "ae")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")
