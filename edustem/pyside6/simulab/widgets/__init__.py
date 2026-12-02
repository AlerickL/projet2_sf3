"""Couche ``widgets`` du moteur de simulation : le panneau de commande, la vue de base et Simulab.

Le panneau de commande (`QSimulationControlPanel`) pilote un moteur, et la
vue de base (`QSimulationView`) dessine ses instantanés. Simulab est une
application à onglets, une simulation par onglet : sa fenêtre
(`QSimulabWindow`) range les panneaux de simulation (`QSimulationPanel`),
chacun sous son en-tête, dans ses onglets (`QSimulationTabWidget`), et
branche un seul panneau de commande sur l'onglet courant. Un panneau dérive
de `QSimulationPanel` ; ses tests dérivent de `PanelTestCase`, qui le
vérifie par `checkPanel`. Ses infobulles s'écrivent par `panelToolTip`. L'icône
de Simulab est ``assets/simulab.svg``.

Réexporte ce qu'une application importe, pour un seul import court.
"""

from .panel_check import checkPanel, checkPanelCost
from .panel_test_case import PanelTestCase
from .panel_tool_tip import panelToolTip
from .q_simulab_window import QSimulabWindow
from .q_simulation_control_panel import QSimulationControlPanel
from .q_simulation_panel import QSimulationPanel
from .q_simulation_view import QSimulationView

__all__ = ["PanelTestCase", "QSimulabWindow", "QSimulationControlPanel", "QSimulationPanel", "QSimulationView",
           "checkPanel", "checkPanelCost", "panelToolTip"]
