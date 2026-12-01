"""L'UML de la fiche ``q_range_spin_box.md`` : `QRangeSpinBox`, `QRealRangeSpinBox`, leur base et `QIntervalFormat`.

La base générique porte toute l'interface, avec le type ``T`` des nombres, et son énumération.
Elle déclare ses quatre signaux typés comme des membres abstraits, et reprend sous son nom
l'énumération `CollisionMode` des curseurs à intervalle, que montre la fiche ``q_range_slider.md``.
Les deux classes concrètes fixent ``T`` et déclarent ces signaux ; la variante réelle ajoute les
décimales. Le diagramme omet dans les classes concrètes `textFromValue` et `valueFromText`, que
la base montre abstraits, et dans la base les redéfinitions de `QAbstractSpinBox`
(`interpretText`, `validate`, `stepBy`…).

`QIntervalFormat`, de la couche ``core``, est au-dessus de la base : sa flèche y monte sans
croiser les classes concrètes.
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import (
    SPAN, UmlClass, UmlDiagram, UmlEdge, enumeration_class, external_class, frames_gap,
)

from . import edustem_frames

BASE = UmlClass("QAbstractRangeSpinBox", "widget", abstract=True, template="T : (int, float)", compartments=(
    ("alias", ("{static} + CollisionMode : type[CollisionMode] = QAbstractRangeSlider.CollisionMode {readOnly}",)),
    ("signaux", (
        "+ textChanged : Signal(str)",
        "{abstract} + lowerValueChanged : Signal(T)",
        "{abstract} + upperValueChanged : Signal(T)",
        "{abstract} + rangeChanged : Signal(T, T)",
        "{abstract} + limitsChanged : Signal(T, T)",
    )),
    ("construction", ("+ __init__(parent : QWidget | None = None)",)),
    ("limites", (
        "+ minimum() : T {query}",
        "+ setMinimum(minimum : T)",
        "+ maximum() : T {query}",
        "+ setMaximum(maximum : T)",
        "+ limits() : tuple[T, T] {query}",
        "+ setLimits(minimum : T, maximum : T)",
    )),
    ("intervalle choisi", (
        "+ lowerValue() : T {query}",
        "+ setLowerValue(lower : T)",
        "+ upperValue() : T {query}",
        "+ setUpperValue(upper : T)",
        "+ range() : tuple[T, T] {query}",
        "+ setRange(lower : T, upper : T)",
    )),
    ("tout l'intervalle", (
        "+ length() : T {query}",
        "+ setLength(length : T)",
        "+ widenBy(steps : int)",
        "+ center() : float {query}",
        "+ moveCenter(center : float)",
        "+ moveLowerValue(lower : T)",
        "+ moveUpperValue(upper : T)",
        "+ shiftBy(steps : int)",
    )),
    ("pas", (
        "+ resolution() : T {query}",
        "+ singleStep() : T {query}",
        "+ setSingleStep(step : T)",
    )),
    ("rencontre des bornes", (
        "+ overlapAllowed() : bool {query}",
        "+ setOverlapAllowed(allowed : bool)",
        "+ collisionMode() : CollisionMode {query}",
        "+ setCollisionMode(mode : CollisionMode)",
    )),
    ("champ", (
        "+ prefix() : str {query}",
        "+ setPrefix(prefix : str)",
        "+ suffix() : str {query}",
        "+ setSuffix(suffix : str)",
        "+ intervalFormat() : QIntervalFormat {query}",
        "+ setIntervalFormat(intervalFormat : QIntervalFormat)",
        "+ cleanText() : str {query}",
        "+ textFromRange(lower : T, upper : T) : str {query}",
        "+ rangeFromText(text : str) : tuple[T, T] | None {query}",
        "{abstract} + textFromValue(value : T) : str {query}",
        "{abstract} + valueFromText(text : str) : T | None {query}",
    )),
    ("saisie et piste", (
        "+ isFreeEntryEnabled() : bool {query}",
        "+ setFreeEntryEnabled(enabled : bool)",
        "+ currentSection() : Section {query}",
        "+ setCurrentSection(section : Section)",
        "+ isTrackVisible() : bool {query}",
        "+ setTrackVisible(visible : bool)",
    )),
))

SECTION = enumeration_class("Section", ("Lower = 0", "Upper = 1"), "widget")

RANGE_SPIN_BOX = UmlClass("QRangeSpinBox", "widget", compartments=(
    ("signaux", (
        "+ lowerValueChanged : Signal(int)",
        "+ upperValueChanged : Signal(int)",
        "+ rangeChanged : Signal(int, int)",
        "+ limitsChanged : Signal(int, int)",
    )),
))

REAL_RANGE_SPIN_BOX = UmlClass("QRealRangeSpinBox", "widget", compartments=(
    ("signaux", (
        "+ lowerValueChanged : Signal(float)",
        "+ upperValueChanged : Signal(float)",
        "+ rangeChanged : Signal(float, float)",
        "+ limitsChanged : Signal(float, float)",
        "+ decimalsChanged : Signal(int)",
    )),
    ("construction", ("+ __init__(parent : QWidget | None = None)",)),
    ("décimales", (
        "+ decimals() : int {query}",
        "+ setDecimals(digits : int)",
    )),
))

INTERVAL_FORMAT = UmlClass("QIntervalFormat", "support", compartments=(
    ("construction", (
        '+ __init__(openingDelimiter : str = "[", closingDelimiter : str = "]", separator : str | None = None)',
    )),
    ("délimiteurs et séparateur", (
        "+ openingDelimiter() : str {query}",
        "+ setOpeningDelimiter(delimiter : str)",
        "+ closingDelimiter() : str {query}",
        "+ setClosingDelimiter(delimiter : str)",
        "+ separator() : str | None {query}",
        "+ setSeparator(separator : str)",
        "+ resetSeparator()",
        "+ isSeparatorAutomatic() : bool {query}",
        "+ separatorFor(locale : QLocale) : str {query}",
        "+ isValidFor(locale : QLocale) : bool {query}",
    )),
    ("écrire et lire", (
        "+ toString(lowerText : str, upperText : str, locale : QLocale) : str {query}",
        "+ structuredParts(text : str, locale : QLocale) : Parts | None {query}",
        "+ freeParts(text : str, locale : QLocale) : Parts | None {query}",
        "{static} + textFromNumber(value : float, locale : QLocale, decimals : int | None) : str",
        "{static} + numberFromText(text : str, locale : QLocale, decimals : int | None) : float | int | None",
        "{static} + isNumberCharacter(character : str, locale : QLocale) : bool",
    )),
))

PARTS = UmlClass("Parts", "support", compartments=(
    ("", (
        "+ lower : str {readOnly}",
        "+ upper : str {readOnly}",
        "+ centered : bool {readOnly}",
        "+ lowerSpan : tuple[int, int] {readOnly}",
        "+ upperSpan : tuple[int, int] {readOnly}",
    )),
))

DIAGRAM = UmlDiagram(
    "q_range_spin_box",
    # Three columns: the base of Qt alone in the first, so that its arrow passes left of the frames of core.
    rows=(
        (external_class("QAbstractSpinBox", "PySide6.QtWidgets"), None, None),
        (None, (PARTS, INTERVAL_FORMAT), SPAN),
        # The enumeration under the base, between the arrows of the two classes.
        ((BASE, SECTION), SPAN, SPAN),
        (RANGE_SPIN_BOX, SPAN, REAL_RANGE_SPIN_BOX),
    ),
    edges=(
        UmlEdge("inherit", "QAbstractRangeSpinBox", "QAbstractSpinBox"),
        UmlEdge("nest", "Parts", "QIntervalFormat"),
        # The box keeps its own copy of the format: a composition (T-310).
        UmlEdge("compose", "QAbstractRangeSpinBox", "QIntervalFormat", source_multiplicity="1",
                target_multiplicity="1"),
        UmlEdge("nest", "Section", "QAbstractRangeSpinBox"),
        UmlEdge("inherit", "QRangeSpinBox", "QAbstractRangeSpinBox", "T = int"),
        UmlEdge("inherit", "QRealRangeSpinBox", "QAbstractRangeSpinBox", "T = float"),
    ),
    grid=True,
    # Room for QIntervalFormat over the last two columns; the arrow of the base of Qt clear of the tabs.
    column_widths=(210.0, 150.0, None),
    uniform=True,
    legend=True,
    # Under the base of Qt: three tabs open; between the two layers, two frames close and two open.
    row_gaps=(frames_gap(0, 3, 22.0), frames_gap(2, 2, 22.0)),
    packages=edustem_frames(
        ("core", (("q_interval_format", ("QIntervalFormat", "Parts")),)),
        ("widgets", (("q_range_spin_box", ("QAbstractRangeSpinBox", "Section", "QRangeSpinBox", "QRealRangeSpinBox")),)),
    ),
)

DESCRIPTION = ("QAbstractRangeSpinBox, générique en T, hérite de QAbstractSpinBox ; elle porte toute l'interface, "
               "déclare l'énumération Section et reprend sous son nom l'énumération CollisionMode des curseurs à "
               "intervalle. Elle écrit son intervalle selon sa copie d'un QIntervalFormat, de edustem.pyside6.core, "
               "qui déclare "
               "le tuple nommé Parts. QRangeSpinBox fixe T à int, QRealRangeSpinBox à float ; chacune déclare les "
               "signaux de ses nombres, et la variante réelle ajoute les décimales.")
