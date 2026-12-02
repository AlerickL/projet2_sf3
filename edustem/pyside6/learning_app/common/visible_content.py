"""Extraction du contenu visible d'une application d'apprentissage, pour la relecture (règle I6).

Produit, en Markdown, exactement ce que l'étudiant voit dans le panneau de
droite : l'introduction de l'application ; pour chaque chapitre, son
introduction ; pour chaque notion, chaque étape dans l'ordre, avec son titre, son explication, ses références et son
code affiché ; la synthèse du chapitre ; enfin les annexes, prérequis et glossaire. Rien d'autre : aucun code caché, aucun nom de fichier. C'est
le texte à remettre à l'agent étudiant et à l'agent enseignant (skill
`interactive-walkthrough-app`, §12.5).

L'option `--text-only` remplace chaque bloc de code par ses métadonnées
(nombre de lignes, fonctions et classes définies) : c'est le texte remis à
un relecteur qui juge la démarche et non le code.

Un diagramme montré comme une image, dans une synthèse par exemple, y paraît
par son texte : ses classes, ses membres, ses relations et sa légende, tirés
de sa source. Une application dont les figures sont des diagrammes générés
en donne la source par un module de son paquet qui définit `DIAGRAMS` (les
noms de ses diagrammes) et `uml_diagram(name)`, qui rend un
`QStepWalkthrough.Diagram` (ex. `simulab/uml_diagrams.py`). Une image
dont aucune source ne donne le texte garde son lien, suivi de
`FIGURE_WITHOUT_TEXT_NOTICE` : le relecteur sait qu'il ne la voit pas.

Ligne de commande (depuis `new/sf3`) :
    python -m edustem.pyside6.learning_app.common.visible_content qpainter 1.3
    python -m edustem.pyside6.learning_app.common.visible_content qpainter 2.S   (synthèse du chapitre 2)
    python -m edustem.pyside6.learning_app.common.visible_content qpainter all -o qpainter.md
    python -m edustem.pyside6.learning_app.common.visible_content qpainter all --text-only -o qpainter-texte.md

Plomberie : jamais montrée à l'étudiant.
"""

from __future__ import annotations

import argparse
import html
import importlib
import io
import os
import re
import sys
from collections.abc import Mapping
from typing import cast

from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QApplication

from .q_step_walkthrough import (
    QImageCaption, QChapterIntroTab, QChapterSynthesisPage, QGlossaryPage, QIntroductionPage, QPrerequisitesPage,
    BoxEndMarker, BoxStartMarker, QStepWalkthrough, shownCode,
)
from .q_walkthrough_app import QWalkthroughWindow


def _number_list_items(match: re.Match[str]) -> str:
    """Numérote les éléments d'une liste `<ol>` : « 1. », « 2. »…"""
    items = re.findall(r"<li>(.*?)</li>", match.group(1), flags=re.DOTALL)
    return "\n\n" + "".join(f"\n{rank}. {item}" for rank, item in enumerate(items, start=1)) + "\n\n"


def _add_header_separator(match: re.Match[str]) -> str:
    """Ajoute, sous une ligne d'en-tête (des `<th>`), la ligne de séparation d'un tableau Markdown."""
    row = match.group(0)
    count = len(re.findall(r"<th[\s>]", row))
    return row + "|" + " --- |" * count + "\n" if count else row


