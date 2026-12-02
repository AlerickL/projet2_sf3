# Simulab : les changements

Depuis le kit distribué le 2026-11-27. La liste couvre le cœur de Simulab, ses widgets et le pendule du kit. Les exemples de Simulab ont aussi changé, mais n'y sont pas listés. `+` ajout, `-` retrait, `#` modification, `# ancien → nouveau` renommage ; le détail est dans la [page Simulab](https://claude.ai/artifact/BdHkwZQNE3c3PTN6W8zshL#accueil).

```diff
# Simulation[S] → Simulation[S, P = None]
+ Simulation.__init__
+ Simulation.parameters
+ Simulation.engineConfig
# Simulation.frozen_state → frozenState

# Snapshot[S] → Snapshot[S, P = None]
+ Snapshot.parameters
# Snapshot.step_count → stepCount
# Snapshot.steps_per_second → stepsPerSecond
# Snapshot.compute_load → computeLoad
# Snapshot.copy_load → copyLoad

+ DeliveryPolicy

+ EngineConfig
+ EngineConfig.speed
+ EngineConfig.tickPeriod
+ EngineConfig.deliveryPeriod
+ EngineConfig.deliveryPolicy
+ EngineConfig.DefaultDeliveryPeriod

# frozen_copy → frozenCopy
+ needsReset
+ parametersToDict
+ parametersFromDict

+ QSimulationEngine.tickOnce
+ QSimulationEngine.droppedTime
+ QSimulationEngine.config
+ QSimulationEngine.setConfig
+ QSimulationEngine.defaultConfig
+ QSimulationEngine.restoreDefaultConfig
# QSimulationEngine.settingsChanged → configChanged
# QSimulationEngine.configChanged
+ QSimulationEngine.parameters
+ QSimulationEngine.setParameters
+ QSimulationEngine.changeParameters
+ QSimulationEngine.defaultParameters
+ QSimulationEngine.restoreDefaultParameters
+ QSimulationEngine.parametersChanged
+ QSimulationEngine.restoreDefaults

+ QThreadLoadMeter

# SnapshotMailbox.put
# SnapshotMailbox.take_with_reset → takeWithReset

# check_simulation → checkSimulation
# checkSimulation
# SIMULATION_RULES → SimulationRules
# SimulationRules

# install_translations → installTranslations
# SIMULATION_TRANSLATION → SimulationTranslation

+ QSimulationPanel.showParameters
# QSimulationPanel.exportParameters
# QSimulationPanel.importParameters
+ QSimulationPanel.exportView
+ QSimulationPanel.importView
+ QSimulationPanel.exportExperiment
+ QSimulationPanel.importExperiment
+ QSimulationPanel.ExperimentFormat
+ QSimulationPanel.ExperimentVersion

+ QSimulationControlPanel.tickOnce
+ QSimulationControlPanel.restoreDefaults
+ QSimulationControlPanel.defaultsRestored
# QSimulationControlPanel.showSettings → showConfig
# QSimulationControlPanel.showConfig
+ QSimulationControlPanel.ColorRole.OtherWork

# QSimulabWindow.Command.ImportParameters
# QSimulabWindow.Command.ExportParameters
# QSimulabWindow.Command.RestoreDefaultParameters → RestoreDefaults
# QSimulabWindow.Command.RestoreDefaults
+ QSimulabWindow.Command.Tick

# check_panel → checkPanel
# checkPanel
+ checkPanelCost

# PanelTestCase.assert_follows_contract → assertFollowsContract
# PanelTestCase.assertFollowsContract
# PanelTestCase.wait_until → waitUntil
# PanelTestCase.waitUntil
+ PanelTestCase.warnAboutCost

+ panelToolTip
+ toolTipBounds

- ChainPendulum
- ChainPendulumState
- ChainPendulumHistory
- CHAIN_PENDULUM_TRANSLATION
- QChainPendulumPanel
- QChainPendulumView

+ Pendulum
+ PendulumParameters
+ PendulumState
+ PendulumHistory
+ PendulumTranslation
+ QPendulumPanel
+ QPendulumView
```
