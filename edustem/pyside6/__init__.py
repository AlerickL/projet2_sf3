"""La bibliothèque PySide6 d'edustem, et les réexports de ses classes publiques.

Le paquet réexporte les classes publiques de ses couches, pour un import
court : ``from edustem.pyside6 import QColorEdit``. Les projets déjà
distribués s'en servent, et ces imports doivent continuer à fonctionner.

Les réexports de la couche ``core`` sont faits d'emblée : ses modules
n'importent que ``QtCore``. Ceux de la couche ``widgets`` sont paresseux
(PEP 562). Le module source d'un nom n'est importé qu'à la première
demande de ce nom. Sans cela, tout import sous ``edustem.pyside6``
chargerait ``QtGui`` et ``QtWidgets``, même celui d'une couche ``core``,
comme ``edustem.pyside6.simulation.core``. Une couche ``core`` ne
tiendrait alors sa promesse (``QtCore`` seul) que module par module.

Un nom réexporté désigne le même objet que dans son module source. Un
nouveau réexport de ``widgets`` s'ajoute à ``__all__``, à la table
``_LAZY_EXPORTS`` et au bloc ``TYPE_CHECKING``, qui sert aux éditeurs et
aux vérificateurs de types. Le test
``edustem/pyside6/tests/test_package_reexports.py`` vérifie l'accord des
trois.
"""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING

from .core.q_abstract_object import QAbstractObject
from .core.q_interval_format import QIntervalFormat

if TYPE_CHECKING:
    from .widgets.q_abstract_widget import QAbstractWidget
    from .widgets.q_color_box import QColorBox
    from .widgets.q_color_edit import QColorEdit
    from .widgets.q_domain_explorer_box import (QButtonDomainBinding, QButtonGroupDomainBinding,
                                                QCallbackDomainBinding, QComboBoxDomainBinding,
                                                QCurrentIndexDomainBinding, QDomainExplorerBox,
                                                QDoubleSpinBoxDomainBinding, QListViewDomainBinding,
                                                QSliderDomainBinding, QSpinBoxDomainBinding)
    from .widgets.q_latex_label import QLatexLabel
    from .widgets.q_python_code_view import QPythonCodeView
    from .widgets.q_range_domain_binding import QRangeDomainBinding
    from .widgets.q_range_slider import QRangeSlider, QRealRangeSlider
    from .widgets.q_range_slider_spin_box import QRangeSliderSpinBox, QRealRangeSliderSpinBox
    from .widgets.q_range_spin_box import QRangeSpinBox, QRealRangeSpinBox
    from .widgets.q_real_slider import QRealDial, QRealScrollBar, QRealSlider
    from .widgets.q_real_slider_domain_binding import QRealSliderDomainBinding
    from .widgets.q_screen_color_picker import EyedropperButton, QScreenColorPicker
    from .widgets.q_slider_spin_box import QRealSliderSpinBox, QSliderSpinBox
    from .widgets.q_slider_spin_box_domain_binding import QSliderSpinBoxDomainBinding
    from .widgets.q_state_indicator_bar import QStateIndicatorBar, QStateSet

# Lazy re-exports: public name -> source module, relative to this package.
_LAZY_EXPORTS: dict[str, str] = {
    "QAbstractWidget": ".widgets.q_abstract_widget",
    "QColorBox": ".widgets.q_color_box",
    "QColorEdit": ".widgets.q_color_edit",
    "QLatexLabel": ".widgets.q_latex_label",
    "QPythonCodeView": ".widgets.q_python_code_view",
    "QScreenColorPicker": ".widgets.q_screen_color_picker",
    "EyedropperButton": ".widgets.q_screen_color_picker",
    "QRangeSlider": ".widgets.q_range_slider",
    "QRealRangeSlider": ".widgets.q_range_slider",
    "QRangeSpinBox": ".widgets.q_range_spin_box",
    "QRealRangeSpinBox": ".widgets.q_range_spin_box",
    "QRangeSliderSpinBox": ".widgets.q_range_slider_spin_box",
    "QRealRangeSliderSpinBox": ".widgets.q_range_slider_spin_box",
    "QRealSlider": ".widgets.q_real_slider",
    "QRealScrollBar": ".widgets.q_real_slider",
    "QRealDial": ".widgets.q_real_slider",
    "QSliderSpinBox": ".widgets.q_slider_spin_box",
    "QRealSliderSpinBox": ".widgets.q_slider_spin_box",
    "QDomainExplorerBox": ".widgets.q_domain_explorer_box",
    "QCallbackDomainBinding": ".widgets.q_domain_explorer_box",
    "QSliderDomainBinding": ".widgets.q_domain_explorer_box",
    "QButtonDomainBinding": ".widgets.q_domain_explorer_box",
    "QComboBoxDomainBinding": ".widgets.q_domain_explorer_box",
    "QListViewDomainBinding": ".widgets.q_domain_explorer_box",
    "QSpinBoxDomainBinding": ".widgets.q_domain_explorer_box",
    "QDoubleSpinBoxDomainBinding": ".widgets.q_domain_explorer_box",
    "QCurrentIndexDomainBinding": ".widgets.q_domain_explorer_box",
    "QButtonGroupDomainBinding": ".widgets.q_domain_explorer_box",
    "QRealSliderDomainBinding": ".widgets.q_real_slider_domain_binding",
    "QSliderSpinBoxDomainBinding": ".widgets.q_slider_spin_box_domain_binding",
    "QRangeDomainBinding": ".widgets.q_range_domain_binding",
    "QStateIndicatorBar": ".widgets.q_state_indicator_bar",
    "QStateSet": ".widgets.q_state_indicator_bar",
}

# Explicit public API for the edustem.pyside6 module
__all__ = [
    "QAbstractObject",
    "QIntervalFormat",
    "QAbstractWidget",
    "QColorBox",
    "QColorEdit",
    "QLatexLabel",
    "QPythonCodeView",
    "QScreenColorPicker",
    "EyedropperButton",
    "QRangeSlider",
    "QRealRangeSlider",
    "QRangeSpinBox",
    "QRealRangeSpinBox",
    "QRangeSliderSpinBox",
    "QRealRangeSliderSpinBox",
    "QRealSlider",
    "QRealScrollBar",
    "QRealDial",
    "QSliderSpinBox",
    "QRealSliderSpinBox",
    "QDomainExplorerBox",
    "QCallbackDomainBinding",
    "QSliderDomainBinding",
    "QButtonDomainBinding",
    "QComboBoxDomainBinding",
    "QListViewDomainBinding",
    "QSpinBoxDomainBinding",
    "QDoubleSpinBoxDomainBinding",
    "QCurrentIndexDomainBinding",
    "QButtonGroupDomainBinding",
    "QRealSliderDomainBinding",
    "QSliderSpinBoxDomainBinding",
    "QRangeDomainBinding",
    "QStateIndicatorBar",
    "QStateSet",
]


def __getattr__(name: str) -> object:
    """Rend un nom réexporté de ``widgets``, en important son module source à la première demande.

    L'objet est ensuite gardé dans le paquet : les demandes suivantes ne
    passent plus par cette fonction. Un nom inconnu lève ``AttributeError``,
    comme pour tout module.
    """
    source = _LAZY_EXPORTS.get(name)
    if source is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(importlib.import_module(source, __name__), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """Les noms du paquet, réexports paresseux compris, même avant leur première demande."""
    return sorted(set(globals()) | set(__all__))
