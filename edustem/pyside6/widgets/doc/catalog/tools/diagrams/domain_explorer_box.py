"""L'UML de la fiche ``q_domain_explorer_box.md`` : `QDomainExplorerBox` et ses liaisons.

L'explorateur est montré en entier, ses quatre énumérations à sa droite. Le diagramme omet les
méthodes de deux d'entre elles, `AnimationMode.action` et `Action.animationMode`, qui relient un
mode à son bouton.

`QDomainBinding` est un extrait : ses trois fonctions abstraites, celles qu'une classe dérivée
fournit, et sa valeur par défaut. Montrée en entier, elle serait trop large pour que ses douze
liaisons s'y rattachent : sous une base large, le cadre trace des flèches droites, qui
traverseraient les liaisons des rangées du dessus. Étroit, l'extrait reçoit toutes les flèches par
un tronc commun, comme un ensemble de généralisations. Pour la même raison, le diagramme omet sa
base, `QAbstractObject` (``core/q_abstract_object``). Le site documentaire garde le détail.

Les liaisons sont réduites à leur nom, deux par rangée, de part et d'autre du tronc. Celles des
widgets de Qt sont dans le module de l'explorateur ; celles des widgets d'edustem, dans leur propre
module, sous lui.
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import (
    ELLIPSIS, SPAN, UmlClass, UmlDiagram, UmlEdge, enumeration_class, external_class, frames_gap, name_only,
)

from . import edustem_frames

EXPLORER = UmlClass("QDomainExplorerBox", "widget", compartments=(
    ("constantes", (
        "{static} + DefaultMarkerCount : int = 3 {readOnly}",
        "{static} + DefaultButtonWidth : int = 18 {readOnly}",
        "{static} + MinimumButtonWidth : int = 16 {readOnly}",
        "{static} + RecommendedButtonWidthRange : tuple[int, int] = (16, 24) {readOnly}",
    )),
    ("signaux", (
        "+ markerActivated : Signal(int)",
        "+ positionRequested : Signal(float)",
        "+ triggered : Signal(Action)",
        "+ animationStepped : Signal(AnimationMode)",
        "+ animationStateChanged : Signal(AnimationState)",
        "+ speedFactorChanged : Signal(float)",
        "+ collapsedChanged : Signal(bool)",
    )),
    ("construction", ("+ __init__(parent : QWidget | None = None)",)),
    ("repères", (
        "+ markerCount() : int {query}",
        "+ setMarkerCount(count : int)",
        "+ markerPosition(index : int) : float {query}",
        "+ isMarkerVisible(index : int) : bool {query}",
        "+ setMarkerVisible(index : int, visible : bool)",
        "+ isMarkerEnabled(index : int) : bool {query}",
        "+ setMarkerEnabled(index : int, enabled : bool)",
        "+ markerToolTip(index : int) : str {query}",
        "+ setMarkerToolTips(toolTips : Sequence[str])",
        "+ resetMarkerToolTips()",
        "+ activateMarker(index : int)",
    )),
    ("actions", (
        "+ isActionVisible(action : Action) : bool {query}",
        "+ setActionVisible(action : Action, visible : bool)",
        "+ isActionEnabled(action : Action) : bool {query}",
        "+ setActionEnabled(action : Action, enabled : bool)",
        "+ actionToolTip(action : Action) : str {query}",
        "+ setActionToolTip(action : Action, text : str)",
        "+ resetActionToolTips()",
        "+ activateAction(action : Action)",
    )),
    ("animation", (
        "+ animationState() : AnimationState {query}",
        "+ animationMode() : AnimationMode | None {query}",
        "+ startAnimation(mode : AnimationMode) : bool",
        "+ stopAnimation()",
        "+ stepInterval() : float {query}",
        "+ setStepInterval(ms : float)",
        "+ speedFactor() : float {query}",
        "+ setSpeedFactor(factor : float)",
        "+ speedFactorStep() : float {query}",
        "+ setSpeedFactorStep(step : float)",
        "+ speedFactorRange() : tuple[float, float] {query}",
        "+ setSpeedFactorRange(minimum : float, maximum : float)",
    )),
    ("pilote et suiveurs", (
        "+ leader() : QDomainExplorerBox | None {query}",
        "+ isLeader() : bool {query}",
        "+ isFollower() : bool {query}",
        "+ followers() : list[QDomainExplorerBox] {query}",
        "+ addFollower(follower : QDomainExplorerBox)",
        "+ removeFollower(follower : QDomainExplorerBox)",
    )),
    ("liaison", (
        "+ binding() : QDomainBinding[object, Any] | None {query}",
        "+ setBinding(binding : QDomainBinding[object, Any] | None)",
    )),
    ("repliement et dimensions", (
        "+ isCollapsible() : bool {query}",
        "+ setCollapsible(collapsible : bool)",
        "+ isCollapsed() : bool {query}",
        "+ setCollapsed(collapsed : bool)",
        "+ collapseButtonPosition() : CollapseButtonPosition {query}",
        "+ setCollapseButtonPosition(position : CollapseButtonPosition)",
        "+ preferredWidth() : int | None {query}",
        "+ setPreferredWidth(width : int | None)",
        "+ buttonWidth() : int {query}",
        "+ setButtonWidth(width : int | None)",
        "+ markerWidth() : int {query}",
        "+ setMarkerWidth(width : int | None)",
    )),
))

# The contract, in extract: the three functions a derived class provides, and its default value. The
# extract stays narrow, so that every binding joins it by the shared trunk under it.
DOMAIN_BINDING = UmlClass("QDomainBinding", "support", abstract=True, template="T, V = int", compartments=(
    ("", (
        "{abstract} + index() : int {query}",
        "{abstract} + setIndex(index : int)",
        "{abstract} + size() : int {query}",
        "+ defaultValue() : V {query}",
        "+ setDefaultValue(value : V)",
        "+ resetToDefault()",
        ELLIPSIS,
    )),
))


def _binding(name: str) -> UmlClass:
    """Une liaison concrète, réduite à son nom."""
    return name_only(UmlClass(name, "support"))


ANIMATION_MODE = enumeration_class("AnimationMode", ("Wrap = 1", "Bounce = 2"), "widget")
ANIMATION_STATE = enumeration_class("AnimationState", ("Idle = 1", "Running = 2"), "widget")
ACTION = enumeration_class("Action", ("ResetToDefault = 1", "Randomize = 2", "AnimWrap = 3", "AnimBounce = 4"),
                           "widget")
COLLAPSE_BUTTON_POSITION = enumeration_class("CollapseButtonPosition", ("Left = 1", "Right = 2"), "widget")

# The bindings declared with the explorer (by callables, for the widgets of Qt); those of edustem, in their own.
QT_BINDINGS = (
    ("QCallbackDomainBinding", "QSliderDomainBinding"),
    ("QDoubleSpinBoxDomainBinding", "QSpinBoxDomainBinding"),
    ("QComboBoxDomainBinding", "QListViewDomainBinding"),
    ("QCurrentIndexDomainBinding", "QButtonDomainBinding"),
    ("QButtonGroupDomainBinding", None),
)
EDUSTEM_BINDINGS = (
    ("QRealSliderDomainBinding", "QSliderSpinBoxDomainBinding"),
    ("QRangeDomainBinding", None),
)


def _rows(pairs: tuple[tuple[str, str | None], ...]) -> tuple[tuple[UmlClass | None, ...], ...]:
    """Les rangées de liaisons : deux par rangée, de part et d'autre du tronc."""
    return tuple((_binding(left), None, None if right is None else _binding(right)) for left, right in pairs)


