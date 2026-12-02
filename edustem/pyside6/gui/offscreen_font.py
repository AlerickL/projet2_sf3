"""La police d'interface de Windows, pour les captures faites sans affichage.

Un outil de capture tourne souvent sous la plateforme ``offscreen``. Elle n'a
pas de police système à elle. Avec ``QT_QPA_FONTDIR=C:\\Windows\\Fonts``, sa
famille par défaut, « Sans Serif », se résout en Agency FB, une police
étroite. Un caractère absent de la police retombe aussi sur une police de
repli imprévue : le gluon U+2060 tombe sur Javanese Text, haute de 27 pixels
à 9 points. Une capture ne ressemble alors pas au rendu de Windows.

`use_windows_font` donne à l'application la police d'interface de Windows,
mesurée sous la plateforme native ``windows`` : Segoe UI, 9 points. Le repli
suit le premier lien de Segoe UI dans le registre de Windows (clé
``FontLink\\SystemLink``) : Tahoma, qui porte le gluon comme en natif. Les
liens suivants (MS UI Gothic, ...) ne sont pas chargés sous ``offscreen`` :
quelques symboles (▶, ✓, ★) gardent une police de repli autre qu'en natif.

Un outil de capture l'appelle juste après avoir créé l'application. Un test
ne l'appelle jamais : il doit rester indépendant de la police (T-351).

Dépendances locales : aucune.
"""

from __future__ import annotations

from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication

WINDOWS_FAMILIES = ("Segoe UI", "Tahoma")
WINDOWS_POINT_SIZE = 9


def use_windows_font() -> bool:
    """Donne à l'application la police d'interface de Windows, si elle tourne sans affichage.

    Ne fait rien sous une autre plateforme que ``offscreen`` : la plateforme
    native a déjà sa police. Ne fait rien non plus si Segoe UI manque, hors
    de Windows ou sans ``QT_QPA_FONTDIR`` : la police par défaut reste.

    Returns:
        ``True`` si la police de l'application a changé.
    """
    if QGuiApplication.platformName() != "offscreen" or WINDOWS_FAMILIES[0] not in QFontDatabase.families():
        return False
    font = QFont(WINDOWS_FAMILIES[0], WINDOWS_POINT_SIZE)
    font.setFamilies(list(WINDOWS_FAMILIES))
    QGuiApplication.setFont(font)
    return True
