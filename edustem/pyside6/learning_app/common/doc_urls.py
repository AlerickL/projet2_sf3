"""Adresses de la documentation officielle citée par les notions de `learning_app`.

Plomberie partagée : les références d'une étape (`QStepWalkthrough.Step.references`) et ses
liens ciblés se construisent ici, jamais en URL littérales recopiées d'une
notion à l'autre. Les versions documentées sont fixées en un seul endroit :
Qt for Python 6, PyQtGraph 0.14.0, numpy (version stable).

Les classes d'edustem n'ont pas de site publié : leurs références mènent
au site construit de `new/docs`, sur le disque, par une adresse `file://`.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

QT_FOR_PYTHON_ROOT = "https://doc.qt.io/qtforpython-6"
QT_ROOT = "https://doc.qt.io/qt-6"
PYQTGRAPH_ROOT = "https://pyqtgraph.readthedocs.io/en/pyqtgraph-0.14.0"
NUMPY_ROOT = "https://numpy.org/doc/stable"


def qt_doc_url(module: str, class_name: str, member: str = "") -> str:
    """La page Qt for Python d'une classe, ou l'ancre d'un de ses membres.

    Args:
        module: Module de PySide6 (« QtGui »).
        class_name: Nom de la classe (« QPainter »), ou `Qt` pour l'espace de
            noms des constantes.
        member: Méthode, énumération ou propriété (« drawLine »,
            « BrushStyle ») ; vide pour la page entière.

    Returns:
        L'URL de la page, suivie de l'ancre du membre s'il est donné.

    Exemple :
        >>> qt_doc_url("QtGui", "QPainter", "drawLine")
        'https://doc.qt.io/qtforpython-6/PySide6/QtGui/QPainter.html#PySide6.QtGui.QPainter.drawLine'
    """
    url = f"{QT_FOR_PYTHON_ROOT}/PySide6/{module}/{class_name}.html"
    return f"{url}#PySide6.{module}.{class_name}.{member}" if member else url


def qt_page_url(page: str, anchor: str = "") -> str:
    """Une page générale de la documentation de Qt 6 (C++), comme le système de coordonnées.

    Args:
        page: Nom de la page, sans extension (« coordsys »).
        anchor: Ancre dans la page, sans `#` ; vide pour la page entière.

    Exemple :
        >>> qt_page_url("coordsys")
        'https://doc.qt.io/qt-6/coordsys.html'
    """
    url = f"{QT_ROOT}/{page}.html"
    return f"{url}#{anchor}" if anchor else url


def pyqtgraph_doc_url(page: str, symbol: str = "") -> str:
    """Une page de la documentation de PyQtGraph, ou l'ancre d'un symbole.

    Args:
        page: Chemin de la page depuis la racine de la documentation, sans
            extension (« api_reference/graphicsItems/plotitem »).
        symbol: Symbole documenté, sans le préfixe `pyqtgraph.`
            (« PlotItem.addLegend ») ; vide pour la page entière.

    Exemple :
        >>> pyqtgraph_doc_url("api_reference/graphicsItems/plotitem", "PlotItem.addLegend")
        'https://pyqtgraph.readthedocs.io/en/pyqtgraph-0.14.0/api_reference/graphicsItems/plotitem.html#pyqtgraph.PlotItem.addLegend'
    """
    url = f"{PYQTGRAPH_ROOT}/{page}.html"
    return f"{url}#pyqtgraph.{symbol}" if symbol else url


def numpy_doc_url(name: str) -> str:
    """La page de référence d'une fonction ou d'une méthode de numpy.

    Args:
        name: Nom après `numpy.` (« linspace », « random.Generator.normal »).

    Exemple :
        >>> numpy_doc_url("linspace")
        'https://numpy.org/doc/stable/reference/generated/numpy.linspace.html'
    """
    return f"{NUMPY_ROOT}/reference/generated/numpy.{name}.html"


def numpy_page_url(page: str, anchor: str = "") -> str:
    """Une page générale de la documentation de numpy, comme le guide de l'indexation.

    Args:
        page: Chemin de la page depuis la racine, sans extension
            (« user/basics.indexing »).
        anchor: Ancre dans la page, sans `#` ; vide pour la page entière.

    Exemple :
        >>> numpy_page_url("user/basics.indexing")
        'https://numpy.org/doc/stable/user/basics.indexing.html'
    """
    url = f"{NUMPY_ROOT}/{page}.html"
    return f"{url}#{anchor}" if anchor else url


COMMONS_UPLOAD_ROOT = "https://upload.wikimedia.org/wikipedia/commons/"
COMMONS_FILE_ROOT = "https://commons.wikimedia.org/wiki/File:"


def commons_file_page_url(image_url: str) -> str:
    """La page Wikimedia Commons du fichier d'une image, ou une chaîne vide si l'image n'en vient pas.

    La page du fichier donne son auteur, sa licence et sa description : la
    légende d'une image externe y renvoie (D-049). L'adresse de l'image
    est celle du fichier (`…/commons/3/3c/Nom.gif`) ou d'une vignette
    (`…/commons/thumb/a/ae/Nom.jpg/960px-Nom.jpg`) : le nom du fichier est
    le segment qui suit les deux dossiers de hachage.

    Exemple :
        >>> commons_file_page_url("https://upload.wikimedia.org/wikipedia/commons/thumb/a/ae/X.jpg/960px-X.jpg")
        'https://commons.wikimedia.org/wiki/File:X.jpg'
    """
    if not image_url.startswith(COMMONS_UPLOAD_ROOT):
        return ""
    parts = image_url.removeprefix(COMMONS_UPLOAD_ROOT).split("/")
    if parts[0] == "thumb":
        parts = parts[1:]
    return COMMONS_FILE_ROOT + parts[2]


# -- The local site of edustem (new/docs, built by Sphinx) -----------------------------------------

_MODULE_FOLDER = Path(__file__).resolve().parent

# Where the student export puts the built site: <export root>/edustem/docs.
# Kept in sync with DOCS_SITE_DESTINATION of new/__export_student__.py (checked by test_doc_urls).
EDUSTEM_SITE_IN_EXPORT = _MODULE_FOLDER.parents[2] / "docs"

# Where new/docs/build.py writes the site in the repository: new/docs/_build/html.
# Kept in sync with DOCS_SITE_SOURCE of new/__export_student__.py (checked by test_doc_urls).
EDUSTEM_SITE_IN_REPOSITORY = _MODULE_FOLDER.parents[4] / "docs" / "_build" / "html"


def edustem_site_root() -> Path:
    """Le dossier du site construit d'edustem, dans l'export étudiant ou dans le dépôt.

    Le site de l'export (`edustem/docs`) passe en premier : dans le dépôt, ce
    dossier n'existe pas. Sans site construit, rend l'emplacement du dépôt,
    celui où `new/docs/build.py` l'écrit.

    Returns:
        Le chemin absolu du dossier qui contient `index.html`.
    """
    if (EDUSTEM_SITE_IN_EXPORT / "index.html").is_file():
        return EDUSTEM_SITE_IN_EXPORT
    return EDUSTEM_SITE_IN_REPOSITORY


def edustem_page_url(page: str, anchor: str = "") -> str:
    """Une page du site local d'edustem, comme la vue d'ensemble d'un paquet.

    Args:
        page: Nom de la page, sans extension (« simulation_overview »).
        anchor: Ancre dans la page, sans `#` ; vide pour la page entière.

    Returns:
        L'adresse `file://` de la page, suivie de l'ancre si elle est donnée.

    Exemple :
        >>> edustem_page_url("simulation_overview").rpartition("/")[2]
        'simulation_overview.html'
    """
    url = (edustem_site_root() / f"{page}.html").as_uri()
    return f"{url}#{anchor}" if anchor else url


def edustem_doc_url(cls: type, member: str | Callable[..., object] = "") -> str:
    """La page locale d'une classe publiée d'edustem, ou l'ancre d'un de ses membres.

    La page d'une classe porte son nom en minuscules (`qsimulationengine.html`).
    L'ancre d'un membre est son nom complet : module de définition, classe,
    membre. Une fonction libre publiée sur la page d'une classe (option
    `:related:` de `qtclass`) garde le nom complet de son propre module.

    Args:
        cls: Classe publiée, qui a sa page (`QSimulationEngine`).
        member: Nom d'un membre documenté sur cette page : méthode, signal,
            propriété, champ, énumération imbriquée ou l'une de ses valeurs
            (« start », « runStateChanged », « RunState.Running ») ; ou une
            fonction libre rattachée à la page (`frozen_copy`) ; vide pour
            la page entière.

    Returns:
        L'adresse `file://` de la page, suivie de l'ancre du membre s'il est donné.

    Exemple :
        >>> from edustem.pyside6.simulation.core.simulation_contract import Simulation, frozen_copy
        >>> edustem_doc_url(Simulation, "step").rpartition("/")[2]
        'simulation.html#edustem.pyside6.simulation.core.simulation_contract.Simulation.step'
        >>> edustem_doc_url(Simulation, frozen_copy).rpartition("/")[2]
        'simulation.html#edustem.pyside6.simulation.core.simulation_contract.frozen_copy'
    """
    url = edustem_page_url(cls.__name__.lower())
    if not member:
        return url
    if isinstance(member, str):
        return f"{url}#{cls.__module__}.{cls.__qualname__}.{member}"
    return f"{url}#{member.__module__}.{member.__qualname__}"
