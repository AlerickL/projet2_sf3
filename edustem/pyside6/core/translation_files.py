"""Les fichiers de traduction d'un paquet : les produire, les vérifier, les charger.

Un programme Qt écrit ses textes d'interface en anglais et les passe par ``tr()``. La
traduction vit dans deux fichiers par langue. Le fichier ``.ts``, du XML, porte chaque texte
source et sa traduction ; on le complète à la main ou dans Qt Linguist. Le fichier ``.qm`` en est
la version compilée, que charge un `QTranslator`. Deux outils de PySide6 les produisent :
``pyside6-lupdate`` extrait les textes des sources vers le ``.ts``, et ``pyside6-lrelease``
compile le ``.ts`` en ``.qm``.

`TranslationFile` décrit les fichiers d'un paquet : leur dossier, leur nom, les sources dont
viennent les textes et les langues traduites. `TranslationFile.update` refait les fichiers,
`TranslationFile.problems` dit ce qui manque ou a vieilli, pour un test, et
`TranslationFile.install` charge la traduction d'une langue dans l'application
(`TranslationFile.load` la charge sans l'installer).
`update_and_report` sert de script de mise à jour. Les deux
fichiers se commitent : un programme se lance alors sans les outils, et `tools_available` dit
s'ils sont là.

Dépendances locales : aucune.
"""

from __future__ import annotations

import filecmp
import io
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QLocale, QObject, QTranslator

# Folders whose modules never show text to the user: their strings stay out of the .ts files.
_SKIPPED_DIRS = frozenset({"__pycache__", "__work__", "tests", "demo", "doc"})


@dataclass(frozen=True)
class TranslationFile:
    """Les fichiers de traduction d'un paquet, un ``.ts`` et un ``.qm`` par langue.

    Les fichiers se nomment ``<name>_<language>.ts`` et ``<name>_<language>.qm``, dans
    *directory*, comme ``simulation_fr.ts``. Les textes viennent des modules Python de *sources*,
    des fichiers ou des dossiers parcourus en profondeur. Les dossiers ``tests``, ``demo``,
    ``doc``, ``__work__`` et ``__pycache__`` sont ignorés : leurs textes ne paraissent pas dans
    l'interface.

    Le ``.ts`` ne garde pas l'emplacement des textes dans les sources : déplacer une ligne de code
    ne le change pas. Il ne garde pas non plus les textes disparus des sources.

    Attributes:
        directory: Le dossier des fichiers de traduction.
        name: Le début du nom des fichiers, avant la langue.
        sources: Les modules ou les dossiers dont les textes sont traduits.
        languages: Les langues traduites, par leur code ISO 639, comme ``"fr"``.
    """

    directory: Path
    name: str
    sources: tuple[Path, ...]
    languages: tuple[str, ...] = ("fr",)

    def ts_path(self, language: str) -> Path:
        """Le fichier ``.ts`` de *language*."""
        return self.directory / f"{self.name}_{language}.ts"

    def qm_path(self, language: str) -> Path:
        """Le fichier ``.qm`` de *language*, compilé de son ``.ts``."""
        return self.directory / f"{self.name}_{language}.qm"

    def source_files(self) -> list[Path]:
        """Les modules Python dont les textes sont traduits, dans un ordre stable."""
        return sorted(_python_files(self.sources))

    def update(self) -> None:
        """Refait le ``.ts`` de chaque langue d'après les sources, puis le compile en ``.qm``.

        Un texte nouveau entre dans le ``.ts`` sans traduction, à compléter ; un texte disparu
        en sort. Les traductions existantes restent.

        Raises:
            FileNotFoundError: Les outils de PySide6 sont introuvables.
            subprocess.CalledProcessError: Un outil a échoué.
        """
        self.directory.mkdir(parents=True, exist_ok=True)
        for language in self.languages:
            _extract(self.source_files(), self.ts_path(language), language)
            _compile(self.ts_path(language), self.qm_path(language))

    def untranslated(self) -> list[str]:
        """Les textes sans traduction, ``"<langue> · <contexte> · <texte>"`` chacun, dans l'ordre du ``.ts``.

        Un ``.ts`` absent ne compte pas : `problems` le signale.
        """
        missing: list[str] = []
        for language in self.languages:
            if not self.ts_path(language).is_file():
                continue
            for context, source, translation in _messages(self.ts_path(language)):
                if translation is None:
                    missing.append(f"{language} · {context} · {source}")
        return missing

    def problems(self) -> list[str]:
        """Ce qui manque ou a vieilli, une phrase par problème ; une liste vide si tout est à jour.

        Un fichier manque ; un texte n'a pas de traduction ; le ``.ts`` ne suit plus les sources ;
        le ``.qm`` ne suit plus le ``.ts``. Les deux dernières vérifications refont les fichiers
        dans un dossier temporaire et les comparent à ceux du paquet.

        Raises:
            FileNotFoundError: Les outils de PySide6 sont introuvables.
        """
        problems: list[str] = []
        for language in self.languages:
            ts, qm = self.ts_path(language), self.qm_path(language)
            missing = [path.name for path in (ts, qm) if not path.is_file()]
            if missing:
                problems.extend(f"{name} is missing" for name in missing)
                continue
            with tempfile.TemporaryDirectory() as temporary:
                fresh_ts = Path(temporary) / ts.name
                shutil.copyfile(ts, fresh_ts)
                _extract(self.source_files(), fresh_ts, language)
                # Git may check the .ts out with CRLF line ends (core.autocrlf): only the text counts.
                if _text(fresh_ts) != _text(ts):
                    problems.append(f"{ts.name} does not follow the sources: run the update, then translate")
                fresh_qm = Path(temporary) / qm.name
                _compile(ts, fresh_qm)
                if not filecmp.cmp(fresh_qm, qm, shallow=False):
                    problems.append(f"{qm.name} does not follow {ts.name}: run the update")
        problems.extend(f"untranslated: {text}" for text in self.untranslated())
        return problems

    def load(self, locale: QLocale, parent: QObject | None = None) -> QTranslator | None:
        """Rend un traducteur chargé de la traduction de *locale*, sans l'installer.

        Le traducteur cherche le ``.qm`` des langues de *locale*, dans l'ordre de
        ``QLocale.uiLanguages()`` : ``fr_CA`` trouve ``<name>_fr.qm``. Sans fichier pour ces
        langues, rien n'est chargé.

        Args:
            locale: La langue voulue.
            parent: Le parent du traducteur.

        Returns:
            Le traducteur, ou ``None`` si aucune traduction ne convient.
        """
        translator = QTranslator(parent)
        if not translator.load(locale, self.name, "_", str(self.directory)):
            translator.deleteLater()
            return None
        return translator

    def install(self, locale: QLocale, parent: QObject | None = None) -> QTranslator | None:
        """Charge la traduction de *locale* par `load`, l'installe dans l'application, et rend son traducteur.

        L'application doit exister. Sans traduction pour *locale*, rien n'est installé et les
        textes restent en anglais.

        Args:
            locale: La langue voulue.
            parent: Le parent du traducteur, en général l'application, qui le garde en vie.

        Returns:
            Le traducteur installé, ou ``None`` si aucune traduction ne convient.
        """
        translator = self.load(locale, parent)
        if translator is not None:
            QCoreApplication.installTranslator(translator)
        return translator