_NAMES = [name for pairs in (QT_BINDINGS, EDUSTEM_BINDINGS) for pair in pairs for name in pair if name]

DIAGRAM = UmlDiagram(
    "q_domain_explorer_box",
    rows=(
        (external_class("QWidget", "PySide6.QtWidgets"), SPAN, None),
        (EXPLORER, SPAN, (ANIMATION_MODE, ANIMATION_STATE, ACTION, COLLAPSE_BUTTON_POSITION)),
        (DOMAIN_BINDING, SPAN, SPAN),
        *_rows(QT_BINDINGS),
        *_rows(EDUSTEM_BINDINGS),
    ),
    edges=(
        UmlEdge("inherit", "QDomainExplorerBox", "QWidget"),
        UmlEdge("nest", "AnimationMode", "QDomainExplorerBox"),
        UmlEdge("nest", "AnimationState", "QDomainExplorerBox"),
        UmlEdge("nest", "Action", "QDomainExplorerBox"),
        UmlEdge("nest", "CollapseButtonPosition", "QDomainExplorerBox"),
        # setBinding() makes the binding a child of the box, which deletes the one before: a composition (T-310).
        UmlEdge("compose", "QDomainExplorerBox", "QDomainBinding", source_multiplicity="1",
                target_multiplicity="0..1"),
        *(UmlEdge("inherit", name, "QDomainBinding") for name in _NAMES),
    ),
    grid=True,
    # The bindings as wide as their column: their lines leave from the same two abscissas.
    uniform=True,
    legend=True,
    # Under the base: three tabs open, then the arrow; under the bindings of Qt, the module closes and the
    # modules of the bindings of edustem open, one row each.
    row_gaps=(frames_gap(0, 3, 22.0), None, None, None, None, None, None,
              frames_gap(1, 1, 22.0), frames_gap(1, 1, 22.0)),
    packages=edustem_frames(
        ("widgets", (
            ("q_domain_explorer_box", (
                "QDomainExplorerBox", "AnimationMode", "AnimationState", "Action", "CollapseButtonPosition",
                "QDomainBinding", *(name for pair in QT_BINDINGS for name in pair if name))),
            ("q_real_slider_domain_binding", ("QRealSliderDomainBinding",)),
            ("q_slider_spin_box_domain_binding", ("QSliderSpinBoxDomainBinding",)),
            ("q_range_domain_binding", ("QRangeDomainBinding",)),
        )),
    ),
)

DESCRIPTION = ("QDomainExplorerBox hérite de QWidget et déclare quatre énumérations : AnimationMode, AnimationState, "
               "Action et CollapseButtonPosition. Il possède sa liaison, un QDomainBinding, classe abstraite et "
               "générique en T et V, montrée en extrait par ses trois fonctions abstraites et sa valeur par défaut. "
               "Douze liaisons en héritent : QCallbackDomainBinding, faite de fonctions, et celles des widgets de Qt, "
               "dans le même module ; QRealSliderDomainBinding, QSliderSpinBoxDomainBinding et QRangeDomainBinding, "
               "chacune dans son propre module.")