def html_to_text(fragment: str) -> str:
    """Convertit le HTML simple d'une explication en Markdown lisible.

    `<code>` devient des accents graves, `<pre>` un bloc de code, un lien
    devient `[texte](url)`, une image `![figure](adresse)`, une liste devient
    des puces, un tableau un tableau Markdown, sa ligne d'en-tête (des
    `<th>`) suivie de la ligne de séparation `| --- | --- |` ; les autres
    balises disparaissent. Un encadré (`boxHtml`)
    devient une citation : son contenu entier, tableau ou liste compris,
    avec `>` en tête de chaque ligne.
    """
    text = re.sub(r"<pre(\s[^>]*)?>(.*?)</pre>", r"\n\n```\n\2\n```\n\n", fragment, flags=re.DOTALL)
    # A box (boxHtml) becomes a quotation, not a table row. Its content, which may hold a table of its own,
    # ends at the closing tags that boxHtml writes right before its end marker; it is converted apart,
    # then put back at the end, so that the conversions below never run on it twice.
    boxes: list[str] = []

    def keep_box(match: re.Match[str]) -> str:
        boxes.append(match.group(1))
        return f"\n\n\x00{len(boxes) - 1}\x00\n\n"

    text = re.sub(re.escape(BoxStartMarker) + r".*?<td>(.*?)</td></tr></table>" + re.escape(BoxEndMarker),
                  keep_box, text, flags=re.DOTALL)
    text = re.sub(r"<ol>(.*?)</ol>", _number_list_items, text, flags=re.DOTALL)
    text = re.sub(r"<tr(\s[^>]*)?>.*?</tr>", _add_header_separator, text, flags=re.DOTALL)
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"</?(p|ul|ol|table)(\s[^>]*)?>", "\n\n", text)
    text = re.sub(r"<tr(\s[^>]*)?>", "| ", text)
    text = re.sub(r"</t[dh]>", " | ", text)
    text = re.sub(r"</tr>", "\n", text)
    text = re.sub(r'<a\s+href="([^"]+)"\s*>(.*?)</a>', r"[\2](\1)", text, flags=re.DOTALL)
    text = re.sub(r"<code>(.*?)</code>", r"`\1`", text, flags=re.DOTALL)
    text = re.sub(r"<li>(.*?)</li>", r"\n- \1", text, flags=re.DOTALL)
    text = re.sub(r"<(b|strong)>(.*?)</\1>", r"**\2**", text, flags=re.DOTALL)
    text = re.sub(r"<sup>(.*?)</sup>", r"^\1", text, flags=re.DOTALL)
    # An image keeps its address, so that a reader can open the figure it shows.
    text = re.sub(r"""<img\s[^>]*?src=["']?([^"'\s>]+)["']?[^>]*>""", r"![figure](\1)", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    for index, box in enumerate(boxes):
        box_text = re.sub(r"\n{3,}", "\n\n", html_to_text(box))
        quoted = "\n".join(f"> {line}".rstrip() for line in box_text.splitlines())
        text = text.replace(f"\x00{index}\x00", quoted)
    return text.strip()


def step_content(step: QStepWalkthrough.Step, position: str, class_headers: bool = False) -> str:
    """Le contenu visible d'une étape, en Markdown ; *position* est celle du compteur (« Étape 3 / 9 »)."""
    lines = [f"### {position} : {step.title}", ""]
    if step.appendix:
        lines += [f"*{QStepWalkthrough.AppendixNotice} : {step.appendix}*", ""]
    if step.diagram is not None:
        # The diagram sits inside the explanation: at its marker, or at its end. Its content as text.
        before, _marker, after = step.explanation.partition(QStepWalkthrough.DiagramMarker)
        note = html_to_text(step.diagramNote or QStepWalkthrough.DefaultDiagramNote)
        block = ["", f"> {note}", ">", "> ```text",
                 *(f"> {line}".rstrip() for line in step.diagram.text.splitlines()),
                 "> ```", ""]
        lines += [html_to_text(before), *block, html_to_text(after), ""]
    else:
        lines += [html_to_text(step.explanation), ""]
    if step.references:
        links = " · ".join(f"[{text}]({url})" for text, url in step.references)
        lines += [f"Documentation : {links}", ""]
    code = shownCode(step, class_headers)
    if code.strip():
        lines += ["Code de cette étape :", "", "```python", code.rstrip(), "```", ""]
    return "\n".join(lines)


def topic_content(walkthrough: QStepWalkthrough) -> str:
    """Le contenu visible d'une notion : son en-tête, puis chacune de ses étapes."""
    steps = walkthrough.steps()
    parts = [f"## {walkthrough.topicHeading()}", ""]
    parts += [step_content(step, walkthrough.stepPosition(index), walkthrough.classHeaders())
              for index, step in enumerate(steps)]
    return "\n".join(parts)


def caption_text(caption: QImageCaption) -> str:
    """La légende d'une image, en Markdown : ses sections, une par ligne."""
    lines = [html_to_text(part) for part in (caption.title, caption.author, caption.source, caption.note) if part]
    return "Image d'illustration :\n\n" + "\n".join(f"> {line}  " for line in lines)


def chapter_content(introduction: QChapterIntroTab) -> str:
    """Le contenu visible de la page d'introduction d'un chapitre."""
    toc = "\n".join(f"- {title}" for title in introduction.topicTitles())
    content = f"# {introduction.chapterTitle()}\n\n{html_to_text(introduction.introduction())}\n\n" \
              f"Dans ce chapitre :\n\n{toc}\n"
    caption = introduction.imageCaption()
    if caption is not None:
        content += f"\n{caption_text(caption)}\n"
    return content


def synthesis_content(page: QChapterSynthesisPage) -> str:
    """Le contenu visible de la page de synthèse d'un chapitre."""
    caption = cast(QImageCaption, page.imageCaption())  # a synthesis always has its image
    return (f"# {QChapterSynthesisPage.Title} : {page.chapterTitle()}\n\n"
            f"{caption_text(caption)}\n\n"
            f"{html_to_text(page.synthesis())}\n")


def introduction_content(page: QIntroductionPage) -> str:
    """Le contenu visible de la page « Introduction »."""
    content = f"# {QIntroductionPage.Title}\n\n{html_to_text(page.hook())}\n\n"
    caption = page.imageCaption()
    if caption is not None:
        content += f"{caption_text(caption)}\n\n"
    return content + f"{_headings_to_markdown(page.html())}\n"


def prerequisites_content(page: QPrerequisitesPage) -> str:
    """Le contenu visible de la page « Prérequis »."""
    return f"# {QPrerequisitesPage.Title}\n\n{html_to_text(QPrerequisitesPage.Introduction)}\n\n" \
           f"{html_to_text(page.prerequisitesHtml())}\n"


def glossary_content(glossary: QGlossaryPage) -> str:
    """Le contenu visible de la page « Glossaire »."""
    return f"# {QGlossaryPage.Title}\n\n{html_to_text(glossary.glossary())}\n"


def application_content(window: QWalkthroughWindow, topic_number: str = "all") -> str:
    """Le contenu visible de toute l'application, d'une seule notion (ex. « 1.3 »), ou d'une synthèse (« 2.S »).

    Dans l'ordre de l'arbre : l'introduction, les chapitres, leurs notions
    et leur synthèse, puis les annexes.
    """
    parts: list[str] = []
    introduction_item = window.introductionItem()
    if topic_number == "all" and introduction_item is not None:
        introduction_page = window.pageOf(introduction_item)
        assert isinstance(introduction_page, QIntroductionPage)
        parts.append(introduction_content(introduction_page))
    for chapter_number, chapter_item in enumerate(window.chapterItems(), start=1):
        chapter_page = window.pageOf(chapter_item)
        assert isinstance(chapter_page, QChapterIntroTab)
        if topic_number == "all":
            parts.append(chapter_content(chapter_page))
        for topic_item in window.topicItems(chapter_item):
            if topic_number in ("all", topic_item.text(0).split(" ", 1)[0]):
                # A topic page holds its walkthrough, checked by the window when it added the topic.
                walkthrough: QStepWalkthrough = getattr(window.pageOf(topic_item), "walkthrough")
                parts.append(topic_content(walkthrough))
        synthesis_item = window.synthesisItem(chapter_item)
        if synthesis_item is not None and topic_number.upper() in ("ALL", f"{chapter_number}.S"):
            synthesis_page = window.pageOf(synthesis_item)
            assert isinstance(synthesis_page, QChapterSynthesisPage)
            parts.append(synthesis_content(synthesis_page))
    prerequisites_item = window.prerequisitesItem()
    if topic_number == "all" and prerequisites_item is not None:
        prerequisites_page = window.pageOf(prerequisites_item)
        assert isinstance(prerequisites_page, QPrerequisitesPage)
        parts.append(prerequisites_content(prerequisites_page))
    glossary_item = window.glossaryItem()
    if topic_number == "all" and glossary_item is not None:
        glossary_page = window.pageOf(glossary_item)
        assert isinstance(glossary_page, QGlossaryPage)
        parts.append(glossary_content(glossary_page))
    if not parts:
        raise ValueError(f"no topic numbered {topic_number!r}")
    return with_diagram_texts("\n".join(parts), diagram_texts())


# Follows an image that no source turns into text: the reviewer reads this document, never the images.
FIGURE_WITHOUT_TEXT_NOTICE = ("**Figure sans texte** : aucune source ne donne le contenu de cette image. "
                              "Ce document n'en montre que le lien.")


def diagram_texts() -> dict[str, str]:
    """Le texte de chaque diagramme connu, par le chemin de ses images, claire et sombre.

    Les sources sont les modules chargés de `learning_app` qui définissent
    `DIAGRAMS` et `uml_diagram` : ceux qu'une application importe pour
    construire ses pages.
    """
    prefix = cast(str, __package__).rsplit(".", 1)[0] + "."  # always set: this module lives in a package
    texts: dict[str, str] = {}
    for name, module in list(sys.modules.items()):
        names = getattr(module, "DIAGRAMS", None)
        build = getattr(module, "uml_diagram", None)
        if not name.startswith(prefix) or not isinstance(names, Mapping) or not callable(build):
            continue
        for diagram_name in cast(Mapping[str, object], names):
            diagram = build(diagram_name)
            if isinstance(diagram, QStepWalkthrough.Diagram):
                for path in (diagram.light, diagram.dark):
                    texts[_path_key(str(path))] = diagram.text
    return texts


def with_diagram_texts(content: str, texts: Mapping[str, str]) -> str:
    """Remplace chaque image de diagramme du Markdown par son texte, tiré de *texts* (voir `diagram_texts`).

    L'image devient un bloc cité, comme le diagramme d'une étape. Une image
    absente de *texts* garde son lien, suivi de `FIGURE_WITHOUT_TEXT_NOTICE`.
    """
    def replace(match: re.Match[str]) -> str:
        text = texts.get(_path_key(match.group(1)))
        if text is None:
            return f"{match.group(0)}\n\n> {FIGURE_WITHOUT_TEXT_NOTICE}"
        return "\n".join(["> Le diagramme, en texte :", ">", "> ```text",
                          *(f"> {line}".rstrip() for line in text.splitlines()), "> ```"])

    return re.sub(r"!\[figure\]\(([^)\s]+)\)", replace, content)


def text_only(content: str) -> str:
    """Remplace chaque bloc de code du Markdown par une ligne de métadonnées.

    Ex. : « [code : 12 lignes ; définit `drawHouse`] ». Le code en ligne
    (entre accents graves simples) reste : il fait partie de la phrase.
    """
    return re.sub(r"^```[a-z]*\n(.*?)^```$", _code_summary, content, flags=re.DOTALL | re.MULTILINE)


def main(arguments: list[str] | None = None) -> int:
    """Point d'entrée de la ligne de commande : écrit le contenu visible demandé."""
    parser = argparse.ArgumentParser(description="Contenu visible d'une application d'apprentissage.")
    parser.add_argument("application", help="nom du dossier de l'application dans learning_app (ex. qpainter)")
    parser.add_argument("topic", nargs="?", default="all",
                        help="numéro de notion (ex. 1.3), synthèse d'un chapitre (ex. 2.S), ou all")
    parser.add_argument("-o", "--output", help="fichier de sortie (sinon la sortie standard)")
    parser.add_argument("--text-only", action="store_true", help="remplacer le code par ses métadonnées")
    options = parser.parse_args(arguments)

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    _app = QApplication.instance() or QApplication(sys.argv[:1])
    build_window = importlib.import_module(f"..{options.application}.main", __package__).buildWindow
    content = application_content(build_window(), options.topic)
    if options.text_only:
        content = text_only(content)
    if options.output:
        with open(options.output, "w", encoding="utf-8") as file:
            file.write(content)
    else:
        cast(io.TextIOWrapper, sys.stdout).reconfigure(encoding="utf-8")  # the console's text stream
        print(content)
    return 0


# ====== Privé ======

def _headings_to_markdown(fragment: str) -> str:
    """Comme `html_to_text`, en gardant les titres de section `<h3>` comme titres Markdown."""
    text = html_to_text(re.sub(r"<h3>(.*?)</h3>", r"<p>## \1</p>", fragment, flags=re.DOTALL))
    return re.sub(r"\n{3,}", "\n\n", text)


def _path_key(address: str) -> str:
    """Le chemin d'une image, sous une forme comparable : adresse `file:` ou chemin, casse et séparateurs normalisés."""
    if address.startswith("file:"):
        address = QUrl(address).toLocalFile()
    return os.path.normcase(os.path.normpath(address))


def _code_summary(match: re.Match[str]) -> str:
    lines = [line for line in match.group(1).splitlines() if line.strip()]
    names = re.findall(r"^\s*(?:def|class)\s+(\w+)", match.group(1), flags=re.MULTILINE)
    summary = f"[code : {len(lines)} ligne{'s' if len(lines) > 1 else ''}"
    if names:
        summary += " ; définit " + ", ".join(f"`{name}`" for name in names)
    return summary + "]"


if __name__ == "__main__":
    sys.exit(main())