def update_and_report(files: TranslationFile) -> int:
    """Refait les fichiers de *files*, écrit les textes à traduire, et rend leur nombre.

    C'est le corps du script de mise à jour d'un paquet. Une console qui ne sait pas écrire un
    caractère, comme « Δ » dans la page de code de Windows, l'écrit en séquence d'échappement.
    """
    files.update()
    untranslated = files.untranslated()
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(errors="backslashreplace")
    for text in untranslated:
        print(f"untranslated: {text}")
    print(f"{files.name}: {len(untranslated)} text(s) to translate in {files.directory}")
    return len(untranslated)


def tools_available() -> bool:
    """Vrai si les outils de PySide6, ``pyside6-lupdate`` et ``pyside6-lrelease``, sont trouvés.

    Sans eux, `TranslationFile.update` et `TranslationFile.problems` échouent ; un test les saute.
    """
    try:
        _tool("pyside6-lupdate")
        _tool("pyside6-lrelease")
    except FileNotFoundError:
        return False
    return True


def _python_files(sources: tuple[Path, ...]) -> Iterator[Path]:
    """Les modules Python de *sources*, hors des dossiers ignorés."""
    for source in sources:
        if source.is_file():
            yield source
            continue
        for path in source.rglob("*.py"):
            if not _SKIPPED_DIRS.intersection(path.relative_to(source).parts[:-1]):
                yield path


def _tool(name: str) -> str:
    """Le chemin d'un outil de PySide6 : à côté de l'interpréteur, sinon dans le ``PATH``."""
    suffix = ".exe" if sys.platform == "win32" else ""
    beside = Path(sys.executable).parent / f"{name}{suffix}"
    if beside.is_file():
        return str(beside)
    found = shutil.which(name)
    if found is None:
        raise FileNotFoundError(f"{name} not found beside {sys.executable} nor on the PATH")
    return found


def _extract(sources: list[Path], ts: Path, language: str) -> None:
    """Met à jour *ts* d'après les textes de *sources*, sans emplacements ni textes disparus."""
    subprocess.run([_tool("pyside6-lupdate"), *map(str, sources), "-ts", str(ts), "-target-language", language,
                    "-no-obsolete", "-locations", "none", "-silent"], check=True, capture_output=True)


def _compile(ts: Path, qm: Path) -> None:
    """Compile *ts* en *qm*."""
    subprocess.run([_tool("pyside6-lrelease"), str(ts), "-qm", str(qm), "-silent"], check=True,
                   capture_output=True)


def _text(path: Path) -> bytes:
    """Le contenu de *path*, ses fins de ligne ramenées à un saut de ligne seul."""
    return path.read_bytes().replace(b"\r\n", b"\n")


def _messages(ts: Path) -> Iterator[tuple[str, str, str | None]]:
    """Les messages de *ts* : contexte, texte source, traduction (``None`` si absente ou inachevée)."""
    for context in ElementTree.parse(ts).getroot().iter("context"):
        name = context.findtext("name", "")
        for message in context.iter("message"):
            translation = message.find("translation")
            text = translation.text if translation is not None else None
            unfinished = translation is None or translation.get("type") in ("unfinished", "vanished", "obsolete")
            yield name, message.findtext("source", ""), None if unfinished or not text else text
