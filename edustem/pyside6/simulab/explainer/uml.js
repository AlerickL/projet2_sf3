/*
 * The reference in UML: the public tools of the engine, drawn in SVG with the
 * tokens of the page (both themes). The reference is the synthesis of chapter 1
 * of the guide `simulab` (learning_app/simulab/uml_diagrams.py, whose
 * diagrams new/docs/uml also shows; T-179): its diagrams, its colours, its
 * notation. The section of the page follows its plan:
 *   - the map of the library: every class by its name, one column per section
 *     below (the contract and the snapshot share one), Simulab on the right
 *     (T-317), in three blocks from top to bottom (the fundamental classes
 *     under their bases, the nested enumerations, the utilities), no relation,
 *     with the legend of the colours;
 *   - the contract, the engine, the panel and the view: the classes in full,
 *     as in the guide, in the frames of their packages, as the paths of the
 *     imports: edustem.pyside6.simulab, core or widgets, then the module;
 *     then Simulab, with the members of the synthesis of chapter 4 of the
 *     guide, its commands and the test case of a panel, and the engine and
 *     the control panel by their names, owned as in its relations;
 *   - what the integrator writes, then the internal structure with all its
 *     relations, both proper to the page.
 * The notation follows the coding standard of the course (norme_de_codage.md,
 * annex 3), as the guide does: a property is an attribute marked «property»,
 * {readOnly} when it has no setter, as a constant; no decorator appears; a
 * class member is underlined, an abstract member is in italics, as the name
 * of an abstract class; {query} marks an operation that does not change the
 * object. An enumeration is marked «enumeration», the functions of a module
 * «utility». The one decorator shown: a frozen data class, @dataclass(frozen=True), is marked
 * «dataclass» above its name and {frozen=True} under it (T-309). A long list of members is split into named compartments (UML 2).
 * The colour of a class says its part of the library, as in the guide: the
 * contract, the snapshot, the engine, the control panel, the view, Simulab; the code of an
 * application in grey; a class of Qt, of Python or of another package of
 * edustem in a plain dashed outline (the legend says so, as the guide since
 * T-216). The internal classes of the engine (the
 * worker, the mailbox, the meters) take the colour of the engine.
 *
 * Where the code and the reference differ, the page follows the code: the panel
 * has zoneStyle(), setZoneStyle() and ZoneStyle (T-165 to T-169), which the
 * reference lacks (recorded in edustem/todo.md). content.test.js checks the
 * classes of the reference against the text of the SVG files of new/docs/uml,
 * and those of Simulab against the synthesis of chapter 4 of the guide.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.UmlDiagrams = factory();
}(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // ---------------------------------------------------------------- the classes
  // theme: the part of the library, its colour (Themes); ext: the module of an external class.
  // stereo: the stereotype above the name; properties: the properties under it, in braces. A frozen
  // data class, @dataclass(frozen=True), is «dataclass» {frozen=True}: the only decorator the
  // notation shows, by the decision of the teacher (T-309), as in the framework (frozen_data_class).
  // parts: the compartments, [name or null, members]; the first ones hold the attributes.
  // A member: optional flags {static} and {abstract}, the visibility, then the text.
  const Classes = {
    QObject: { ext: "PySide6.QtCore" },
    QThread: { ext: "PySide6.QtCore" },
    QWidget: { ext: "PySide6.QtWidgets" },
    ABC: { ext: "abc" },
    Enum: { ext: "enum" },
    Flag: { ext: "enum" },
    QSegmentedBar: { ext: "edustem.pyside6.widgets" },
    QAbstractWidget: { ext: "edustem.pyside6.widgets" },

    // P, the type of the parameters, None by default: a simulation without P has no parameters (T-670).
    Simulation: {
      theme: "contract", template: "S, P = None", abstract: true,
      parts: [
        [null, ["{abstract} + «property» dt : float {readOnly}", "+ «property» finished : bool {readOnly}"]],
        [null, [
          "+ __init__(parameters : P | None = None)",
          "{abstract} + reset()",
          "{abstract} + step()",
          "{abstract} + frozenState() : S {query}",
          "+ parameters() : P {query}",
          "+ engineConfig() : EngineConfig {query}",
        ]],
      ],
    },
    Snapshot: {
      theme: "snapshot", template: "S, P = None", stereo: "dataclass", properties: "frozen=True",
      parts: [[null, [
        "+ time : float {readOnly}",
        "+ stepCount : int {readOnly}",
        "+ dt : float {readOnly}",
        "+ state : S {readOnly}",
        "+ stepsPerSecond : float = 0.0 {readOnly}",
        "+ lagging : bool = False {readOnly}",
        "+ computeLoad : float = 0.0 {readOnly}",
        "+ copyLoad : float = 0.0 {readOnly}",
        "+ finished : bool = False {readOnly}",
        "+ parameters : P = None {readOnly}",
      ]]],
    },
    // The configuration of the engine and its flows of delivery, declared in core/simulation_contract.py, in
    // the colour of the engine they configure, as in the guide (T-670). QSimulationEngine.DeliveryPolicy is
    // another name of the enumeration.
    EngineConfig: {
      theme: "engine", stereo: "dataclass", properties: "frozen=True",
      parts: [
        [null, ["{static} + DefaultDeliveryPeriod : int = 16 {readOnly}"]],
        [null, [
          "+ speed : float = 1.0 {readOnly}",
          "+ tickPeriod : int = 0 {readOnly}",
          "+ deliveryPeriod : int = 16 {readOnly}",
          "+ deliveryPolicy : DeliveryPolicy = OnDemand {readOnly}",
        ]],
      ],
    },
    DeliveryPolicy: { theme: "engine", stereo: "enumeration", literals: ["Lockstep = 0", "Latest = 1", "OnDemand = 2"] },
    simulation_contract: {
      theme: "contract", stereo: "utility",
      parts: [[null, [
        "{static} + frozenCopy(array : np.ndarray) : np.ndarray",
        "{static} + periodForRate(hertz : float) : int",
        "{static} + parametersToDict(parameters : Any) : dict[str, object]",
        "{static} + parametersFromDict(parameters : P, values : Mapping[str, object]) : P",
        "{static} + needsReset(old : Any, new : Any) : bool",
      ]]],
    },
    simulation_check: {
      theme: "contract", stereo: "utility",
      parts: [[null, ["{static} + checkSimulation(simulation : Simulation[Any, Any], steps : int = 5, changes : Mapping[str, object] | None = None) : list[str]"]]],
    },
    SnapshotMailbox: {
      theme: "engine",
      parts: [[null, ["+ __init__()", "+ put(snapshot : Snapshot, *, afterReset : bool = False) : bool", "+ take() : Snapshot | None", "+ takeWithReset() : tuple[Snapshot | None, bool]", "+ clear()"]]],
    },
    WindowMeter: {
      theme: "engine",
      parts: [
        [null, ["+ «property» window : float {readOnly}", "+ «property» rate : float {readOnly}", "+ «property» load : float {readOnly}"]],
        [null, [
          "+ __init__(window : float = 0.5, clock : Callable[[], float] = time.perf_counter)",
          "+ restart()",
          "+ reset()",
          "+ add(busy : float, count : int = 1)",
        ]],
      ],
    },
    QSimulationEngine: {
      theme: "engine", template: "Sim : Simulation[Any, Any]",
      parts: [
        ["constants", ["{static} + DefaultDeliveryPeriod : int = 16 {readOnly}"]],
        ["signals", [
          "+ snapshotReady : Signal(Snapshot)",
          "+ runStateChanged : Signal(RunState)",
          "+ simulationReset : Signal()",
          "+ simulationFinished : Signal()",
          "+ errorOccurred : Signal(str)",
          "+ configChanged : Signal(EngineConfig)",
          "+ parametersChanged : Signal(object)",
          "+ shutDownChanged : Signal()",
        ]],
        ["construction and running state", [
          "+ __init__(simulation : Sim, parent : QObject | None = None, *, threaded : bool = True)",
          "+ runState() : RunState {query}",
          "+ errorMessage() : str {query}",
          "+ lastSnapshot() : Snapshot[Any] | None {query}",
          "+ isFinished() : bool {query}",
          "+ isThreaded() : bool {query}",
          "+ isShutDown() : bool {query}",
        ]],
        ["commands", ["+ start()", "+ pause()", "+ togglePause()", "+ stepOnce()", "+ tickOnce()", "+ reset()", "+ modify(modification : Callable[[Sim], object], *, reset : bool = False)", "+ shutdown()"]],
        ["configuration", [
          "+ config() : EngineConfig {query}",
          "+ setConfig(config : EngineConfig)",
          "+ defaultConfig() : EngineConfig {query}",
          "+ restoreDefaultConfig()",
          "+ speed() : float {query}",
          "+ setSpeed(factor : float)",
          "+ tickPeriod() : int {query}",
          "+ setTickPeriod(milliseconds : int)",
          "+ deliveryPeriod() : int {query}",
          "+ setDeliveryPeriod(milliseconds : int)",
          "+ deliveryPolicy() : DeliveryPolicy {query}",
          "+ setDeliveryPolicy(policy : DeliveryPolicy)",
        ]],
        ["parameters", [
          "+ parameters() : Any {query}",
          "+ setParameters(parameters : Any)",
          "+ changeParameters(**changes : object)",
          "+ defaultParameters() : Any {query}",
          "+ restoreDefaultParameters()",
          "+ restoreDefaults()",
        ]],
        ["measurements", ["+ deliveryRate() : float {query}", "+ deliveryLoad() : float {query}", "+ droppedTime() : float {query}"]],
      ],
    },
    RunState: { theme: "engine", stereo: "enumeration", literals: ["Stopped = 0", "Running = 1", "Error = 2"] },
    QSimulationWorker: { theme: "engine", visibility: "-" },
    // The load meter of the main thread (core/q_thread_load_meter.py, T-481): a public class of core, beside
    // the engine, in its colour, as the internal meters. Reading a measure starts its probe: the reads
    // change the object, and carry no {query}; isProbing() only looks.
    QThreadLoadMeter: {
      theme: "engine",
      parts: [
        ["constants", ["{static} + Window : float = 2.0 {readOnly}", "{static} + ProbeInterval : int = 10 {readOnly}"]],
        ["construction", [
          "+ __init__(parent : QObject | None = None, *, clock : Callable[[], float] = time.perf_counter, threadClock : Callable[[], float] | None = None)",
          "{static} + threadTime() : float",
          "{static} + forCurrentThread() : QThreadLoadMeter",
        ]],
        ["measurements", ["+ hasMeasure() : bool", "+ load() : float", "+ blockedRatio() : float", "+ longestBlock() : float", "+ isProbing() : bool {query}"]],
      ],
    },

    QSimulationControlPanel: {
      theme: "panel",
      parts: [
        ["constants", [
          "{static} + TickRates : tuple[int, ...] = (10, 30, 60, 120) {readOnly}",
          "{static} + DeliveryRates : tuple[int, ...] = (15, 30, 60) {readOnly}",
          "{static} + RefreshIntervalMs : int = 250 {readOnly}",
        ]],
        ["signals", ["+ speedEditorChanged : Signal(SpeedEditor)", "+ defaultsRestored : Signal()"]],
        ["construction, engine and view", [
          "+ __init__(parent : QWidget | None = None)",
          "+ __init__(engine : QSimulationEngine | None, parent : QWidget | None = None)",
          "+ engine() : QSimulationEngine | None {query}",
          "+ setEngine(engine : QSimulationEngine | None)",
          "+ view() : QSimulationView[Any] | None {query}",
          "+ setView(view : QSimulationView[Any] | None)",
        ]],
        ["panel settings", [
          "+ visibleBlocks() : Block {query}",
          "+ setVisibleBlocks(blocks : Block)",
          "+ detail() : Detail | None {query}",
          "+ setDetail(detail : Detail)",
          "+ visibleSettings() : Setting {query}",
          "+ setVisibleSettings(settings : Setting)",
          "+ speedEditor() : SpeedEditor {query}",
          "+ setSpeedEditor(editor : SpeedEditor)",
          "+ orientation() : Qt.Orientation {query}",
          "+ setOrientation(orientation : Qt.Orientation)",
          "+ zoneStyle() : ZoneStyle {query}",
          "+ setZoneStyle(style : ZoneStyle)",
          "+ compactGroups() : CompactGroup {query}",
          "+ setCompactGroups(groups : CompactGroup)",
          "+ isCompact() : bool {query}",
          "+ setCompact(compact : bool)",
          "+ color(role : ColorRole) : QColor {query}",
          "+ setColor(role : ColorRole, color : QColor)",
          "+ highLoadThreshold() : float {query}",
          "+ setHighLoadThreshold(threshold : float)",
          "+ refreshRate() : float {query}",
          "+ setRefreshRate(hertz : float)",
        ]],
        ["commands to the engine", ["+ togglePause()", "+ stepOnce()", "+ tickOnce()", "+ reset()", "+ restoreDefaults()", "+ applySpeed(factor : float)", "+ applyTickChoice(index : int)", "+ applyDeliveryChoice(index : int)"]],
        ["display", [
          "+ showRunState(runState : QSimulationEngine.RunState)",
          "+ showConfig(config : EngineConfig)",
          "+ showSnapshot(snapshot : Snapshot[Any])",
          "+ showError(message : str)",
          "+ countFrame(seconds : float)",
          "+ refreshMeasures()",
        ]],
      ],
    },
    Block: { theme: "panel", stereo: "enumeration", literals: ["Simulation = 1", "EffectiveSpeed = 2", "Loads = 4", "Rates = 8", "Configuration = 16", "ErrorTrace = 32"] },
    Detail: { theme: "panel", stereo: "enumeration", literals: ["Minimal = 0", "Partial = 1", "Extended = 2"] },
    Setting: { theme: "panel", stereo: "enumeration", literals: ["Speed = 1", "TickPeriod = 2", "DeliveryPeriod = 4"] },
    CompactGroup: { theme: "panel", stereo: "enumeration", literals: ["Bars = 1", "Details = 2", "Buttons = 4", "Spacing = 8"] },
    SpeedEditor: { theme: "panel", stereo: "enumeration", literals: ["SpinBox = 0", "Slider = 1", "Presets = 2"] },
    ColorRole: {
      theme: "panel", stereo: "enumeration",
      literals: ["Inactive = 0", "Stopped = 1", "Running = 2", "Lagging = 3", "Error = 4", "Compute = 5", "Copy = 6", "Slots = 7", "Drawing = 8", "OtherWork = 9", "NormalLoad = 10", "HighLoad = 11", "SaturatedLoad = 12"],
    },
    // Not in the reference, in the code (T-165 to T-169).
    ZoneStyle: { theme: "panel", stereo: "enumeration", literals: ["Headings = 0", "GroupBoxes = 1"] },

    QSimulationView: {
      theme: "view", template: "S", abstract: true,
      parts: [
        ["signals", ["+ framePainted : Signal(float)"]],
        [null, [
          "+ __init__(stateType : type[S], parent : QWidget | None = None)",
          "+ snapshot() : Snapshot[S] | None {query}",
          "+ showSnapshot(snapshot : Snapshot[Any])",
          "{abstract} + paintState(painter : QPainter, state : S)",
          "+ renderImage(size : QSize | None = None) : QImage",
          "# _fitInView(painter : QPainter, rect : QRectF, viewport : QRectF | None = None, margin : float = 0.0, yUp : bool = True) : float",
        ]],
        ["events", ["+ paintEvent(event : QPaintEvent)"]],
      ],
    },

    // Simulab (T-317), with the members of the synthesis of chapter 4 of the guide: the base of the
    // panels, in three kinds of methods (abstract, redefinable, provided), checkPanel(), the window as
    // a program uses it (the rest behind the ellipsis); then its commands and the test case of a panel
    // (T-315), which the synthesis does not draw.
    QMainWindow: { ext: "PySide6.QtWidgets" },
    TestCase: { ext: "unittest" },
    QSimulationPanel: {
      theme: "simulab", template: "Sim : Simulation[Any, Any]", abstract: true,
      parts: [
        ["constants", ["{static} + ExperimentFormat : str = \"simulab-experiment\" {readOnly}", "{static} + ExperimentVersion : int = 1 {readOnly}"]],
        ["signals", ["+ parameterChanged : Signal(str, str)", "+ messageRequested : Signal(str)"]],
        [null, ["+ __init__(simulation : Sim, parent : QWidget | None = None)"]],
        ["abstract", [
          "{abstract} + shortTitle() : str {query}",
          "{abstract} + longTitle() : str {query}",
          "{abstract} + summary() : str {query}",
          "{abstract} + description() : str {query}",
          "{abstract} + view() : QSimulationView[Any] | None {query}",
          "{abstract} + updateSettings(runState : QSimulationEngine.RunState)",
          "{abstract} + exportStateTable(state : Any) : dict[str, np.ndarray] | None {query}",
          "{abstract} + exportPlotTables() : dict[str, dict[str, np.ndarray]] | None {query}",
          "{abstract} + exportImages() : dict[str, QImage] | None {query}",
        ]],
        ["overridable", [
          "+ icon() : QIcon | None {query}",
          "+ exportedFilePrefix() : str {query}",
          "+ showParameters(parameters : Any)",
          "+ exportView() : dict[str, object] | None {query}",
          "+ importView(values : dict[str, object])",
        ]],
        ["provided", [
          "+ engine() : QSimulationEngine[Sim] {query}",
          "+ checkSimulation() : list[str] {query}",
          "+ shutdown()",
          "+ exportParameters() : dict[str, object] | None {query}",
          "+ importParameters(values : dict[str, object])",
          "+ exportExperiment() : dict[str, object] {query}",
          "+ importExperiment(document : object)",
        ]],
      ],
    },
    panel_check: {
      theme: "simulab", stereo: "utility",
      parts: [[null, ["{static} + checkPanel(panel : QSimulationPanel[Any], changes : dict[str, object] | None = None, viewChanges : dict[str, object] | None = None) : list[str]",
                      "{static} + checkPanelCost(panel : QSimulationPanel[Any]) : list[str]"]]],
    },
    // The tool tips of a panel (T-717, D34): the help that writes them, and the bounds that checkPanel() looks for.
    panel_tool_tip: {
      theme: "simulab", stereo: "utility",
      parts: [[null, ["{static} + panelToolTip(title : str, summary : str, widget : QWidget | None = None, *, default : float | str | None = None, unit : str = \"\", valueText : Callable[[float], str] | None = None, choices : bool = False, detail : str = \"\") : str",
                      "{static} + toolTipBounds(widget : QWidget) : tuple[str, str] | None"]]],
    },
    QSimulabWindow: {
      theme: "simulab",
      parts: [
        ["construction", ["+ __init__(parent : QWidget | None = None)"]],
        ["panels", [
          "+ addSimulationPanel(panel : QSimulationPanel[Any])",
          "+ panels() : list[QSimulationPanel[Any]] {query}",
          "+ currentPanel() : QSimulationPanel[Any] | None {query}",
          "+ setCurrentPanel(panel : QSimulationPanel[Any])",
        ]],
        ["control panel", ["+ controlPanel() : QSimulationControlPanel {query}"]],
        ["exports and configuration", [
          "+ exportDirectory() : Path {query}",
          "+ setExportDirectory(directory : Path | str)",
          "+ restoreSettings() : bool",
          "+ saveSettings()",
        ]],
        ["events", ["+ closeEvent(event : QCloseEvent)"]],
        [null, ["..."]],
      ],
    },
    Command: {
      theme: "simulab", stereo: "enumeration",
      literals: [
        "ExportState = 0", "ExportImages = 1", "ImportParameters = 2", "ExportParameters = 3", "OpenExportDirectory = 4",
        "Quit = 5", "CopyImage = 6", "RestoreDefaults = 7", "TogglePause = 8", "Step = 9", "Reset = 10",
        "CheckSimulation = 11", "NextSimulation = 12", "PreviousSimulation = 13", "PanelDetails = 14",
        "KeyboardShortcuts = 15", "About = 16", "ExportPlotData = 17", "Tick = 18",
      ],
    },
    PanelTestCase: {
      theme: "simulab",
      parts: [[null, [
        "{static} + setUpClass()",
        "+ setUp()",
        "+ tearDown()",
        "+ track[P : QSimulationPanel[Any]](panel : P) : P",
        "+ waitUntil(condition : Callable[[], bool], timeoutMs : int = 5000) : bool",
        "+ assertFollowsContract(panel : QSimulationPanel[Any], changes : dict[str, object] | None = None, viewChanges : dict[str, object] | None = None)",
        "+ warnAboutCost(panel : QSimulationPanel[Any]) : list[str]",
      ]]],
    },

    // The example of examples/bouncing_balls/ (T-153): the code of an application, in grey, with its
    // parameters declared (T-670).
    BouncingBalls: {
      theme: "application",
      parts: [
        ["constants", ["{static} + Radius : float = 0.05 {readOnly}", "{static} + Gravity : float = 9.81 {readOnly}"]],
        [null, ["+ «property» dt : float {readOnly}"]],
        ["construction", ["+ __init__(parameters : BouncingBallsParameters = BouncingBallsParameters())"]],
        ["contract", ["+ engineConfig() : EngineConfig {query}", "+ reset()", "+ step()", "+ frozenState() : BouncingBallsState {query}"]],
      ],
    },
    BouncingBallsParameters: {
      theme: "application", stereo: "dataclass", properties: "frozen=True",
      parts: [
        [null, [
          "{static} + BallRadius : float = 0.05 {readOnly}",
          "{static} + MaxCount : int = 5000 {readOnly}",
          "{static} + MinTimeStep : float = 0.0001 {readOnly}",
          "{static} + MaxTimeStep : float = 0.01 {readOnly}",
        ]],
        [null, [
          "+ count : int = 50 {readOnly}",
          "+ dt : float = 0.001 {readOnly}",
          "+ seed : int = 0 {readOnly}",
          "+ boxSize : float = 5.0 {readOnly}",
        ]],
      ],
    },
    BouncingBallsState: {
      theme: "application", stereo: "dataclass", properties: "frozen=True",
      parts: [
        [null, [
          "+ positions : np.ndarray {readOnly}",
          "+ velocities : np.ndarray {readOnly}",
          "+ radius : float {readOnly}",
          "+ boxSize : float {readOnly}",
          "+ gravity : float {readOnly}",
          "+ «property» count : int {readOnly}",
        ]],
        [null, ["+ mechanicalEnergy() : float {query}"]],
      ],
    },
    QBouncingBallsView: {
      theme: "application",
      parts: [
        ["signals", ["+ pixelsPerMetreChanged : Signal(float)"]],
        ["constants", ["{static} + BackgroundColor : QColor {readOnly}", "{static} + BallColor : QColor {readOnly}", "{static} + BoxColor : QColor {readOnly}"]],
        [null, [
          "+ __init__(parent : QWidget | None = None)",
          "+ pixelsPerMetre() : float {query}",
          "+ showSnapshot(snapshot : Snapshot[Any])",
          "+ paintState(painter : QPainter, state : BouncingBallsState)",
          "+ sizeHint() : QSize {query}",
        ]],
        ["events", ["+ resizeEvent(event : QResizeEvent)"]],
      ],
    },

    // The classes an integrator writes: examples, named as in the docstring of the engine. A class
    // derived from Qt takes the prefix Q, as the naming rules of the repository ask (decision of the
    // teacher, T-208).
    MySimulation: {
      theme: "application",
      parts: [
        [null, ["+ «property» dt : float {readOnly}"]],
        [null, ["+ reset()", "+ step()", "+ frozenState() : MyState {query}"]],
      ],
    },
    MyState: { theme: "application", stereo: "dataclass", properties: "frozen=True" },
    QMyView: {
      theme: "application",
      parts: [[null, ["+ __init__(parent : QWidget | None = None)", "+ paintState(painter : QPainter, state : MyState)"]]],
    },
    QMyWindow: { theme: "application", parts: [[null, ["+ closeEvent(event : QCloseEvent)", "..."]]] },
    // A panel of Simulab (T-347), as a team of project 2 writes one: derived from QSimulationPanel, it
    // writes the abstract methods; the identity texts here, then "..." for its view, the greying of its
    // settings, its exports and the import of its parameters.
    QMyPanel: {
      theme: "application",
      parts: [[null, ["+ shortTitle() : str {query}", "+ longTitle() : str {query}", "+ summary() : str {query}", "+ description() : str {query}", "..."]]],
    },
    // Step 11 of the light method (T-348): the window of Simulab, reduced to the call that receives a panel.
    WindowPanels: {
      name: "QSimulabWindow", theme: "simulab",
      parts: [["panels", ["+ addSimulationPanel(panel : QSimulationPanel[Any])", "..."]]],
    },

    // The excerpts of the steps (Excerpts): a class reduced to the members its step shows, "..."
    // for the members left out, as the excerpts of the guide. `name` is the name drawn, when the id
    // differs.
    Ball: {
      theme: "application",
      parts: [
        [null, ["+ «property» dt : float {readOnly}"]],
        [null, ["+ reset()", "+ step()", "+ frozenState() : BallState {query}"]],
      ],
    },
    BallState: { theme: "application", stereo: "dataclass", properties: "frozen=True", parts: [[null, ["+ h : float {readOnly}", "+ v : float {readOnly}"]]] },
    QBallView: {
      theme: "application",
      parts: [[null, ["+ __init__(parent : QWidget | None = None)", "+ paintState(painter : QPainter, state : BallState)"]]],
    },
    QBallWindow: { theme: "application", parts: [[null, ["+ closeEvent(event : QCloseEvent)"]]] },
    // C 23: the base of the views, what it provides and what it leaves to write.
    ViewBase: {
      name: "QSimulationView", theme: "view", template: "S", abstract: true,
      parts: [[null, [
        "+ __init__(stateType : type[S], parent : QWidget | None = None)",
        "+ showSnapshot(snapshot : Snapshot[Any])",
        "{abstract} + paintState(painter : QPainter, state : S)",
        "...",
      ]]],
    },
    // C 24: the construction of the engine, its default period of delivery and the setting of the step.
    EngineBuild: {
      name: "QSimulationEngine", theme: "engine", template: "Sim : Simulation[Any, Any]",
      parts: [
        ["constants", ["{static} + DefaultDeliveryPeriod : int = 16 {readOnly}"]],
        ["signals", ["+ snapshotReady : Signal(Snapshot)", "..."]],
        ["construction and running state", ["+ __init__(simulation : Sim, parent : QObject | None = None, *, threaded : bool = True)", "..."]],
        ["configuration", ["+ setTickPeriod(milliseconds : int)", "..."]],
      ],
    },
    ViewSlot: {
      name: "QSimulationView", theme: "view", template: "S", abstract: true,
      parts: [[null, ["+ showSnapshot(snapshot : Snapshot[Any])", "..."]]],
    },
    // C 25: the signal of a delivery, then the reception and the drawing in the base of the view.
    EngineTick: {
      name: "QSimulationEngine", theme: "engine", template: "Sim : Simulation[Any, Any]",
      parts: [["signals", ["+ snapshotReady : Signal(Snapshot)", "..."]]],
    },
    // Page 7 of the method: a curve empties itself on simulationReset (T-256).
    EnginePlot: {
      name: "QSimulationEngine", theme: "engine", template: "Sim : Simulation[Any, Any]",
      parts: [["signals", ["+ snapshotReady : Signal(Snapshot)", "+ simulationReset : Signal()", "..."]]],
    },
    ViewPaint: {
      name: "QSimulationView", theme: "view", template: "S", abstract: true,
      parts: [
        [null, ["+ showSnapshot(snapshot : Snapshot[Any])", "{abstract} + paintState(painter : QPainter, state : S)", "..."]],
        ["events", ["+ paintEvent(event : QPaintEvent)"]],
      ],
    },
    // C 27: the error, the stop, and the panel that counts the frames of the view.
    EngineStop: {
      name: "QSimulationEngine", theme: "engine", template: "Sim : Simulation[Any, Any]",
      parts: [
        ["signals", ["+ runStateChanged : Signal(RunState)", "+ errorOccurred : Signal(str)", "+ shutDownChanged : Signal()", "..."]],
        ["commands", ["+ reset()", "+ shutdown()", "..."]],
      ],
    },
    PanelView: {
      name: "QSimulationControlPanel", theme: "panel",
      parts: [
        ["construction, engine and view", ["+ __init__(engine : QSimulationEngine | None, parent : QWidget | None = None)", "+ setView(view : QSimulationView[Any] | None)", "..."]],
      ],
    },
    ViewFrames: {
      name: "QSimulationView", theme: "view", template: "S", abstract: true,
      parts: [["signals", ["+ framePainted : Signal(float)"]], [null, ["..."]]],
    },
    // C 26: the commands of the step.
    EngineCommands: {
      name: "QSimulationEngine", theme: "engine", template: "Sim : Simulation[Any, Any]",
      parts: [
        ["signals", ["+ runStateChanged : Signal(RunState)", "+ configChanged : Signal(EngineConfig)", "..."]],
        ["construction and running state", ["+ runState() : RunState {query}", "..."]],
        ["commands", ["+ start()", "+ pause()", "+ modify(modification : Callable[[Sim], object], *, reset : bool = False)", "..."]],
        ["configuration", ["+ setSpeed(factor : float)", "..."]],
      ],
    },
    // The method, step 2 (T-208): the state and the simulation of the skeleton, in full. Each member
    // but __init__ is one of the contract (core/simulation_contract.py).
    MyStateA: { name: "MyState", theme: "application", stereo: "dataclass", properties: "frozen=True", parts: [[null, ["+ values : np.ndarray {readOnly}"]]] },
    MySimulationA: {
      name: "MySimulation", theme: "application",
      parts: [
        [null, ["+ «property» dt : float {readOnly}"]],
        [null, ["+ __init__(dt : float = 0.01, size : int = 3, seed : int = 0)", "+ reset()", "+ step()", "+ frozenState() : MyState {query}"]],
      ],
    },
    // The light method (T-208, plan_allegement §5): the excerpts a3, a4, a6 and a9. Each member is in
    // the code: the library in core/ and widgets/, the skeleton in the steps of approach.js.
    // Step 3: what the engine offers to run a simulation without a window (main.py).
    EngineRun: {
      name: "QSimulationEngine", theme: "engine", template: "Sim : Simulation[Any, Any]",
      parts: [
        ["signals", ["+ snapshotReady : Signal(Snapshot)", "..."]],
        ["construction and running state", ["+ __init__(simulation : Sim, parent : QObject | None = None, *, threaded : bool = True)", "..."]],
        ["commands", ["+ start()", "..."]],
        ["configuration", ["+ setTickPeriod(milliseconds : int)", "..."]],
      ],
    },
    // Page 4: the window, the panel it owns and the commands the panel sends. The window shows its
    // constructor, then "...": its controls, written at the steps that follow.
    QMyWindowA4: {
      name: "QMyWindow", theme: "application",
      parts: [[null, ["+ __init__()", "..."]]],
    },
    PanelCommands: {
      name: "QSimulationControlPanel", theme: "panel",
      parts: [
        ["construction, engine and view", ["+ __init__(engine : QSimulationEngine | None, parent : QWidget | None = None)", "..."]],
        ["commands to the engine", ["+ togglePause()", "+ stepOnce()", "+ reset()", "..."]],
      ],
    },
    EngineControl: {
      name: "QSimulationEngine", theme: "engine", template: "Sim : Simulation[Any, Any]",
      parts: [["commands", ["+ togglePause()", "+ stepOnce()", "+ reset()", "..."]]],
    },
    // Step 6 (T-670): a parameter declared, from the slot of the window to the simulation, through
    // changeParameters(); the simulation receives its parameters, MyParameters, and reads them again.
    QMyWindowA6: { name: "QMyWindow", theme: "application", parts: [[null, ["+ applyRate(value : float)", "..."]]] },
    EngineModify: {
      name: "QSimulationEngine", theme: "engine", template: "Sim : Simulation[Any, Any]",
      parts: [["parameters", ["+ changeParameters(**changes : object)", "..."]]],
    },
    MySimulationA6: { name: "MySimulation", theme: "application", parts: [[null, ["+ __init__(parameters : MyParameters = MyParameters())", "..."]]] },
    MyParameters: { theme: "application", stereo: "dataclass", properties: "frozen=True", parts: [[null, ["..."]]] },
    // Step 9: the tests of the model, on unittest, against the simulation alone.
    TestCase: { ext: "unittest" },
    // Page 9: the fundamental test, then "...": the tests of the model, one per answer of the record.
    MySimulationTests: {
      theme: "application",
      parts: [[null, ["+ testFollowsTheContract()", "..."]]],
    },
    // The light method, without an example (T-208, second refonte): a class written shows the members
    // to redefine, then "..." for what remains to write (the fields of the state, the attributes of
    // the simulation, the controls of the window). The excerpts of the detailed method (a2, a5, a8)
    // keep the classes of its skeleton (MyStateA, MySimulationA).
    MyStateL: { name: "MyState", theme: "application", stereo: "dataclass", properties: "frozen=True", parts: [[null, ["..."]]] },
    MySimulationL: {
      name: "MySimulation", theme: "application",
      parts: [
        [null, ["+ «property» dt : float {readOnly}", "..."]],
        [null, ["+ reset()", "+ step()", "+ frozenState() : MyState {query}", "..."]],
      ],
    },
    QMyViewL: {
      name: "QMyView", theme: "application",
      parts: [[null, ["+ __init__(parent : QWidget | None = None)", "+ paintState(painter : QPainter, state : MyState)", "..."]]],
    },
    // Page 7: the slot of the window that feeds the plot, and the plot, a widget of PyQtGraph.
    QMyWindowA7: { name: "QMyWindow", theme: "application", parts: [[null, ["+ plotSnapshot(snapshot : Snapshot[MyState])", "+ refreshPlot()", "+ clearPlot()", "..."]]] },
    PlotWidget: { ext: "pyqtgraph" },
    // Page 10: the configuration of the engine, whole or one field at a time (T-670).
    EngineConfigSettings: {
      name: "QSimulationEngine", theme: "engine", template: "Sim : Simulation[Any, Any]",
      parts: [["configuration", [
        "+ config() : EngineConfig {query}",
        "+ setConfig(config : EngineConfig)",
        "+ setSpeed(factor : float)",
        "+ setTickPeriod(milliseconds : int)",
        "+ setDeliveryPeriod(milliseconds : int)",
        "+ setDeliveryPolicy(policy : DeliveryPolicy)",
        "...",
      ]]],
    },
    // Pages 3 and 10: the function that turns a rate into a period, in the module of the contract (T-670).
    PeriodUtility: {
      name: "simulation_contract", theme: "contract", stereo: "utility",
      parts: [[null, ["{static} + periodForRate(hertz : float) : int", "..."]]],
    },
  };

  // The colours of the parts, in the order of the legend, and what each one stands for: the labels
  // of the palette of the guide (UmlTheme.label in learning_app/simulab/uml_diagrams.py), except
  // the code of an application, which the guide calls the code of its example. The colours
  // themselves are tokens of the page (--uml-*), the colours of the guide (uml_engine.test.js).
  const Themes = [
    ["contract", "the contract"],
    ["snapshot", "the snapshot"],
    ["engine", "the engine"],
    ["panel", "the control panel"],
    ["view", "the view"],
    ["simulab", "Simulab"],
    ["application", "an application's code"],
    ["external", "a class from Qt, Python or another edustem package"],
  ];
  const themeOf = (c) => (c.ext ? "external" : c.theme || "application");

  // ---------------------------------------------------------------- the diagrams
  // grid: rows of cells; a cell is a class, an array (a vertical stack) or {h: [...]} (side by side).
  // detail: the classes shown with their members; the others show their name only.
  // An edge: [kind, from, side, at, to, side, at, options]; at: a fraction of the side, pixels when > 1,
  // or "align" at the start: level with the other end.
  // View options: uniform (the boxes of a stack at one width), uniformColumns (every box of a column
  // at one width), legend (the colours below), templates (false: no box of template parameter),
  // stackGap, rowGaps (the gap after each row, where it differs from rowGap), blocks ([{row, title}]:
  // a short title above the rows of a block), packages ([{name, ids, packages}]: frames, nested as
  // the paths of the imports; the rooms of the sides grow with their depth),
  // compactFont (the name of a box shown without members), wrap (the characters of a member line).
  // Kinds: inherit (triangle at to), compose and aggregate (diamond at from), assoc (arrow at to),
  // depend (dashed arrow at to), nest (circled plus at from, the enclosing class).
  // options: m1, m2 (multiplicities), role (at to), label (in the middle), along (distance of the
  // labels at to), labelAt (the place of the label along its segment, 0.5 by default), labelLeft (a label left of
  // a vertical segment), via (the lanes of the path: ["x"|"y", [where, index, offset]], where is
  // "left"/"right" of a column or "above"/"below" a row), labelSeg (the segment of the label).
  // The internal structure: the overview of every class, internal ones and the example included.
  const Overview = {
    legend: true, rowGap: 58, colGap: 55, margin: 8, topRoom: 16, leftRoom: 54, rightRoom: 14, compactFont: 12, roles: false,
    grid: [
      ["QSimulationWorker", "SnapshotMailbox", "QSimulationEngine", "QThread"],
      ["Simulation", "Snapshot", "QSimulationControlPanel", "QSegmentedBar"],
      ["BouncingBalls", ["BouncingBallsState", "BouncingBallsParameters"], "WindowMeter", "QSimulationView"],
      ["simulation_check", "simulation_contract", "EngineConfig", "QBouncingBallsView"],
    ],
    edges: [
      // Left of the parameter box of the engine, which covers most of its top side.
      ["compose", "QSimulationEngine", "t", 12, "QSimulationWorker", "t", 0.5, { m1: "1", m2: "1", role: "- worker", via: [["y", ["above", 0, 20]]] }],
      ["compose", "QSimulationEngine", "l", 0.5, "SnapshotMailbox", "r", 0.5, { m1: "1", m2: "1", role: "- mailbox" }],
      ["assoc", "QSimulationWorker", "r", 0.5, "SnapshotMailbox", "l", 0.5, { m2: "1", role: "- mailbox" }],
      ["compose", "QSimulationEngine", "r", 0.5, "QThread", "l", 0.5, { m1: "1", m2: "0..1", role: "- thread" }],
      ["compose", "QSimulationWorker", "b", 0.3, "Simulation", "t", 0.5, { m1: "1", m2: "1", role: "- simulation" }],
      ["aggregate", "SnapshotMailbox", "b", 0.5, "Snapshot", "t", 0.5, { m2: "0..1", role: "- snapshot" }],
      ["depend", "QSimulationWorker", "b", 0.88, "Snapshot", "l", 0.5, { label: "creates", via: [["y", ["below", 0, 22]]], labelSeg: 2 }],
      ["assoc", "QSimulationEngine", "b", 0.2, "Snapshot", "b", 0.7, { m2: "0..1", role: "- lastSnapshot", via: [["y", ["below", 0, 14]], ["x", ["right", 1, 22]], ["y", ["below", 1, 14]]] }],
      ["depend", "QSimulationControlPanel", "l", 13, "Snapshot", "r", 0.5, { label: "shows" }],
      ["assoc", "QSimulationControlPanel", "t", 0.55, "QSimulationEngine", "b", 0.55, { m2: "0..1", role: "- engine" }],
      ["compose", "QSimulationControlPanel", "r", 0.5, "QSegmentedBar", "l", 0.5, { m1: "1", m2: "1", role: "- loadBar", along: 20 }],
      ["compose", "QSimulationControlPanel", "b", 0.5, "WindowMeter", "t", 0.5, { m1: "1", m2: "1", role: "- frameMeter" }],
      ["compose", "QSimulationEngine", "b", 0.92, "WindowMeter", "r", 0.5, { m1: "1", m2: "1", role: "- deliveryMeter", via: [["y", ["below", 0, 16]], ["x", ["right", 2, 26]]] }],
      ["compose", "QSimulationWorker", "l", 0.5, "WindowMeter", "b", 0.5, { m1: "1", m2: "2", role: "- stepMeter, copyMeter", via: [["x", ["left", 0, 20]], ["y", ["below", 2, 22]]] }],
      ["inherit", "BouncingBalls", "t", "align", "Simulation", "b", 0.22, { label: ["S = BouncingBallsState,", "P = BouncingBallsParameters"], labelAt: 0.72 }],
      // Level with the middle of BouncingBalls: a straight line, long enough for its label.
      ["depend", "BouncingBalls", "r", 0.5, "BouncingBallsState", "l", 13, { label: "creates" }],
      ["depend", "BouncingBalls", "r", 0.8, "BouncingBallsParameters", "l", 0.5, { label: "reads" }],
      // The engine keeps its configuration and its default one; the control panel shows the configuration.
      ["assoc", "QSimulationEngine", "b", 0.98, "EngineConfig", "r", 0.5, { m2: "2", role: "- config, defaultConfig", via: [["y", ["below", 0, 8]], ["x", ["right", 2, 40]]] }],
      ["depend", "BouncingBalls", "b", 0.75, "simulation_contract", "t", 0.25, { label: "frozenCopy", via: [["y", ["below", 2, 36]]], labelSeg: 2 }],
      ["depend", "simulation_check", "l", 0.5, "Simulation", "l", 0.5, { label: "checks", via: [["x", ["left", 0, 40]]], rotate: true }],
      ["assoc", "QSimulationControlPanel", "b", 0.85, "QSimulationView", "t", 0.5, { m2: "0..1", role: "- view", via: [["y", ["below", 1, 28]]] }],
      ["assoc", "QSimulationView", "t", 0.2, "Snapshot", "b", 0.12, { m2: "0..1", role: "- snapshot", label: "shows", via: [["y", ["above", 2, 12]]], labelSeg: 2, labelAt: 0.3 }],
      // A straight line, left of WindowMeter; its label below the lane of the meters of the worker.
      ["depend", "QSimulationControlPanel", "b", 26, "EngineConfig", "l", 0.5, { label: "shows", labelAt: 0.5 }],
      ["depend", "QSimulationControlPanel", "b", 12, "simulation_contract", "t", 0.75, { label: "periodForRate", via: [["y", ["above", 3, 14]]], labelSeg: 2 }],
      ["inherit", "QBouncingBallsView", "t", 0.5, "QSimulationView", "b", 0.5, { label: "S = BouncingBallsState", labelLeft: true, labelAt: 0.33 }],
    ],
  };

  // The integrator's view: what an application writes (its package) and the public classes it handles.
  // The classes written have the same shape: a base provided, a binding, what is written. Two ways
  // to run the simulation (T-347): a window of its own, QMyWindow, as the method writes it, or a panel
  // of Simulab, QMyPanel, derived from QSimulationPanel, as the panel of an example
  // (examples/*/q_*_panel.py); the window of Simulab, provided, receives it (addSimulationPanel()).
  // The panel stands under its base, the window below it: their long compositions climb the lanes
  // beside the panel. An engine, a view and a control panel belong to the one or to the other (the
  // window of Simulab owns its control panel, as its section shows): 0..1 at the owner's end of each
  // of their compositions. The window of Simulab stands above the base of the panels, which it
  // receives; its own control panel is left to its section. The utilities sit under Snapshot, inside the package of the
  // library, so that the two packages stay apart and the inheritance of MySimulation stays straight.
  // Narrow gaps: the page is 966 px.
  const Integrator = {
    rowGap: 78, colGap: 40, margin: 8, leftRoom: 8, rightRoom: 8, topRoom: 28, bottomRoom: 6, compactFont: 12, wrap: 40,
    detail: ["MySimulation", "QMyView", "QMyWindow", "QMyPanel"],
    grid: [
      ["Simulation", "QSimulationEngine", "QSimulationControlPanel"],
      [null, ["Snapshot", "simulation_check", "simulation_contract"], "QSimulationView"],
      [null, "QSimulabWindow", null],
      [null, "QSimulationPanel", null],
      ["MySimulation", "QMyPanel", "QMyView"],
      [{ h: ["MyState", "MyParameters"] }, "QMyWindow", null],
    ],
    packages: [
      { name: "edustem.pyside6.simulab", ids: ["Simulation", "QSimulationEngine", "QSimulationControlPanel", "Snapshot", "QSimulationView", "simulation_check", "simulation_contract", "QSimulabWindow", "QSimulationPanel"] },
      { name: "your application", ids: ["MySimulation", "QMyPanel", "QMyWindow", "QMyView", "MyState", "MyParameters"] },
    ],
    edges: [
      ["compose", "QSimulationEngine", "l", 0.5, "Simulation", "r", 0.5, { m1: "1", m2: "1", label: "receives" }],
      ["assoc", "QSimulationControlPanel", "l", 0.5, "QSimulationEngine", "r", 0.5, { m2: "0..1", role: "- engine" }],
      ["assoc", "QSimulationEngine", "b", 0.5, "Snapshot", "t", 0.5, { m2: "0..1", role: "- lastSnapshot" }],
      ["assoc", "QSimulationControlPanel", "b", 0.5, "QSimulationView", "t", 0.5, { m2: "0..1", role: "- view" }],
      ["assoc", "QSimulationView", "l", 13, "Snapshot", "r", 13, { m2: "0..1", role: "- snapshot", along: 12 }],
      ["inherit", "QMyView", "t", 0.5, "QSimulationView", "b", 0.5, { label: "S = MyState" }],
      // The binding of both parameters of type (T-670), left of the line, clear of the lane of frozenCopy.
      ["inherit", "MySimulation", "t", 0.5, "Simulation", "b", 0.5, { label: ["S = MyState,", "P = MyParameters"], labelLeft: true }],
      ["depend", "MySimulation", "b", "align", "MyState", "t", 0.5, { label: "creates" }],
      ["depend", "MySimulation", "b", "align", "MyParameters", "t", 0.5, { label: "reads" }],
      // A panel of Simulab: it creates the simulation and hands it to its base, which creates the engine.
      ["inherit", "QMyPanel", "t", 0.5, "QSimulationPanel", "b", 0.5, { label: "Sim = MySimulation" }],
      // The window of Simulab, provided, receives the panels (addSimulationPanel()); its tabs become their parents.
      ["compose", "QSimulabWindow", "l", 0.5, "QSimulationPanel", "l", 0.5, { m1: "1", m2: "0..*", via: [["x", ["left", 1, 8]]] }],
      ["compose", "QSimulationPanel", "r", 0.5, "QSimulationEngine", "b", 0.85, { m1: "0..1", m2: "1", role: "- engine", via: [["x", ["right", 1, 10]], ["y", ["below", 0, 30]]] }],
      // The label clear of QMyPanel; it masks the lane of the engine, as frozenCopy does above.
      ["depend", "QMyPanel", "l", 16, "MySimulation", "r", 16, { label: "creates", labelAt: 0.46 }],
      ["compose", "QMyPanel", "r", "align", "QMyView", "l", 0.5, { m1: "0..1", m1Flip: true, m1Along: 10, m2: "1", along: 10 }],
      // A window of its own, as in the method: it creates the simulation, the engine, the control panel and the view.
      // Up the lane between the parameters and the window, clear of the lane of the engine; the label above the window.
      ["depend", "QMyWindow", "l", 0.75, "MySimulation", "b", 0.97, { label: "creates", labelAt: 0.6 }],
      ["compose", "QMyWindow", "r", 0.75, "QMyView", "b", 0.3, { m1: "0..1", m2: "1", role: "+ view" }],
      ["compose", "QMyWindow", "l", 0.25, "QSimulationEngine", "b", 0.15, { m1: "0..1", m1Flip: true, m1Along: 10, m2: "1", role: "+ engine", along: 8, label: "Sim = MySimulation", rotate: true, labelAt: 0.86, via: [["x", ["left", 1, 20]], ["y", ["below", 0, 14]]] }],
      ["compose", "QMyWindow", "r", 0.25, "QSimulationControlPanel", "b", 0.15, { m1: "0..1", m1Flip: true, m1Along: 10, m2: "1", role: "+ panel", along: 8, via: [["x", ["right", 1, 22]], ["y", ["below", 0, 14]]] }],
      ["depend", "MySimulation", "t", 0.92, "simulation_contract", "l", 0.5, { label: "frozenCopy", labelSeg: 2 }],
      ["depend", "simulation_check", "l", 0.5, "Simulation", "b", 0.8, { label: "checks", labelSeg: 1, labelAt: 0.7 }],
    ],
  };

  // The diagrams of the reference, as in the synthesis of chapter 1 of the guide: the map of the
  // library, then the contract, the engine, the panel and the view, then Simulab, with the members of
  // the synthesis of chapter 4 (T-317). Each section keeps the notes of
  // its classes; the map leads to the section that details a class.
  // The map: three blocks, from top to bottom, each under a short title (teacher, 2026-11-22):
  //   - the fundamental classes, each under the class of Qt or Python it derives from; Snapshot, a
  //     frozen data class, derives from none;
  //   - the nested enumerations: each one is declared inside the class of its column (Enum or Flag);
  //     the library has no public helper class besides them (SnapshotMailbox, WindowMeter and the
  //     worker are internal: core/__init__.py does not export them; the internal structure shows them);
  //   - the utilities: the free functions of a module, one box «utility» per module.
  // One column per section, the parts in the order of the legend, every box of a column at the same
  // width, so that the eye follows a part from top to bottom. No relation; the legend of the colours
  // below. Simulab has the last column, on the right (T-317). To keep to the width of the page, the
  // snapshot shares the column of the contract, under Simulation: both are declared in
  // core/simulation_contract.py, and one section details them. The base of the panels stands under
  // the window; its own base, QAbstractWidget, is the one of the view. The load meter of the main thread
  // (T-481), a QObject of core in the colour of the engine, stands under the engine. The test case of a panel,
  // under its base TestCase, takes two more rows of the fundamental classes. The gap between the
  // columns is the one of the map of the guide (_LIBRARY_MAP_COLUMN_GAP, uml_engine.test.js).
  const Map = {
    title: "Carte de la bibliothèque", uniformColumns: true, legend: true, templates: false, compactFont: 13, stackGap: 14,
    margin: 8, topRoom: 2, colGap: 16, rowGaps: [16, 26, 16, 26, 26],
    blocks: [
      { row: 0, key: "fundamental", title: "Fundamental classes" },
      { row: 4, key: "enumeration", title: "Nested enumerations" },
      { row: 5, key: "utility", title: "Utility functions" },
    ],
    grid: [
      ["ABC", "QObject", "QWidget", "QAbstractWidget", "QMainWindow"],
      [["Simulation", "Snapshot"], ["QSimulationEngine", "QThreadLoadMeter", "EngineConfig", "DeliveryPolicy"], "QSimulationControlPanel", "QSimulationView", ["QSimulabWindow", "QSimulationPanel"]],
      [null, null, null, null, "TestCase"],
      [null, null, null, null, "PanelTestCase"],
      [null, "RunState", ["Block", "Detail", "Setting", "CompactGroup", "SpeedEditor", "ColorRole", "ZoneStyle"], null, "Command"],
      [["simulation_contract", "simulation_check"], null, null, null, ["panel_check", "panel_tool_tip"]],
    ],
  };

  // The frames of a section: the package of the library, its subpackage (core or widgets), then one
  // frame per module, as the paths of the imports (teacher, 2026-11-22). modules: [[module, ids]].
  // A class of Qt or of Python stays outside, in its dashed outline; the box «utility» of a module
  // lies in the frame of its module, beside the classes of the same file.
  const libraryPackages = (sub, modules) => [{
    name: "edustem.pyside6.simulab",
    packages: [{ name: sub, packages: modules.map(([name, ids]) => ({ name, ids })) }],
  }];
  // Between the row of the bases and the row of the classes framed: three tabs (17 px) and three pads
  // (12 px), the room of the arrow of the inheritance (22 px), then the room of the box of a template
  // parameter (14 px), as in the framework (_TEMPLATE_ROOM).
  const BaseGap = 3 * (17 + 12) + 22 + 14;

  // A note: [id, the label shown before the text (the id when it has none), text].
  // A nested enumeration meets its class level with it ("align": the port of the class follows the
  // other end), as in the guide.
  const Sections = [
    {
      id: "contract", title: "Le contrat et l'instantané",
      view: {
        detail: ["Simulation", "Snapshot", "EngineConfig", "DeliveryPolicy", "simulation_contract", "simulation_check"],
        // core/simulation_contract.py holds Simulation, Snapshot, the configuration of the engine and its
        // flows (in the colour of the engine, T-670), and the functions of the module;
        // core/simulation_check.py, checkSimulation(), in a frame of its own below.
        // checkSimulation() makes the first column wide: a narrower gap, and the attributes of the second
        // column wrapped at 40 characters, keep the section to the width of the page.
        colGap: 18, wrap: 40,
        grid: [["ABC", null], [["Simulation", "simulation_contract"], ["Snapshot", "EngineConfig", "DeliveryPolicy"]], ["simulation_check", null]],
        rowGaps: [BaseGap, 58],
        packages: libraryPackages("core", [["simulation_contract", ["Simulation", "Snapshot", "EngineConfig", "DeliveryPolicy", "simulation_contract"]], ["simulation_check", ["simulation_check"]]]),
        edges: [["inherit", "Simulation", "t", 0.5, "ABC", "b", 0.5]],
      },
      notes: [
        ["Simulation", "Le contrat d'une simulation, sans aucun code Qt. S est le type de l'état figé que rend frozenState() ; P, celui de ses paramètres, une classe de données figée dont chaque champ a un défaut. Sans P, la simulation n'a pas de paramètres, et parameters() rend None. Une simulation avec paramètres les reçoit par son constructeur, qui appelle super().__init__(parameters) en premier. Elle les lit par parameters(), fournie, dans reset(), step() et frozenState(), sans en garder de copie : seul le moteur les change, entre deux tics. Un champ marqué reset recrée l'état quand il change ; les autres s'appliquent en direct, au pas suivant. dt ne change qu'entre deux tics, par un paramètre ou par modify() : le moteur le relit à chaque tic. step() ne fait aucune entrée ni sortie, et rend toujours la main. frozenState() copie et ne calcule pas : il rend une classe de données figée. reset() remet l'état à son point de départ, selon les paramètres en vigueur. engineConfig(), redéfinissable, propose au moteur sa vitesse et la période de son tic ; le moteur la lit une fois, à sa construction. La propriété finished, facultative, est fausse par défaut : une simulation qui a une fin la redéfinit. Le moteur la lit après chaque pas et s'arrête au pas qui la rend vraie ; reset() la rend de nouveau fausse."],
        ["Snapshot", "Classe de données figée : tous ses champs sont en lecture seule. Un instantané est l'état figé, horodaté : state porte l'état figé rendu par Simulation.frozenState(), que l'instantané possède seul : le moteur en demande un neuf pour chaque instantané ; time et stepCount portent l'horloge du moteur ; dt, le pas de temps lu à la publication ; finished recopie Simulation.finished à la publication ; parameters, les paramètres en vigueur à la publication, None sans paramètres ; les autres champs, ses mesures. Une vue qui dessine selon un paramètre le lit dans l'instantané. Le moteur le livre par le signal snapshotReady."],
        ["EngineConfig", "EngineConfig et DeliveryPolicy", "La configuration du moteur, une classe de données figée : la vitesse, la période du tic, la période de livraison et le flux de livraison. Un changement passe par une copie, dataclasses.replace(). Elle a la couleur du moteur, qu'elle règle, mais vit dans le module du contrat : une simulation la rend par engineConfig() sans importer le moteur, qui n'en retient que la vitesse et le tic. DeliveryPolicy nomme les trois flux de livraison ; QSimulationEngine.DeliveryPolicy en est un autre nom."],
        ["simulation_contract", "simulation_contract et simulation_check", "frozenCopy() rend une copie en lecture seule d'un tableau numpy, indépendante de l'original : c'est l'outil de frozenState(). periodForRate() rend la période d'une fréquence, en millisecondes arrondies, pour un tic ou une livraison ; une fréquence nulle ou négative rend 0. parametersToDict() et parametersFromDict() écrivent et lisent des paramètres en dictionnaire, celui d'un fichier JSON. needsReset() dit si un changement de paramètres recrée l'état. checkSimulation(), de simulation_check, exerce une simulation comme le moteur, sans Qt. Elle rend une phrase par règle du contrat enfreinte ; une liste vide veut dire que rien n'a été détecté. Avec changes, elle vérifie aussi qu'après un changement de paramètres, reset() donne l'état d'une simulation neuve."],
      ],
    },
    {
      id: "engine", title: "Le moteur",
      view: {
        detail: ["QSimulationEngine", "RunState", "QThreadLoadMeter"],
        // core/q_simulation_engine.py: the engine and its nested enumeration; its configuration and
        // periodForRate() lie in the contract (T-670), as in the guide. Below it, core/q_thread_load_meter.py (T-481): the load meter of the main thread, a QObject
        // too; its inheritance climbs a lane left of the frame of the library (leftRoom: 56 px more than
        // the frames need, as in the section of Simulab). Under it, its two readers, by their names, in
        // the frames of widgets: the control panel and the window of Simulab.
        leftRoom: 3 * 12 + 4 + 56,
        grid: [["QObject", null], ["QSimulationEngine", "RunState"], ["QThreadLoadMeter", null], ["QSimulationControlPanel", "QSimulabWindow"]],
        rowGaps: [BaseGap, 58, 96],
        packages: [{
          name: "edustem.pyside6.simulab",
          packages: [
            { name: "core", packages: [
              { name: "q_simulation_engine", ids: ["QSimulationEngine", "RunState"] },
              { name: "q_thread_load_meter", ids: ["QThreadLoadMeter"] },
            ] },
            { name: "widgets", packages: [
              { name: "q_simulation_control_panel", ids: ["QSimulationControlPanel"] },
              { name: "q_simulab_window", ids: ["QSimulabWindow"] },
            ] },
          ],
        }],
        edges: [
          // Left of the box of the parameter of type, which covers the right half of the top side.
          ["inherit", "QSimulationEngine", "t", "align", "QObject", "b", 0.25],
          ["nest", "QSimulationEngine", "r", "align", "RunState", "l", 0.5],
          ["inherit", "QThreadLoadMeter", "l", 0.5, "QObject", "l", 0.5, { via: [["x", ["left", 0, 64]]] }],
          // Both read the shared meter at each refresh (forCurrentThread()), and keep no reference to it.
          // Each line clear of the tabs of the frames of widgets: the control panel straight up, right of
          // the tab of its module; the window from its left side, then up.
          ["depend", "QSimulationControlPanel", "t", "align", "QThreadLoadMeter", "b", 0.69, { label: "reads", labelAt: 0.72 }],
          ["depend", "QSimulabWindow", "l", 0.5, "QThreadLoadMeter", "b", 0.9, { label: "reads" }],
        ],
      },
      notes: [
        ["QSimulationEngine", "Le moteur reçoit la simulation à la construction et la confie au worker : l'interface ne l'appelle plus directement. Il lit alors une fois la configuration que propose la simulation, engineConfig(), et ses paramètres : ce sont ses défauts, defaultConfig() et defaultParameters(). config() et parameters() rendent la valeur demandée, à jour dès le retour d'un changement ; le fil du moteur l'applique entre deux tics. setConfig() remplace la configuration entière ; setSpeed(), setTickPeriod(), setDeliveryPeriod() et setDeliveryPolicy() en changent un champ ; configChanged l'annonce, seulement si elle change. setParameters() remplace les paramètres ; changeParameters() en change quelques champs, par leur nom, et lève ValueError pour une valeur refusée ; parametersChanged l'annonce. Le changement d'un champ marqué reset réinitialise la simulation ; les autres s'appliquent au pas suivant. restoreDefaults() rétablit la configuration et les paramètres par défaut, puis réinitialise. Une action ponctuelle, sans trace dans les paramètres, passe par modify(). Sim est la classe de la simulation, déduite de l'argument du constructeur ; modify() attend une fonction de cette classe. Le moteur part en flux tiré, avec une livraison toutes les 16 ms (DefaultDeliveryPeriod). Après une réinitialisation, simulationReset précède le snapshotReady du premier état qui la suit : une vue qui accumule des valeurs s'y vide. Au pas qui rend Simulation.finished vraie, le moteur passe à Stopped et publie l'état final ; simulationFinished suit le snapshotReady de cet état, et isFinished() le rapporte. start(), togglePause(), stepOnce() et tickOnce() sont alors ignorées jusqu'à une réinitialisation. tickOnce() fait, moteur arrêté, le travail d'un tic en marche : la vitesse multipliée par la période du tic s'ajoute aux pas dus, et les pas entiers sont calculés, le reste gardé pour le tic suivant. Sans échéance, il n'abandonne aucun pas dû ; il publie, même sans pas. En ralenti, il peut n'en calculer aucun ; au tic le plus rapide et en flux synchrone, il en calcule un, comme stepOnce()."],
        ["QThreadLoadMeter", "Le mesureur de la charge du fil principal, celui de l'interface ; il ne dépend d'aucune simulation. forCurrentThread() rend le mesureur unique de l'application, créé au premier appel, enfant de l'application ; hors du fil principal, ou sans application, elle lève RuntimeError. load() est la part du temps de processeur du fil, tout son travail compris, de 0 à 1. blockedRatio() et longestBlock() disent la réactivité : un minuteur témoin, réveillé toutes les 10 ms (ProbeInterval), note de combien chaque réveil arrive en retard. Les mesures portent sur une fenêtre glissante de 2 s (Window) et changent toutes les demi-secondes ; avant la première fenêtre entière, hasMeasure() est faux et elles valent 0. Le témoin ne tourne que s'il est lu : la première lecture le démarre, d'où ces lectures sans {query} ; il s'arrête deux fenêtres après la dernière. Le panneau de commande en tire la part Other de sa barre Load ; la fenêtre de Simulab, la charge de sa barre d'état."],
      ],
    },
    {
      id: "panel", title: "Le panneau et la vue",
      view: {
        detail: ["QSimulationControlPanel", "QSimulationView", "Block", "Detail", "Setting", "CompactGroup", "SpeedEditor", "ColorRole", "ZoneStyle"],
        // colGap: the protected _fitInView() widens the view; a narrower gap keeps the section at the desk width.
        stackGap: 14, wrap: 54, colGap: 27,
        // widgets/q_simulation_view.py above, widgets/q_simulation_control_panel.py below: two frames
        // apart, each class under its base (QAbstractWidget, of edustem, for the view).
        grid: [["QWidget", "QAbstractWidget"], [null, "QSimulationView"], ["QSimulationControlPanel", ["Block", "Detail", "Setting", "CompactGroup", "SpeedEditor", "ColorRole", "ZoneStyle"]]],
        rowGaps: [BaseGap, 58],
        packages: libraryPackages("widgets", [
          ["q_simulation_view", ["QSimulationView"]],
          ["q_simulation_control_panel", ["QSimulationControlPanel", "Block", "Detail", "Setting", "CompactGroup", "SpeedEditor", "ColorRole", "ZoneStyle"]],
        ]),
        edges: [
          ["inherit", "QSimulationControlPanel", "t", 0.5, "QWidget", "b", 0.5],
          ["inherit", "QSimulationView", "t", 0.5, "QAbstractWidget", "b", 0.5],
          // QAbstractWidget, of edustem, is a QWidget (T-226): level with it, a straight line.
          ["inherit", "QAbstractWidget", "l", 0.5, "QWidget", "r", 0.5],
          ["assoc", "QSimulationControlPanel", "t", 0.9, "QSimulationView", "l", 0.5, { m2: "0..1", role: "- view" }],
          ...["Block", "Detail", "Setting", "CompactGroup", "SpeedEditor", "ColorRole"].map((id) => ["nest", "QSimulationControlPanel", "r", "align", id, "l", 0.5]),
          // The last of the stack lies below the panel: its line leaves from the bottom side.
          ["nest", "QSimulationControlPanel", "b", 0.9, "ZoneStyle", "l", 0.5],
        ],
      },
      notes: [
        ["QSimulationControlPanel", "Le panneau ne possède pas le moteur et n'appelle jamais la simulation. setEngine() relie les signaux du moteur aux méthodes de réception ; les commandes du panneau appellent celles du moteur. setView() fait lire au panneau le compteur d'images de la vue, relié à son signal framePainted ; countFrame() ne sert qu'à une vue d'une autre nature, reliée à la main. Une seule barre de charge, « Load », montre en cinq parts le calcul et la copie (fil du moteur), les slots, le dessin et Other (fil de l'interface) ; elle est d'une sous-classe privée de QSegmentedBar, imbriquée dans le panneau. Other est le reste du travail du fil de l'interface, la mise en page et le dessin des autres widgets compris : son temps de processeur, lu à QThreadLoadMeter, moins les slots et le dessin, et moins le calcul et la copie quand le moteur n'a pas de fil propre. Le panneau relit ses mesures quatre fois par seconde, refreshMeasures() ; en marche, un instantané reçu ne fait que remplacer le précédent. Le temps simulé et le nombre de pas sont des QMeasureLabel, d'edustem, de taille fixe : leur changement ne relance pas la mise en page. L'infobulle de la barre donne aussi la réactivité de l'interface et le temps simulé non calculé depuis la réinitialisation, QSimulationEngine.droppedTime(). setZoneStyle() choisit des zones à titres ou en QGroupBox. showConfig() montre la configuration du moteur, à chaque configChanged. Le bouton Step porte un menu : Step, puis Tick, qui appelle tickOnce() ; un clic sur le bouton fait toujours Step. Le bouton Reset porte aussi un menu : Reset, puis Restore defaults, qui appelle restoreDefaults() ; le moteur rétablit sa configuration et ses paramètres par défaut, puis réinitialise la simulation, et le panneau émet defaultsRestored."],
        ["Block", "Les énumérations du panneau", "Block, Setting et CompactGroup dérivent de Flag : leurs valeurs se combinent par l'opérateur |. Detail est une combinaison toute faite de blocs. Les autres énumérations dérivent d'Enum."],
        ["QSimulationView", "La base d'une vue qui dessine avec un QPainter ; elle dérive de QAbstractWidget, d'edustem. showSnapshot() garde l'instantané si son état est un S, puis appelle update() ; paintEvent() appelle paintState(), la seule méthode à écrire, puis émet framePainted. Une vue d'une autre nature se branche à la main."],
      ],
    },
    {
      id: "simulab", title: "Simulab",
      view: {
        detail: ["QSimulabWindow", "Command", "QSimulationPanel", "panel_check", "panel_tool_tip", "PanelTestCase"],
        // One column for the classes of Simulab, in the frames of their modules: the window over its
        // commands, the base of the panels, the test case of a panel, panel_check. Its classes of Qt
        // and of Python stand outside, on the right, each level with the class derived from it. Above
        // the first row, the three tabs of its frames. The two classes that Simulab owns, shown by
        // their names only, as in the relations of the synthesis of chapter 4 (synthesis-chapter4-
        // relations): the control panel, which the window creates, above it; the engine, which each
        // panel creates, at the bottom, outside the frame of widgets. Its composition runs in a lane
        // left of the frame of the library (leftRoom: 56 px more than the frames need); the widest box,
        // QSimulationPanel, keeps the column too wide for a column of its own (966 px at most).
        topRoom: 3 * (17 + 12) + 4, leftRoom: 3 * 12 + 4 + 56, rightRoom: 8, colGap: 96,
        grid: [
          ["QSimulationControlPanel", null],
          ["QSimulabWindow", "QMainWindow"],
          ["Command", null],
          ["QSimulationPanel", "QAbstractWidget"],
          ["PanelTestCase", "TestCase"],
          ["panel_check", null],
          ["panel_tool_tip", null],
          ["QSimulationEngine", null],
        ],
        rowGaps: [80, 58, 133, 96, 84, 58, 96],
        packages: [{
          name: "edustem.pyside6.simulab",
          packages: [
            { name: "widgets", packages: [
              { name: "q_simulation_control_panel", ids: ["QSimulationControlPanel"] },
              { name: "q_simulab_window", ids: ["QSimulabWindow", "Command"] },
              { name: "q_simulation_panel", ids: ["QSimulationPanel"] },
              { name: "panel_test_case", ids: ["PanelTestCase"] },
              { name: "panel_check", ids: ["panel_check"] },
              { name: "panel_tool_tip", ids: ["panel_tool_tip"] },
            ] },
            { name: "core", packages: [{ name: "q_simulation_engine", ids: ["QSimulationEngine"] }] },
          ],
        }],
        edges: [
          // The window creates its one control panel and lays it in its central widget (self.__control).
          ["compose", "QSimulabWindow", "t", 0.5, "QSimulationControlPanel", "b", 0.5, { m1: "0..1", m1Along: 30, m2: "1", role: "- control" }],
          ["inherit", "QSimulabWindow", "r", "align", "QMainWindow", "l", 0.5],
          ["nest", "QSimulabWindow", "b", 0.5, "Command", "t", 0.5],
          // The tabs of the window are the parents of the panels it receives (addSimulationPanel()):
          // down, between the tab of the frame of the panel and the commands; the multiplicity of the
          // panel above the tab.
          ["compose", "QSimulabWindow", "b", "align", "QSimulationPanel", "t", 0.26, { m1: "1", m2: "0..*", along: 46 }],
          // The panel creates its engine, a child of Qt, and keeps it (self.__engine): left, down the lane,
          // then right into the engine; the multiplicity of the panel outside the frame of the library.
          ["compose", "QSimulationPanel", "l", 0.5, "QSimulationEngine", "l", 0.5, { m1: "0..1", m1Along: 52, m2: "1", role: "- engine", along: 40, via: [["x", ["left", 0, 64]]] }],
          ["inherit", "QSimulationPanel", "r", "align", "QAbstractWidget", "l", 0.5],
          ["inherit", "PanelTestCase", "r", "align", "TestCase", "l", 0.5],
          // track() keeps each panel it receives, to shut it down after the test; assertFollowsContract()
          // calls checkPanel().
          ["assoc", "PanelTestCase", "t", 0.5, "QSimulationPanel", "b", 0.5, { m2: "0..*", role: "- panels" }],
          ["depend", "PanelTestCase", "b", 0.5, "panel_check", "t", 0.5, { label: "checkPanel" }],
          // checkPanel() looks for the bounds of each value widget in its tool tip, as the help writes them.
          ["depend", "panel_check", "b", 0.5, "panel_tool_tip", "t", 0.5, { label: "toolTipBounds" }],
        ],
      },
      notes: [
        ["QSimulabWindow", "La fenêtre de Simulab : un onglet par panneau, un seul panneau de commande, branché sur le moteur de l'onglet courant. addSimulationPanel() ajoute un panneau ; les onglets en deviennent les parents. Les menus, la barre d'état et les exportations servent tous les panneaux. En marche, la barre d'état montre aussi la charge du fil de l'interface, lue à QThreadLoadMeter, et le temps simulé, un QMeasureLabel relu quatre fois par seconde. Ses onglets arrêtent une demande de mise en page qui ne change aucune de leurs tailles : un panneau qui change le texte d'une étiquette ne fait plus redessiner tout l'onglet. File › Export experiment écrit le fichier de l'expérience du panneau courant, ses paramètres et ses options d'affichage (Command.ExportParameters) ; File › Import experiment le relit (Command.ImportParameters). Edit › Restore defaults, Command.RestoreDefaults, passe par le panneau de commande, comme son menu : la configuration et les paramètres par défaut du moteur, puis l'état initial, et les options d'affichage que le panneau avait à son ajout. Simulation › Tick, Command.Tick, fait un tic moteur arrêté, comme l'entrée Tick du menu de Step. Chaque commande fixe des menus est une QAction de la fenêtre, désignée par une valeur de Command ; les entrées qui choisissent un panneau ou règlent le panneau de commande ont leurs propres actions. À la fermeture, la fenêtre arrête le moteur de chaque panneau."],
        ["QSimulationPanel", "La base d'un panneau de Simulab, écrit pour une simulation. Le constructeur reçoit la simulation, crée le moteur et le garde : engine() le rend. Il garde aussi une copie de la simulation de départ, faite par copy.deepcopy, pour checkSimulation() : la simulation doit pouvoir se copier ainsi. Les méthodes abstraites, au compartiment abstract, sont à écrire : l'identité du panneau, sa vue, le grisage de ses réglages et ses exportations. Une méthode abstraite qui rend une valeur peut rendre None quand le panneau n'offre pas ce service, sauf les quatre textes d'identité, qui rendent toujours un texte. Les redéfinissables, au compartiment overridable, ont un comportement par défaut. Un panneau qui a des réglages redéfinit showParameters() : elle montre les paramètres dans ses widgets, leurs signaux bloqués, sans les renvoyer au moteur ; la base la relie à parametersChanged, et le panneau l'appelle en dernière ligne de son constructeur. Le slot d'un widget appelle engine().changeParameters(), puis émet parameterChanged. exportView() et importView() portent ses options d'affichage, s'il en a. Les fournies, au compartiment provided, ne se redéfinissent pas : exportParameters() et importParameters() passent par les paramètres du moteur ; exportExperiment() et importExperiment() écrivent et relisent le fichier de l'expérience, au format ExperimentFormat, version ExperimentVersion. Sa docstring donne les cadences d'un panneau : la vue suit snapshotReady ; les mesures, des QMeasureLabel, se lisent dans engine().lastSnapshot() par un minuteur à 4-10 Hz ; les graphiques ont leur propre minuteur, vers 15 Hz ; les minuteurs démarrent dans showEvent() et s'arrêtent dans hideEvent()."],
        ["panel_check", "checkPanel() vérifie un panneau contre le contrat de QSimulationPanel, en appelant ses méthodes comme l'application. Elle rend une phrase par règle enfreinte ; une liste vide veut dire que rien n'a été détecté. changes donne des paramètres à appliquer, aux noms de leurs champs, et viewChanges des options d'affichage : elle vérifie qu'ils reviennent, et que les widgets les montrent sans les renvoyer au moteur. Elle refuse aussi une infobulle en texte brut, et celle d'un widget de valeur, boîte numérique ou curseur, qui ne donne pas ses bornes telles que toolTipBounds() les écrit. checkPanelCost() cherche ce qui rend un panneau coûteux pour l'interface."],
        ["panel_tool_tip", "panelToolTip() écrit l'infobulle d'un élément d'un panneau, toujours de la même façon : le titre en gras, une phrase, les valeurs du widget, puis le détail s'il y en a. Le texte est riche et de largeur bornée : Qt ne coupe les lignes que d'une infobulle en texte riche. D'une boîte numérique ou d'un curseur, elle lit le minimum, le maximum et le pas dans le widget lui-même, dans sa locale, et l'unité dans le suffixe d'une boîte : le panneau l'appelle après setRange(). default ajoute la valeur par défaut ; choices, les éléments d'une liste. D'un widget non linéaire, comme un curseur logarithmique, dont les crans ne sont pas des grandeurs, valueText écrit chaque valeur brute, unité comprise : le minimum, le maximum et le défaut, sans pas. toolTipBounds() rend les bornes d'un widget telles qu'elle les écrit, par le valueText de sa dernière infobulle s'il en a un."],
        ["PanelTestCase", "Un unittest.TestCase pour les tests d'un panneau. Il crée la QApplication si elle n'existe pas, arrête puis détruit après le test chaque panneau passé à track(), et fait tourner la boucle d'événements dans waitUntil() jusqu'à ce qu'une condition soit vraie ou que le délai expire. assertFollowsContract() fait échouer le test si checkPanel() trouve un problème ; elle lui passe changes et viewChanges. warnAboutCost() émet un avertissement par cause de coût que trouve checkPanelCost(), sans faire échouer le test."],
      ],
    },
  ];

  // The notes of the internal structure (the overview): the classes no section above details.
  const InternalNotes = [
    ["QSimulationWorker", "Classe privée du module du moteur, montrée pour ses relations. Elle vit dans le fil du moteur ; avec threaded=False, elle reste dans le fil de l'interface. C'est le seul objet qui touche la simulation."],
    ["SnapshotMailbox", "La boîte à une case : le dernier instantané déposé écrase le précédent. C'est le seul chemin des instantanés entre les deux fils, protégé par un seul verrou. Le worker dépose (put) ; le moteur prend (takeWithReset) dans le fil de l'interface. Le premier instantané déposé après une réinitialisation porte une marque. Si un dépôt plus récent l'écrase avant le retrait, il hérite de la marque. takeWithReset rend l'instantané retiré et la marque ensemble : le moteur émet alors simulationReset, juste avant snapshotReady."],
    ["WindowMeter", "Mesure une cadence et une charge, figées à la fin de chaque fenêtre de temps. Une instance ne sert qu'un seul fil : elle n'a pas de verrou. Le moteur, le worker et le panneau en possèdent."],
    ["BouncingBalls", "L'exemple de examples/bouncing_balls/ : des balles indépendantes soumises à la pesanteur, avec des rebonds élastiques sur les parois. Ses paramètres, BouncingBallsParameters, une classe de données figée, la lient au second paramètre de type de Simulation : le nombre de balles, la graine et la boîte recréent l'état, le pas de temps s'applique en direct. La propriété dt, parmi les attributs, rend le paramètre dt ; elle complète les opérations du compartiment contract, où engineConfig() propose un tic de 125 Hz. Dans une application, les paramètres changent par QSimulationEngine.changeParameters(), jamais par un appel direct."],
    ["BouncingBallsParameters", "Les paramètres de l'exemple, une classe de données figée dont chaque champ a un défaut : BouncingBallsParameters() donne 50 balles. count, seed et boxSize portent la métadonnée reset : les changer recrée l'état. dt s'applique en direct, au pas suivant. Des constantes de la classe (ClassVar) bornent les champs : BallRadius, le côté de la boîte ; MaxCount, le nombre de balles, comme le réglage du panneau ; MinTimeStep et MaxTimeStep, le pas de temps, de 0,1 à 10 ms ; __post_init__ refuse toute valeur hors de son domaine par ValueError."],
    ["BouncingBallsState", "L'état figé de l'exemple, une classe de données figée : «dataclass» au-dessus de son nom et {frozen=True} sous lui disent une classe de données de Python, dont les champs ne se réaffectent plus après la création. frozenState() copie les tableaux avec frozenCopy(). mechanicalEnergy() calcule dans le fil de l'interface, à partir de l'état figé."],
    ["QBouncingBallsView", "La vue de l'exemple. Elle écrit paintState() et ajoute l'échelle du dessin ; sa redéfinition de showSnapshot() appelle d'abord celle de la base."],
  ];
  // The excerpts shown in a step, in its block "En UML" (rule of the teacher, 2026-11-20, after the
  // trial of C 23 and C 26): the classes of the step, at most three or four in detail, reduced to the
  // members it shows; a neighbour may appear by its name only. Each one keeps its own size, never
  // scaled down: it fits the column of a step (about 850 px), and scrolls on a phone.
  const Excerpts = {
    // C 23: what is written (the application) and what is provided (the library). Two bases, two
    // classes written: the simulation and the view have the same shape. Snapshot sits above Simulation,
    // level with the name of the base of the view, which receives it.
    c23: {
      title: "Ce qui s'écrit et ce qui est fourni", margin: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 54, rowGap: 64,
      detail: ["Simulation", "Ball", "ViewBase", "QBallView"],
      grid: [[["Snapshot", "Simulation"], "ViewBase"], ["Ball", "QBallView"], ["BallState", null]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["Snapshot", "Simulation", "ViewBase"] },
        { name: "your application", ids: ["Ball", "QBallView", "BallState"] },
      ],
      edges: [
        ["inherit", "Ball", "t", 0.5, "Simulation", "b", 0.5, { label: "S = BallState" }],
        ["depend", "Ball", "b", 0.5, "BallState", "t", 0.5, { label: "creates" }],
        ["inherit", "QBallView", "t", 0.5, "ViewBase", "b", 0.5, { label: "S = BallState", labelAt: 0.25 }],
        ["assoc", "ViewBase", "l", 14, "Snapshot", "r", 0.5, { m2: "0..1", role: "- snapshot" }],
      ],
    },
    // C 24: the construction of the engine, which receives the simulation, and the view it will feed.
    c24: {
      title: "La construction du moteur", margin: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 54, rowGap: 64,
      detail: ["EngineBuild", "ViewSlot", "QBallView"],
      // The engine on the right: the edge to Ball, a narrow box, then clears the tab of the package.
      grid: [["ViewSlot", "EngineBuild"], ["QBallView", "Ball"]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["EngineBuild", "ViewSlot"] },
        { name: "your application", ids: ["Ball", "QBallView"] },
      ],
      edges: [
        ["compose", "EngineBuild", "b", 0.5, "Ball", "t", 0.5, { m1: "1", m2: "1", label: "receives", labelAt: 0.3, along: 30 }],
        ["inherit", "QBallView", "t", 0.5, "ViewSlot", "b", 0.5, { label: "S = BallState", labelAt: 0.3 }],
      ],
    },
    // C 25: a delivery, from the signal of the engine to the drawing written in QBallView.
    c25: {
      // stackGap: room between the engine and Snapshot for the label, the multiplicity and the role.
      title: "Un tic, de bout en bout", margin: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 54, rowGap: 64, stackGap: 60,
      detail: ["EngineTick", "ViewPaint", "QBallView"],
      grid: [[["EngineTick", "Snapshot"], "ViewPaint"], [null, "QBallView"]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["EngineTick", "Snapshot", "ViewPaint"] },
        { name: "your application", ids: ["QBallView"] },
      ],
      edges: [
        // Left of the middle, so that the label clears the parameter box of Snapshot.
        ["assoc", "EngineTick", "b", 113.5, "Snapshot", "t", 25, { m2: "0..1", role: "- lastSnapshot", label: "delivers", labelAt: 0.25 }],
        // Snapshot stands below the view: down from its bottom, then left, level with the middle of Snapshot.
        ["assoc", "ViewPaint", "b", 0.12, "Snapshot", "r", 0.5, { m2: "0..1", role: "- snapshot" }],
        // The label between the two frames: the stack of the engine and Snapshot makes the line longer.
        ["inherit", "QBallView", "t", 0.5, "ViewPaint", "b", 0.5, { label: "S = BallState", labelAt: 0.33 }],
      ],
    },
    // C 26: the commands of the figure, and the signals that follow them.
    c26: {
      title: "Une commande, de bout en bout", margin: 8, topRoom: 10, rightRoom: 8,
      detail: ["EngineCommands"], grid: [["EngineCommands"]],
    },
    // C 27: the error and the stop on the engine, the panel that counts the frames of the view, and
    // the window that stops the engine.
    c27: {
      title: "L'erreur et l'arrêt", margin: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 84, rowGap: 64,
      detail: ["EngineStop", "PanelView", "ViewFrames", "QBallWindow"],
      grid: [["EngineStop", "PanelView"], [null, "ViewFrames"], ["QBallWindow", "QBallView"]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["EngineStop", "PanelView", "ViewFrames"] },
        { name: "your application", ids: ["QBallWindow", "QBallView"] },
      ],
      edges: [
        ["assoc", "PanelView", "l", 40, "EngineStop", "r", 40, { m2: "0..1", role: "- engine" }],
        ["assoc", "PanelView", "b", 0.5, "ViewFrames", "t", 0.5, { m2: "0..1", role: "- view" }],
        // The "1" of the window right of the line, above the frame: left of it, it met the tab (T-209).
        ["compose", "QBallWindow", "t", 0.5, "EngineStop", "b", 0.5, { m1: "1", m1Flip: true, m1Along: 24, m2: "1", role: "+ engine" }],
        ["compose", "QBallWindow", "r", "align", "QBallView", "l", 0.5, { m1: "1", m2: "1" }],
        ["inherit", "QBallView", "t", 0.5, "ViewFrames", "b", 0.5, { label: "S = BallState" }],
      ],
    },
    // The method, « Développer une simulation, pas à pas » (T-208): three excerpts, where the
    // inheritance says what to write. The title is the title of the step.
    // Step 2: the simulation of the skeleton, the contract it follows, its state and its test.
    a2: {
      // checkSimulation(), with its three parameters, makes the widest box: above the contract, which it checks.
      title: "La simulation et son test fondamental", margin: 8, leftRoom: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 46, rowGap: 64, wrap: 44,
      detail: ["Simulation", "MySimulationA", "MyStateA", "simulation_check"],
      grid: [["simulation_check", null], ["Simulation", "simulation_contract"], ["MySimulationA", null], ["MyStateA", null]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["Simulation", "simulation_check", "simulation_contract"] },
        { name: "your application", ids: ["MySimulationA", "MyStateA"] },
      ],
      edges: [
        // The label inside the package of the library, clear of its frame.
        ["inherit", "MySimulationA", "t", 0.5, "Simulation", "b", 0.5, { label: "S = MyState", labelAt: 0.7 }],
        ["depend", "MySimulationA", "b", 0.5, "MyStateA", "t", 0.5, { label: "creates" }],
        ["depend", "MySimulationA", "r", 0.5, "simulation_contract", "b", 0.5, { label: "frozenCopy", labelSeg: 1 }],
        // Down to Simulation, left of its box of template parameter.
        ["depend", "simulation_check", "b", "align", "Simulation", "t", 0.3, { label: "checks" }],
      ],
    },
    // Step 5: the view of the skeleton on its base, the state it draws, the panel that counts its frames.
    a5: {
      title: "La vue", margin: 8, leftRoom: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 90, rowGap: 64,
      detail: ["ViewBase", "QMyView", "MyStateA", "PanelView"],
      grid: [["PanelView", null], ["ViewBase", "Snapshot"], ["QMyView", "MyStateA"]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["PanelView", "ViewBase", "Snapshot"] },
        { name: "your application", ids: ["QMyView", "MyStateA"] },
      ],
      edges: [
        ["assoc", "PanelView", "b", 0.5, "ViewBase", "t", 0.5, { m2: "0..1", role: "- view" }],
        // Level with the name of the box on the right: two straight lines.
        ["assoc", "ViewBase", "r", 14, "Snapshot", "l", 0.5, { m2: "0..1", role: "- snapshot" }],
        ["inherit", "QMyView", "t", 0.5, "ViewBase", "b", 0.5, { label: "S = MyState" }],
        ["depend", "QMyView", "r", 14, "MyStateA", "l", 14, { label: "draws" }],
      ],
    },
    // Step 8: the error and the stop on the engine, the panel and the frames of the view, the window
    // that owns the engine; as C 27, with the classes of the skeleton.
    a8: {
      title: "Les erreurs, l'arrêt et le débogage", margin: 8, leftRoom: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 84, rowGap: 64,
      detail: ["EngineStop", "PanelView", "ViewFrames", "QMyWindow"],
      grid: [["EngineStop", "PanelView"], [null, "ViewFrames"], ["QMyWindow", "QMyView"]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["EngineStop", "PanelView", "ViewFrames"] },
        { name: "your application", ids: ["QMyWindow", "QMyView"] },
      ],
      edges: [
        ["assoc", "PanelView", "l", 40, "EngineStop", "r", 40, { m2: "0..1", role: "- engine" }],
        ["assoc", "PanelView", "b", 0.5, "ViewFrames", "t", 0.5, { m2: "0..1", role: "- view" }],
        ["compose", "QMyWindow", "t", 0.5, "EngineStop", "b", 0.5, { m1: "1", m1Flip: true, m1Along: 24, m2: "1", role: "+ engine" }],
        ["compose", "QMyWindow", "r", "align", "QMyView", "l", 0.5, { m1: "1", m2: "1", role: "+ view" }],
        ["inherit", "QMyView", "t", 0.5, "ViewFrames", "b", 0.5, { label: "S = MyState" }],
      ],
    },
    // The light method (T-208, plan_allegement §5): four excerpts more, titled as the pages that show
    // them. The engine owns the simulation it receives, through its private worker, hidden in these
    // excerpts: a composition, as in the overview (T-310). A snapshot owns its frozen state: the engine
    // builds a new one for each snapshot, never shared (frozenState(), T-310).
    // Page 3: the engine runs the simulation without a window and delivers its snapshots.
    a3: {
      title: "La faire tourner", margin: 8, leftRoom: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 84, rowGap: 64, wrap: 44,
      detail: ["EngineRun", "MySimulationL", "PeriodUtility", "MyStateL"],
      grid: [["EngineRun", ["PeriodUtility", "Snapshot"]], ["MySimulationL", "MyStateL"]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["EngineRun", "PeriodUtility", "Snapshot"] },
        { name: "your application", ids: ["MySimulationL", "MyStateL"] },
      ],
      // The labels at the top of a box of the application stand 30 px above it, over the line of its
      // frame (12 px above the box) and right of its tab.
      edges: [
        ["compose", "EngineRun", "b", "align", "MySimulationL", "t", 0.62, { m1: "1", m2: "1", label: "runs", along: 30 }],
        // Level with the middle of Snapshot: a straight line.
        ["assoc", "EngineRun", "r", "align", "Snapshot", "l", 0.5, { m2: "0..1", role: "- lastSnapshot", label: "delivers" }],
        ["compose", "Snapshot", "b", 0.5, "MyStateL", "t", 0.5, { m1: "1", m2: "1", role: "+ state", along: 30 }],
        ["depend", "MySimulationL", "r", "align", "MyStateL", "l", 0.5, { label: "creates" }],
      ],
    },
    // Page 4: the window owns the engine and the panel; the panel knows the engine and sends it the
    // commands of its buttons.
    a4: {
      title: "Une fenêtre et le panneau", margin: 8, leftRoom: 8, topRoom: 30, rightRoom: 8, bottomRoom: 40, colGap: 84, rowGap: 72, wrap: 44,
      detail: ["QMyWindowA4", "PanelCommands", "EngineControl"],
      grid: [["PanelCommands", "EngineControl"], ["QMyWindowA4", "MySimulation"]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["PanelCommands", "EngineControl"] },
        { name: "your application", ids: ["QMyWindowA4", "MySimulation"] },
      ],
      edges: [
        ["assoc", "PanelCommands", "r", "align", "EngineControl", "l", 0.5, { m2: "0..1", role: "- engine" }],
        // The "1" of the engine right of the line: left of it stands the role of the window's composition.
        ["compose", "EngineControl", "b", 0.5, "MySimulation", "t", 0.5, { m1: "1", m1Flip: true, m2: "1", label: "runs", labelAt: 0.3, along: 30 }],
        // The window is narrower than the tab of its frame: its compositions leave by its sides, never
        // across the tab; the panel by the left, the engine by the right.
        ["compose", "QMyWindowA4", "l", 0.5, "PanelCommands", "b", 0.1, { m1: "1", m2: "1", role: "+ panel" }],
        ["compose", "QMyWindowA4", "r", 0.5, "EngineControl", "b", 0.04, { m1: "1", m2: "1", role: "+ engine" }],
        // « crée » below the two boxes, clear of the composition of the engine.
        ["depend", "QMyWindowA4", "b", 0.5, "MySimulation", "b", 0.5, { label: "creates", via: [["y", ["below", 1, 32]]], labelSeg: 2 }],
      ],
    },
    // Page 6 (T-670): the slot of the window calls changeParameters(); the thread of the engine hands the
    // new parameters to the simulation, between two ticks; the simulation reads them, MyParameters.
    a6: {
      title: "Régler en marche", margin: 8, leftRoom: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 84, rowGap: 64, wrap: 50,
      detail: ["QMyWindowA6", "EngineModify", "MySimulationA6", "MyParameters"],
      grid: [["EngineModify", null], ["MySimulationA6", "QMyWindowA6"], ["MyParameters", null]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["EngineModify"] },
        { name: "your application", ids: ["MySimulationA6", "QMyWindowA6", "MyParameters"] },
      ],
      // The composition says the ownership, and carries the call of changeParameters() as its label.
      edges: [
        ["compose", "QMyWindowA6", "t", 0.6, "EngineModify", "r", 0.3, { m1: "1", m1Along: 30, m2: "1", role: "+ engine", along: 30, label: "calls changeParameters()" }],
        ["compose", "EngineModify", "b", "align", "MySimulationA6", "t", 0.62, { m1: "1", m2: "1", label: "hands the parameters, in its thread", along: 30 }],
        ["depend", "MySimulationA6", "b", "align", "MyParameters", "t", 0.5, { label: "reads" }],
      ],
    },
    // Page 8 of the light method: the error and the stop, on the engine and the window alone.
    a8l: {
      title: "Les erreurs et l'arrêt", margin: 8, leftRoom: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 84, rowGap: 64,
      detail: ["EngineStop", "QMyWindow"],
      grid: [["EngineStop"], ["QMyWindow"]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["EngineStop"] },
        { name: "your application", ids: ["QMyWindow"] },
      ],
      edges: [
        ["compose", "QMyWindow", "t", 0.5, "EngineStop", "b", 0.5, { m1: "1", m1Flip: true, m1Along: 24, m2: "1", role: "+ engine" }],
      ],
    },
    // Page 9: the tests of the model exercise the simulation alone, without the engine.
    a9: {
      title: "Vérifier le modèle", margin: 8, leftRoom: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 110, rowGap: 64, wrap: 44,
      detail: ["MySimulationTests", "MySimulationL"],
      // The tests on the right: their box is narrower than the tab of the frame of the application,
      // which stands above the simulation, where no relation arrives from above.
      grid: [["simulation_check", "TestCase"], ["MySimulationL", "MySimulationTests"]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["simulation_check"] },
        { name: "your application", ids: ["MySimulationTests", "MySimulationL"] },
      ],
      edges: [
        ["inherit", "MySimulationTests", "t", 0.5, "TestCase", "b", 0.5],
        ["depend", "MySimulationTests", "t", 0.15, "simulation_check", "b", 0.75, { label: "checkSimulation" }],
        ["depend", "MySimulationTests", "l", "align", "MySimulationL", "r", 0.5, { label: "tests" }],
      ],
    },
    // The light method without an example (T-208, second refonte): its own excerpts of pages 2 and 5,
    // where the classes written show what to redefine, then "..."; a2 and a5 stay the detailed method's.
    // Page 2: the simulation, the contract it follows, its state and its test.
    a2l: {
      title: "Écrire la simulation et son test", margin: 8, leftRoom: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 46, rowGap: 64, wrap: 44,
      detail: ["Simulation", "MySimulationL", "MyStateL", "simulation_check"],
      grid: [["simulation_check", null], ["Simulation", "simulation_contract"], ["MySimulationL", null], ["MyStateL", null]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["Simulation", "simulation_check", "simulation_contract"] },
        { name: "your application", ids: ["MySimulationL", "MyStateL"] },
      ],
      edges: [
        ["inherit", "MySimulationL", "t", 0.5, "Simulation", "b", 0.5, { label: "S = MyState", labelAt: 0.7 }],
        ["depend", "MySimulationL", "b", 0.5, "MyStateL", "t", 0.5, { label: "creates" }],
        ["depend", "MySimulationL", "r", 0.5, "simulation_contract", "b", 0.5, { label: "frozenCopy", labelSeg: 1 }],
        ["depend", "simulation_check", "b", "align", "Simulation", "t", 0.3, { label: "checks" }],
      ],
    },
    // Page 5: the view on its base, the state it draws, the panel that counts its frames.
    a5l: {
      title: "Dessiner l'état", margin: 8, leftRoom: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 90, rowGap: 64,
      detail: ["ViewBase", "QMyViewL", "MyStateL", "PanelView"],
      grid: [["PanelView", null], ["ViewBase", "Snapshot"], ["QMyViewL", "MyStateL"]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["PanelView", "ViewBase", "Snapshot"] },
        { name: "your application", ids: ["QMyViewL", "MyStateL"] },
      ],
      edges: [
        ["assoc", "PanelView", "b", 0.5, "ViewBase", "t", 0.5, { m2: "0..1", role: "- view" }],
        ["assoc", "ViewBase", "r", 14, "Snapshot", "l", 0.5, { m2: "0..1", role: "- snapshot" }],
        ["inherit", "QMyViewL", "t", 0.5, "ViewBase", "b", 0.5, { label: "S = MyState" }],
        ["depend", "QMyViewL", "r", 14, "MyStateL", "l", 14, { label: "draws" }],
      ],
    },
    // Page 7: the engine delivers the snapshots; a slot of the window receives them and feeds the plot.
    a7l: {
      title: "Tracer une courbe", margin: 8, leftRoom: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 120, rowGap: 64, wrap: 44,
      detail: ["EnginePlot", "QMyWindowA7"],
      grid: [["EnginePlot", "Snapshot"], ["QMyWindowA7", "PlotWidget"]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["EnginePlot", "Snapshot"] },
        { name: "your application", ids: ["QMyWindowA7"] },
      ],
      edges: [
        ["assoc", "EnginePlot", "r", "align", "Snapshot", "l", 0.5, { m2: "0..1", role: "- lastSnapshot", label: "delivers" }],
        ["depend", "QMyWindowA7", "t", 0.8, "Snapshot", "b", 0.5, { label: "receives" }],
        ["compose", "QMyWindowA7", "r", "align", "PlotWidget", "l", 0.5, { m1: "1", m2: "1", role: "+ plot" }],
      ],
    },
    // Page 10: the configuration of the engine, whole or one field at a time, the configuration itself,
    // and the function that turns a rate into a period. The title is the one of the page (method.js).
    a10l: {
      title: "Configurer le moteur", margin: 8, leftRoom: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 84, rowGap: 64, wrap: 44,
      detail: ["EngineConfigSettings", "EngineConfig", "PeriodUtility", "DeliveryPolicy"],
      grid: [["EngineConfigSettings", "PeriodUtility"], ["EngineConfig", "DeliveryPolicy"]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["EngineConfigSettings", "PeriodUtility", "EngineConfig", "DeliveryPolicy"] },
      ],
      // The engine keeps its configuration and its default one, as in the overview: down, left of the
      // middle, the role along the line.
      edges: [
        ["assoc", "EngineConfigSettings", "b", "align", "EngineConfig", "t", 0.3, { m2: "2", role: "- config, defaultConfig" }],
      ],
    },
    // Page 11 (T-348): a panel of Simulab. The window of Simulab receives the panels; the base of the
    // panels creates the engine and keeps it; the panel written derives from it, creates the
    // simulation and owns its view. The engine owns the simulation it receives, as on page 3.
    a11: {
      title: "Un panneau de Simulab", margin: 8, leftRoom: 8, topRoom: 30, rightRoom: 8, bottomRoom: 6, colGap: 40, rowGap: 64, wrap: 44,
      detail: ["WindowPanels", "QSimulationPanel", "QMyPanel"],
      grid: [["WindowPanels", "QSimulationEngine"], ["QSimulationPanel", null], ["QMyPanel", "MySimulation"], ["QMyView", null]],
      packages: [
        { name: "edustem.pyside6.simulab", ids: ["WindowPanels", "QSimulationEngine", "QSimulationPanel"] },
        { name: "your application", ids: ["QMyPanel", "MySimulation", "QMyView"] },
      ],
      edges: [
        ["compose", "WindowPanels", "b", 0.5, "QSimulationPanel", "t", 0.5, { m1: "1", m2: "0..*" }],
        ["compose", "QSimulationPanel", "r", 0.12, "QSimulationEngine", "b", 0.3, { m1: "1", m2: "1", role: "- engine" }],
        ["compose", "QSimulationEngine", "b", 0.7, "MySimulation", "t", 0.7, { m1: "1", m2: "1", label: "runs", labelAt: 0.85 }],
        // Right of the middle: the tab of the frame of the application stands left of it.
        ["inherit", "QMyPanel", "t", "align", "QSimulationPanel", "b", 0.62, { label: "Sim = MySimulation" }],
        ["depend", "QMyPanel", "r", "align", "MySimulation", "l", 0.5, { label: "creates" }],
        ["compose", "QMyPanel", "b", 0.5, "QMyView", "t", 0.5, { m1: "1", m2: "1" }],
      ],
    },
  };

  // ---------------------------------------------------------------- measures
  const Font = 12; // members, in IBM Plex Mono: every glyph advances 0.6 em
  const Char = Font * 0.6;
  const Line = 17;
  const PadX = 10;
  const Wrap = 50; // characters, before a signature goes on to the next line
  // A package frame stands PackagePad px around its classes; FrameClear px more keep its line whole
  // inside the figure (T-209: the frames of C 23 to C 27 began at x = -2).
  const PackagePad = 12;
  const FrameClear = 4;
  // The tab of a frame: 17 px high, its name at 11 px (0.6 em a glyph) and 8 px of air on each side.
  const TabHeight = 17;
  const tabWidth = (name) => name.length * 11 * 0.6 + 16;
  // The title of a block of the map: 12 px, at the muted ink; the boxes of the block start below it.
  const BlockTitleRoom = 24;
  const BlockTitleChar = 6.8; // the advance of a glyph, 12 px in the font of the text
  // A label of a relation on several lines: 11 px, one line every 13 px.
  const LabelLine = 13;

  const esc =(text) => String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

  function cellIds(cell) {
    if (!cell) return [];
    if (typeof cell === "string") return [cell];
    if (Array.isArray(cell)) return cell;
    return cell.h;
  }

  // Where a class leads, from the map, the integrator's view and the overview: the section that
  // details it, or its note under the overview.
  const TargetOf = {};
  for (const section of Sections) for (const id of section.view.detail) TargetOf[id] = `uml-${section.id}`;
  for (const [id] of InternalNotes) TargetOf[id] = `uml-note-${id}`;

  function parseMember(source) {
    let text = source;
    const flags = { static: false, abstract: false };
    for (;;) {
      const match = /^\{(static|abstract)\}\s*/.exec(text);
      if (!match) break;
      flags[match[1]] = true;
      text = text.slice(match[0].length);
    }
    const vis = /^[+\-#~]\s/.test(text) ? text[0] : "";
    if (vis) text = text.slice(2);
    let stereo = "";
    if (text.startsWith("«")) {
      const end = text.indexOf("»") + 1;
      stereo = text.slice(0, end);
      text = text.slice(end).trimStart();
    }
    let constraint = "";
    const tail = /\s(\{[^{}]+\})$/.exec(text);
    if (tail) {
      constraint = tail[1];
      text = text.slice(0, tail.index);
    }
    return { flags, vis, stereo, text, constraint };
  }

  // The parameters of a list, split at the commas outside any bracket, parenthesis or string, as in
  // the framework (_split_parameters).
  function splitParameters(text) {
    const parts = [];
    let depth = 0;
    let start = 0;
    let quote = "";
    for (let i = 0; i < text.length; i++) {
      const character = text[i];
      if (quote) {
        if (character === quote) quote = "";
      } else if (character === '"' || character === "'") {
        quote = character;
      } else if (character === "(" || character === "[") {
        depth += 1;
      } else if (character === ")" || character === "]") {
        depth -= 1;
      } else if (character === "," && depth === 0) {
        parts.push(text.slice(start, i).trim());
        start = i + 1;
      }
    }
    parts.push(text.slice(start).trim());
    return parts;
  }

  // The lines of a member, as in the framework (_member_lines): one when it holds in wrap characters.
  // Otherwise an operation breaks between its parameters, each following line aligned after the
  // opening parenthesis; an attribute breaks before its "=", the rest indented by 4.
  function memberLines(member, wrap = Wrap) {
    const head = `${member.vis ? member.vis + " " : ""}${member.stereo ? member.stereo + " " : ""}`;
    const text = head + member.text + (member.constraint ? " " + member.constraint : "");
    if (text.length <= wrap) return [text];
    const opening = text.indexOf("(");
    const colon = text.indexOf(" : ");
    if (opening < 0 || (colon >= 0 && colon < opening)) { // an attribute: a parenthesis is in its type or its default
      const index = text.indexOf(" = ");
      return index < 0 ? [text] : [text.slice(0, index), "    " + text.slice(index + 1)];
    }
    let depth = 0;
    let closing = text.length - 1;
    for (let i = opening; i < text.length; i++) {
      depth += text[i] === "(" ? 1 : text[i] === ")" ? -1 : 0;
      if (depth === 0) {
        closing = i;
        break;
      }
    }
    const parameters = splitParameters(text.slice(opening + 1, closing));
    const tail = text.slice(closing);
    const pieces = parameters.map((parameter, i) => parameter + (i < parameters.length - 1 ? "," : tail));
    const indent = " ".repeat(opening + 1);
    const lines = [];
    let current = text.slice(0, opening + 1) + pieces[0];
    for (const piece of pieces.slice(1)) {
      if (`${current} ${piece}`.length <= wrap) {
        current += " " + piece;
      } else {
        lines.push(current);
        current = indent + piece;
      }
    }
    return [...lines, current];
  }

  // The box of the template parameter, sized on its text (11 px, 0.6 em a glyph): a bounded
  // parameter ("Sim : Simulation[Any]") widens it. It straddles the top right corner, 6 px inside the right edge.
  const templateWidth = (template) => Math.max(18, template.length * 11 * 0.6 + 8);

  // The size of a box: its header, then its compartments. wrap: the characters of a line of member.
  // The header, as in the guide: the stereotype, the name (in italics when abstract), the properties
  // in braces, the module. templates: false in a view that draws no box of template parameter (the map),
  // whose room the box then does not keep.
  function measureBox(id, detailed, compactFont, wrap, templates = true) {
    const c = Classes[id];
    if (!c) throw new Error(`UML: unknown class ${id}`);
    const nameSize = detailed ? 14 : compactFont || 14;
    const headLines = [];
    if (c.stereo) headLines.push({ text: `«${c.stereo}»`, kind: "stereo", size: 11 });
    headLines.push({ text: (c.visibility ? c.visibility + " " : "") + (c.name || id), kind: "name", size: nameSize });
    if (c.properties) headLines.push({ text: `{${c.properties}}`, kind: "props", size: 11 });
    if (c.ext) headLines.push({ text: c.ext, kind: "from", size: 11 });
    let width = Math.max(...headLines.map((l) => l.text.length * l.size * 0.6));
    const compartments = [];
    if (detailed) {
      const parts = c.literals ? [[null, c.literals, true]] : c.parts || [];
      for (const [name, items, literal] of parts) {
        const members = items.map((source) => {
          const member = literal ? { flags: {}, vis: "", stereo: "", text: source, constraint: "" } : parseMember(source);
          member.lines = memberLines(member, wrap);
          return member;
        });
        const lines = members.reduce((n, m) => n + m.lines.length, 0);
        width = Math.max(width, ...members.flatMap((m) => m.lines.map((l) => l.length * Char)), name ? name.length * 11 * 0.6 : 0);
        compartments.push({ name, members, height: lines * Line + 10 + (name ? 15 : 0) });
      }
    }
    const headHeight = 10 + headLines.reduce((h, l) => h + l.size + 4, 0);
    const height = headHeight + compartments.reduce((h, part) => h + part.height, 0);
    // 12 px keep the name clear of the parameter box over the corner; a box is never narrower than it.
    const template = templates ? c.template : null;
    const w = Math.max(width + 2 * PadX + (template ? 12 : 0), template ? templateWidth(template) + 2 * PadX : 0);
    return { id, c, headLines, headHeight, compartments, w: Math.ceil(w), h: Math.ceil(height) };
  }

  // ---------------------------------------------------------------- layout
  // The depth of a tree of packages: 1 for flat packages, 3 for a package, its subpackage and a module.
  const packageDepth = (packs) => (packs && packs.length ? 1 + Math.max(...packs.map((pack) => packageDepth(pack.packages))) : 0);

  function layout(view) {
    const detail = new Set(view.detail || []);
    const boxes = {};
    const margin = view.margin ?? 8;
    const stackGap = view.stackGap ?? 24;
    const sideGap = 24;
    const colGap = view.colGap ?? 60;
    const rowGap = view.rowGap ?? 56;
    // rowGaps: the gap after each row, where it differs from rowGap (room for the tabs of nested frames).
    const gapAfter = (r) => (view.rowGaps && view.rowGaps[r] != null ? view.rowGaps[r] : rowGap);
    const cols = Math.max(...view.grid.map((row) => row.length));
    for (const row of view.grid) for (const cell of row) for (const id of cellIds(cell)) boxes[id] = measureBox(id, detail.has(id), view.compactFont, view.wrap, view.templates !== false);
    // uniformColumns: every box of a column at the width of the widest, so that the eye follows a
    // column from top to bottom (the map).
    if (view.uniformColumns) {
      for (let c = 0; c < cols; c++) {
        const ids = view.grid.flatMap((row) => cellIds(row[c]));
        if (!ids.length) continue;
        const widest = Math.max(...ids.map((id) => boxes[id].w));
        for (const id of ids) boxes[id].w = widest;
      }
    }
    const cellSize = view.grid.map((row) => row.map((cell) => {
      const ids = cellIds(cell);
      if (!ids.length) return { w: 0, h: 0 };
      // uniform: the boxes of a stack at the width of the widest, as on the map of the guide.
      if (view.uniform && !cell.h) {
        const widest = Math.max(...ids.map((id) => boxes[id].w));
        for (const id of ids) boxes[id].w = widest;
      }
      if (cell.h) return { w: ids.reduce((s, id) => s + boxes[id].w, 0) + sideGap * (ids.length - 1), h: Math.max(...ids.map((id) => boxes[id].h)) };
      return { w: Math.max(...ids.map((id) => boxes[id].w)), h: ids.reduce((s, id) => s + boxes[id].h, 0) + stackGap * (ids.length - 1) };
    }));
    const colW = Array.from({ length: cols }, (_, c) => Math.max(0, ...cellSize.map((row) => (row[c] ? row[c].w : 0))));
    const rowH = cellSize.map((row) => Math.max(0, ...row.map((s) => s.h)));
    const colX = [];
    // Without a room of its own on a side, a view with packages keeps room for their frames, one pad
    // per level of nesting (T-209: the frames began at x = -2). Above, the tabs are added.
    const depth = packageDepth(view.packages);
    const packageRoom = depth ? Math.max(0, depth * PackagePad + FrameClear - margin) : 0;
    let x = margin + (view.leftRoom ?? packageRoom);
    for (let c = 0; c < cols; c++) {
      colX.push(x);
      x += colW[c] + colGap;
    }
    const rowY = [];
    // blocks: [{row, title}], a short title above the rows of a block (the map).
    const blockAt = Object.fromEntries((view.blocks || []).map((block) => [block.row, block]));
    const titles = [];
    let y = margin + (view.topRoom ?? (depth ? Math.max(10, depth * (PackagePad + TabHeight) + FrameClear - margin) : 10));
    for (let r = 0; r < rowH.length; r++) {
      if (blockAt[r]) {
        titles.push({ title: blockAt[r].title, y });
        y += BlockTitleRoom;
      }
      rowY.push(y);
      y += rowH[r] + gapAfter(r);
    }
    view.grid.forEach((row, r) => row.forEach((cell, c) => {
      const ids = cellIds(cell);
      if (!ids.length) return;
      const size = cellSize[r][c];
      let cx = colX[c] + (colW[c] - size.w) / 2;
      let cy = rowY[r];
      for (const id of ids) {
        const box = boxes[id];
        if (cell.h) {
          box.x = cx;
          box.y = cy;
          cx += box.w + sideGap;
        } else {
          box.x = colX[c] + (colW[c] - box.w) / 2;
          box.y = cy;
          cy += box.h + stackGap;
        }
      }
    }));
    const width = x - colGap + margin + (view.rightRoom ?? packageRoom);
    const height = y - gapAfter(rowH.length - 1) + margin + (view.bottomRoom ?? packageRoom);
    const lane = ([where, index, offset]) => {
      if (where === "below") return rowY[index] + rowH[index] + offset;
      if (where === "above") return rowY[index] - offset;
      if (where === "left") return colX[index] - offset;
      return colX[index] + colW[index] + offset;
    };
    return { boxes, width, height, lane, titles, margin };
  }

  // ---------------------------------------------------------------- drawing
  const Dir = { t: [0, -1], b: [0, 1], l: [-1, 0], r: [1, 0] };
  const fmt = (n) => Math.round(n * 10) / 10;
  const pathOf = (points) => points.map((p, i) => `${i ? "L" : "M"}${fmt(p[0])} ${fmt(p[1])}`).join(" ");

  // at: a fraction of the side, pixels when > 1, or "align" (route): level with the other end.
  function port(box, side, at) {
    const along = side === "t" || side === "b" ? box.w : box.h;
    const offset = at > 1 ? at : at * along;
    if (side === "t") return [box.x + offset, box.y];
    if (side === "b") return [box.x + offset, box.y + box.h];
    if (side === "l") return [box.x, box.y + offset];
    return [box.x + box.w, box.y + offset];
  }

  function route(edge, boxes, lane) {
    const [kind, a, as, aAt, b, bs, bAt, options = {}] = edge;
    if (!boxes[a] || !boxes[b]) throw new Error(`UML: edge ${a} → ${b} names a class absent from the view`);
    const stub = 16;
    // "align": the port follows the other end, kept 6 px inside the side, so that the line is straight
    // when the two sides face each other (a nested enumeration level with its class).
    const aligned = (box, side, other) => {
      const across = side === "t" || side === "b" ? 0 : 1;
      const start = across ? box.y : box.x;
      const length = across ? box.h : box.w;
      return Math.min(Math.max(other[across] - start, 6), length - 6);
    };
    const p2 = port(boxes[b], bs, bAt === "align" ? 0.5 : bAt);
    const p1 = port(boxes[a], as, aAt === "align" ? aligned(boxes[a], as, p2) : aAt);
    const d1 = Dir[as];
    const d2 = Dir[bs];
    const q1 = [p1[0] + d1[0] * stub, p1[1] + d1[1] * stub];
    const q2 = [p2[0] + d2[0] * stub, p2[1] + d2[1] * stub];
    const vertical = (d) => d[0] === 0;
    let points;
    if (options.via) {
      points = [p1, q1];
      let current = q1;
      let last = "";
      for (const [axis, spec] of options.via) {
        current = axis === "x" ? [lane(spec), current[1]] : [current[0], lane(spec)];
        points.push(current);
        last = axis;
      }
      // Leave the last lane across it: along a horizontal lane to the column of the end, or the reverse.
      points.push(last === "y" ? [q2[0], current[1]] : [current[0], q2[1]], q2, p2);
    } else if (vertical(d1) && vertical(d2)) {
      points = Math.abs(p1[0] - p2[0]) < 1 ? [p1, p2] : [p1, [p1[0], (q1[1] + q2[1]) / 2], [p2[0], (q1[1] + q2[1]) / 2], p2];
    } else if (!vertical(d1) && !vertical(d2)) {
      points = Math.abs(p1[1] - p2[1]) < 1 ? [p1, p2] : [p1, [(q1[0] + q2[0]) / 2, p1[1]], [(q1[0] + q2[0]) / 2, p2[1]], p2];
    } else if (vertical(d1)) points = [p1, [p1[0], p2[1]], p2];
    else points = [p1, [p2[0], p1[1]], p2];
    // Drop the repeated points and the points that do not turn.
    const clean = [points[0]];
    for (let i = 1; i < points.length; i++) {
      const prev = clean[clean.length - 1];
      const point = points[i];
      if (Math.abs(prev[0] - point[0]) < 0.5 && Math.abs(prev[1] - point[1]) < 0.5) continue;
      if (clean.length >= 2) {
        const before = clean[clean.length - 2];
        const sameX = Math.abs(before[0] - prev[0]) < 0.5 && Math.abs(prev[0] - point[0]) < 0.5;
        const sameY = Math.abs(before[1] - prev[1]) < 0.5 && Math.abs(prev[1] - point[1]) < 0.5;
        if (sameX || sameY) clean.pop();
      }
      clean.push(point);
    }
    return { kind, a, b, as, bs, points: clean, options };
  }

  // The mark at an end: the point, and the side of the box it touches.
  function endMark(kind, point, side) {
    const [dx, dy] = Dir[side];
    const [px, py] = [-dy, dx];
    const at = (along, across) => [point[0] + dx * along + px * across, point[1] + dy * along + py * across];
    const poly = (pts, cls) => `<path class="${cls}" d="${pathOf(pts)} Z"/>`;
    // As in the framework: a triangle of 11 (_TRIANGLE_SIZE), its half base 0.6 of it; an arrow of 9
    // (_ARROW_SIZE), its half opening 0.5 of it; a circle of 6 (_NEST_RADIUS), its cross to the circle.
    if (kind === "inherit") return poly([at(0, 0), at(11, 6.6), at(11, -6.6)], "uml-hollow");
    if (kind === "compose") return poly([at(0, 0), at(8, 5), at(16, 0), at(8, -5)], "uml-solid");
    if (kind === "aggregate") return poly([at(0, 0), at(8, 5), at(16, 0), at(8, -5)], "uml-hollow");
    if (kind === "arrow") return `<path class="uml-open" d="${pathOf([at(9, 4.5), at(0, 0), at(9, -4.5)])}"/>`;
    if (kind === "nest") {
      const [cx, cy] = at(6, 0);
      return `<circle class="uml-hollow" cx="${fmt(cx)}" cy="${fmt(cy)}" r="6"/><path class="uml-open" d="M${fmt(cx - 6)} ${fmt(cy)} H${fmt(cx + 6)} M${fmt(cx)} ${fmt(cy - 6)} V${fmt(cy + 6)}"/>`;
    }
    return "";
  }

  // A label beside an end: the multiplicity on one side of the line, the role on the other. flip puts
  // it on the other side: a multiplicity whose side meets the tab of a package (T-209).
  function endLabel(text, point, side, where, along = 20, flip = false) {
    if (!text) return "";
    const vertical = side === "t" || side === "b";
    const [dx, dy] = Dir[side];
    const first = (where === "m") !== Boolean(flip);
    let x = point[0] + dx * along;
    let y = point[1] + dy * along;
    let anchor;
    if (vertical) {
      x += first ? -5 : 5;
      anchor = first ? "end" : "start";
      y += dy > 0 ? 4 : 8;
    } else {
      y += first ? -5 : 13;
      anchor = dx > 0 ? "start" : "end";
      x += dx > 0 ? -8 : 8;
    }
    return `<text class="uml-label${where === "m" ? " uml-mult" : ""}" x="${fmt(x)}" y="${fmt(y)}" text-anchor="${anchor}">${esc(text)}</text>`;
  }

  // at: where the label sits along its segment, a fraction from its start (0.5: the middle).
  // left: on a vertical segment, the label ends left of the line instead of starting right of it.
  // An array of texts is a label on several lines: centred on its place beside a vertical segment,
  // its last line just above a horizontal one (the binding of two template parameters, T-670).
  function middleLabel(text, points, rotate, segment, at = 0.5, left = false) {
    if (!text) return "";
    if (Array.isArray(text)) {
      const one = (line) => middleLabel(line, points, rotate, segment, at, left);
      const first = one(text[0]);
      const horizontal = !/ transform=/.test(first) && /text-anchor="middle"/.test(first);
      const shift = (svg, dy) => svg.replace(/ y="([\d.-]+)"/, (m, y) => ` y="${fmt(Number(y) + dy)}"`);
      const n = text.length;
      return text.map((line, i) => shift(one(line), horizontal ? -(n - 1 - i) * LabelLine : (i - (n - 1) / 2) * LabelLine)).join("");
    }
    let index = segment || 0;
    let best = 0;
    for (let i = 1; i < points.length && !segment; i++) {
      const length = Math.abs(points[i][0] - points[i - 1][0]) + Math.abs(points[i][1] - points[i - 1][1]);
      if (length > best) {
        best = length;
        index = i;
      }
    }
    const [a, b] = [points[index - 1], points[index]];
    const horizontal = Math.abs(a[1] - b[1]) < 0.5;
    // The label as written, as in the framework: a name ("livre"), or the binding of a template
    // parameter ("S = BallState"); guillemets mark a keyword or a stereotype, never a label.
    if (rotate && !horizontal) {
      const [rx, ry] = [a[0] - 5, a[1] + (b[1] - a[1]) * at];
      return `<text class="uml-label uml-middle" x="${fmt(rx)}" y="${fmt(ry)}" text-anchor="middle" transform="rotate(-90 ${fmt(rx)} ${fmt(ry)})">${esc(text)}</text>`;
    }
    const x = a[0] + (b[0] - a[0]) * at + (horizontal ? 0 : left ? -6 : 6);
    const y = a[1] + (b[1] - a[1]) * at + (horizontal ? -5 : 4);
    return `<text class="uml-label uml-middle" x="${fmt(x)}" y="${fmt(y)}" text-anchor="${horizontal ? "middle" : left ? "end" : "start"}">${esc(text)}</text>`;
  }

  function drawEdge(edge, roles = true) {
    const { kind, a, b, as, bs, points, options } = edge;
    const line = `<path class="uml-line${kind === "depend" ? " uml-dashed" : ""}" d="${pathOf(points)}"/>`;
    const end = points[points.length - 1];
    let marks = "";
    if (kind === "inherit") marks += endMark("inherit", end, bs);
    if (kind === "assoc" || kind === "depend") marks += endMark("arrow", end, bs);
    if (kind === "compose" || kind === "aggregate") marks += endMark(kind, points[0], as);
    if (kind === "nest") marks += endMark("nest", points[0], as);
    const labels = endLabel(options.m1, points[0], as, "m", options.m1Along, options.m1Flip) + endLabel(options.m2, end, bs, "m", options.along)
      + (roles ? endLabel(options.role, end, bs, "r", options.along) : "") + middleLabel(options.label, points, options.rotate, options.labelSeg, options.labelAt, options.labelLeft);
    // Without its role drawn, an end keeps it as a tooltip, its visibility in words.
    const visibility = { "-": "private", "+": "public", "#": "protected" }[options.role ? options.role[0] : ""];
    const roleTip = visibility ? `${options.role.slice(2)} (${visibility})` : options.role;
    const title = !roles && options.role ? `<title>${esc(`${a} → ${b} : ${roleTip}`)}</title>` : "";
    return `<g class="uml-edge" data-a="${a}" data-b="${b}">${title}${line}${marks}${labels}</g>`;
  }

  function memberSvg(member, lineText, first, x, y) {
    const cls = ["uml-member"];
    if (member.text === "...") cls.push("uml-ellipsis");
    if (member.flags.static) cls.push("uml-static");
    if (member.flags.abstract) cls.push("uml-abstract");
    if (!first) {
      const blank = lineText.length - lineText.trimStart().length;
      return `<text class="${cls.join(" ")} uml-cont" x="${fmt(x + blank * Char)}" y="${fmt(y)}">${esc(lineText.trimStart())}</text>`;
    }
    let rest = lineText;
    const spans = [];
    const take = (part, klass) => {
      if (!part) return;
      spans.push(`<tspan class="${klass}">${esc(part)}</tspan>`);
      rest = rest.slice(part.length);
    };
    if (member.vis) take(member.vis + " ", "uml-vis");
    if (member.stereo) take(member.stereo + " ", "uml-stereo-in");
    const name = /^[^(:=\s]+/.exec(rest);
    take(name ? name[0] : "", "uml-name-in");
    let constraint = "";
    if (member.constraint && rest.endsWith(member.constraint)) {
      constraint = member.constraint;
      rest = rest.slice(0, -constraint.length);
    }
    take(rest, "uml-type");
    if (constraint) spans.push(`<tspan class="uml-constraint">${esc(constraint)}</tspan>`);
    return `<text class="${cls.join(" ")}" x="${fmt(x)}" y="${fmt(y)}" xml:space="preserve">${spans.join("")}</text>`;
  }

  // template: false to leave out the box of the template parameter, as on the map of the guide.
  function drawBox(box, link, template = true) {
    const { c, x, y, w, h } = box;
    const out = [`<g class="uml-box uml-theme-${themeOf(c)}${link ? " uml-link" : ""}" data-id="${box.id}"${link ? ` data-target="${link}" tabindex="0" role="button" aria-label="${c.name || box.id} : voir le détail"` : ""}>`];
    out.push(`<rect class="uml-body" x="${fmt(x)}" y="${fmt(y)}" width="${w}" height="${h}" rx="4"/>`);
    if (box.compartments.length) {
      out.push(`<path class="uml-head" d="M${fmt(x)} ${fmt(y + 4)} a4 4 0 0 1 4 -4 H${fmt(x + w - 4)} a4 4 0 0 1 4 4 V${fmt(y + box.headHeight)} H${fmt(x)} Z"/>`);
    } else {
      out.push(`<rect class="uml-head" x="${fmt(x)}" y="${fmt(y)}" width="${w}" height="${h}" rx="4"/>`);
    }
    let ty = y + 5;
    for (const line of box.headLines) {
      ty += line.size + 4;
      const big = line.kind === "name";
      out.push(`<text class="uml-${line.kind}${big && c.abstract ? " uml-abstract" : ""}" x="${fmt(x + w / 2)}" y="${fmt(ty - 3)}" text-anchor="middle" style="font-size:${line.size}px">${esc(line.text)}</text>`);
    }
    let cy = y + box.headHeight;
    for (const part of box.compartments) {
      out.push(`<path class="uml-sep" d="M${fmt(x)} ${fmt(cy)} H${fmt(x + w)}"/>`);
      let ly = cy + 5 + 12;
      if (part.name) {
        out.push(`<text class="uml-part-name" x="${fmt(x + w / 2)}" y="${fmt(ly - 1)}" text-anchor="middle">${esc(part.name)}</text>`);
        ly += 15;
      }
      for (const member of part.members) {
        member.lines.forEach((text, i) => {
          out.push(memberSvg(member, text, i === 0, x + PadX, ly));
          ly += Line;
        });
      }
      cy += part.height;
    }
    out.push(`<rect class="uml-frame-line" x="${fmt(x)}" y="${fmt(y)}" width="${w}" height="${h}" rx="4"/>`);
    if (c.template && template) {
      // The parameter box over the top right corner, 6 px inside the right edge, as in the framework;
      // a bounded parameter ("Sim : Simulation[Any]") widens it.
      const tw = templateWidth(c.template);
      out.push(`<rect class="uml-template" x="${fmt(x + w - 6 - tw)}" y="${fmt(y - 8)}" width="${fmt(tw)}" height="15"/>`);
      out.push(`<text class="uml-template-name" x="${fmt(x + w - 6 - tw / 2)}" y="${fmt(y + 3)}" text-anchor="middle">${esc(c.template)}</text>`);
    }
    out.push("</g>");
    return out.join("");
  }

  // A package: a frame with its tab, around its classes (ids) and its subpackages (packages), as the
  // paths of the imports: edustem.pyside6.simulab, then core or widgets, then a module. A frame
  // stands PackagePad px around its classes and around the frames it holds, their tabs included, so
  // that a tab never meets the line of the frame around it. A frame is never narrower than its tab.
  function frameOf(pack, boxes) {
    const packages = (pack.packages || []).map((inner) => frameOf(inner, boxes));
    const rects = [
      ...(pack.ids || []).map((id) => {
        const box = boxes[id];
        if (!box) throw new Error(`UML: the package ${pack.name} names ${id}, absent from the view`);
        return [box.x, box.y, box.x + box.w, box.y + box.h];
      }),
      ...packages.map((inner) => [inner.x0, inner.y0 - TabHeight, inner.x1, inner.y1]),
    ];
    const pad = PackagePad;
    const x0 = Math.min(...rects.map((r) => r[0])) - pad;
    const y0 = Math.min(...rects.map((r) => r[1])) - pad;
    const tabW = tabWidth(pack.name);
    const x1 = Math.max(x0 + tabW + pad, ...rects.map((r) => r[2] + pad));
    const y1 = Math.max(...rects.map((r) => r[3])) + pad;
    return { name: pack.name, x0, y0, x1, y1, tabW, packages };
  }

  // The frames of a tree of packages, the outer one first.
  function drawPackage(frame) {
    const { x0, y0, x1, y1, tabW } = frame;
    const own = `<g class="uml-package"><path d="M${fmt(x0)} ${fmt(y0 - TabHeight)} H${fmt(x0 + tabW)} V${fmt(y0)} H${fmt(x1)} V${fmt(y1)} H${fmt(x0)} Z"/><text x="${fmt(x0 + 8)}" y="${fmt(y0 - 5)}">${esc(frame.name)}</text></g>`;
    return own + frame.packages.map(drawPackage).join("");
  }

  // The title of a block (view.blocks): a short title at the muted ink, then a hairline to the right.
  function drawBlockTitle({ title, y }, margin, width) {
    const end = margin + title.length * BlockTitleChar + 8;
    return `<g class="uml-block"><text class="uml-block-title" x="${fmt(margin)}" y="${fmt(y + 12)}">${esc(title)}</text><path class="uml-block-rule" d="M${fmt(end)} ${fmt(y + 8)} H${fmt(width - margin)}"/></g>`;
  }

  // The legend of the colours of a view (view.legend), as under the map of the guide: a swatch of
  // each part its classes show, and what it stands for, on as many lines as the width needs.
  const LegendChar = 7.4; // the advance of a glyph of the labels, 13 px in the font of the text
  function legendOf(boxes, width, top) {
    const used = new Set(Object.values(boxes).map((box) => themeOf(box.c)));
    const out = [];
    let x = 10;
    let y = top;
    for (const [theme, text] of Themes.filter(([key]) => used.has(key))) {
      const item = 14 + 6 + text.length * LegendChar;
      if (x > 10 && x + item > width - 10) {
        x = 10;
        y += 22;
      }
      out.push(`<g class="uml-theme-${theme}"><rect class="uml-swatch-box" x="${fmt(x)}" y="${fmt(y)}" width="14" height="14" rx="2"/><text class="uml-legend-text" x="${fmt(x + 20)}" y="${fmt(y + 11.5)}">${esc(text)}</text></g>`);
      x += item + 22;
    }
    return { svg: `<g class="uml-legend">${out.join("")}</g>`, bottom: y + 14 };
  }

  function svgOfView(view, label, links = {}) {
    const { boxes, width, height, lane, titles, margin } = layout(view);
    const edges = (view.edges || []).map((edge) => route(edge, boxes, lane));
    const parts = (view.packages || []).map((pack) => drawPackage(frameOf(pack, boxes)));
    parts.push(...titles.map((title) => drawBlockTitle(title, margin, width)));
    parts.push(...edges.map((edge) => drawEdge(edge, view.roles !== false)));
    for (const id of Object.keys(boxes)) parts.push(drawBox(boxes[id], links[id], view.templates !== false));
    const w = Math.ceil(width);
    let h = Math.ceil(height);
    if (view.legend) {
      const legend = legendOf(boxes, w, h + 6);
      parts.push(legend.svg);
      h = Math.ceil(legend.bottom + (view.margin ?? 8));
    }
    return { width: w, height: h, svg: `<svg class="uml-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${esc(label)}">${parts.join("")}</svg>` };
  }

  // The links of a view: each class that leads somewhere (TargetOf).
  function linksOf(view) {
    const links = {};
    for (const row of view.grid) for (const cell of row) for (const id of cellIds(cell)) if (TargetOf[id]) links[id] = TargetOf[id];
    return links;
  }

  // The map of the library: every class by its name, one column per part; a class leads to its section.
  function mapSvg() {
    return svgOfView(Map, `Diagramme de classes UML : ${Map.title.toLowerCase()}`, linksOf(Map));
  }

  // A section of the reference: the classes of one part in full, as in the guide.
  function sectionSvg(section) {
    return svgOfView({ margin: 8, rowGap: 46, colGap: 34, topRoom: 10, ...section.view }, `Diagramme de classes UML : ${section.title.toLowerCase()}`);
  }

  // The internal structure: every class by its name, and the relations; a class leads to its section
  // or to its note.
  function overviewSvg() {
    return svgOfView(Overview, "Diagramme de classes UML du moteur : la structure interne", linksOf(Overview));
  }

  // The integrator's view: the public classes lead to their sections.
  function integratorSvg() {
    return svgOfView(Integrator, "Diagramme de classes UML : ce que l'intégrateur écrit et manipule", linksOf(Integrator));
  }

  // The excerpt a step shows (Excerpts).
  function excerptSvg(key) {
    const view = Excerpts[key];
    return svgOfView({ colGap: 54, rowGap: 36, ...view }, `Diagramme de classes UML, extrait : ${view.title}`);
  }

  // The legend of the notation: one short line per kind of relation.
  function legendSvg() {
    const rows = [
      ["inherit", "inherits from"],
      ["compose", "owns (composition)"],
      ["aggregate", "contains (aggregation)"],
      ["assoc", "knows (association)"],
      ["depend", "uses (dependency)"],
      ["nest", "nested class"],
    ];
    const out = [];
    rows.forEach(([kind, text], i) => {
      const y = 12 + i * 22;
      out.push(`<path class="uml-line${kind === "depend" ? " uml-dashed" : ""}" d="M6 ${y} H62"/>`);
      if (kind === "inherit") out.push(endMark("inherit", [62, y], "l"));
      if (kind === "assoc" || kind === "depend") out.push(endMark("arrow", [62, y], "l"));
      if (kind === "compose" || kind === "aggregate") out.push(endMark(kind, [6, y], "r"));
      if (kind === "nest") out.push(endMark("nest", [6, y], "r"));
      out.push(`<text class="uml-label" x="74" y="${y + 4}">${esc(text)}</text>`);
    });
    return `<svg class="uml-svg uml-legend-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 ${rows.length * 22}" width="240" height="${rows.length * 22}" aria-hidden="true">${out.join("")}</svg>`;
  }

  return { Classes, Themes, Map, Sections, InternalNotes, Integrator, Overview, TargetOf, Excerpts, parseMember, memberLines, mapSvg, sectionSvg, integratorSvg, overviewSvg, excerptSvg, legendSvg };
}));
