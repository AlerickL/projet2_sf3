/*
 * Model of the project 2 simulation engine, for the presentation page.
 *
 * The logic of the worker (_QSimulationWorker), of the facade
 * (QSimulationEngine) and of the mailbox (SnapshotMailbox) is ported line by
 * line from edustem/pyside6/simulab/core/ (q_simulation_engine.py,
 * snapshot_mailbox.py). The two threads and their event loops are a
 * model: see the LOOP RULES below. Time unit: microseconds of wall time.
 *
 * THE CONFIGURATION AND THE PARAMETERS (T-670, SPEC_configuration.md §2 and §3). The engine starts at
 * the speed and the tick that the simulation proposes (option engineConfig), with the delivery of
 * EngineConfig(). A setting changes the configuration asked for at once and, only if it changes, sends
 * the whole configuration to the worker in one command (_configRequested, its fields changed in
 * `changed`), restarts the delivery if its period or its flow changed, then emits configChanged. The
 * parameters (option parameters) go the same way: _parametersRequested, then parametersChanged; the
 * worker resets the simulation when a field marked reset changes.
 *
 * LOOP RULES (one iteration of a thread's event loop, as in Qt's dispatcher)
 *   1. take every event posted and every active timer due before the iteration
 *      starts. The events that Qt posts itself (queued signals, commands, the
 *      actions of the code) and the due timers run in the order of their
 *      instants (an event at its arrival, a timer at its due time; the event
 *      first at an equal instant): a due tick passes before a posted call that
 *      arrived after its due time. The drain that a flow setting posts to the
 *      interface itself is such an event, at the instant of the setting
 *      (doc 42, qt_vidange_differee.py: 585 trials of 585). In the thread of the interface, the paint
 *      request passes after them (Qt.LowEventPriority), and the clicks of the
 *      user last: a real click passes after a due tick even when it arrived
 *      before its due time, and after a posted call or a paint request that
 *      arrived after it. A click already waiting in the iteration passes after an event posted
 *      during the iteration, a notice posted during a drawing for instance (10 trials of 10), but
 *      before a paint request or a tick that comes due then (qt_clic_tour_du_tic.py, cases B and
 *      A, task 11 n° 7 and task 9 n° 9); the model extends this, without a measure, to an event
 *      posted during any handler of the iteration, a reception for instance (review 49, n° 10).
 *      Measured under Windows, PreciseTimer and CoarseTimer:
 *      20 trials of 20 with a real click after the due time (doc 25, gap 3;
 *      qt_vrai_clic.py), 10 of 10 per case for the rest (review 32;
 *      qt_clic_avant_echeance.py). Every timer of
 *      the figures is a PreciseTimer (the engine's, and the program's of
 *      route B). A CoarseTimer of 20 ms or more would pass after the events
 *      (WM_TIMER under Windows; doc 25, gap 2): not modelled;
 *   2. each due timer fires once in the iteration; a timer of 0 ms takes its
 *      place at the end of its previous handler (Qt posts it again then);
 *   3. a late repeating timer fires once, never in a burst; the missed due
 *      times are lost and the next ones stay on its original grid (measured
 *      under Windows);
 *   4. a thread runs one handler at a time; what it posts to itself waits for
 *      the next iteration (QWidget.update() posts a paint request, merged);
 *   5. the GIL (option gil): one thread runs Python at a time; a waiting
 *      thread gets it when the holder releases it (numpy part of a step,
 *      blocking wait, back to the event loop) or after 5 ms;
 *   6. a queued signal is posted with no latency; dispatching costs 5 us.
 *
 * OPTION program (one thread only): a simple program instead of the engine,
 * the one of the layer with one thread. "steps": the tick makes its steps,
 * nothing else; "paint": the tick makes its steps, then calls update(). The
 * commands run at once in the click that calls them; no snapshot, no box,
 * no notice, no timer of the interface. With the option stepPerTick (B 4), the
 * program makes one step per tick, as its code does, and keeps no remainder.
 * With the option noDeadline (B 6, its first scenario), the program has no
 * limit: a tick makes all its steps owed, as the code of B 5 does.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.EngineModel = factory();
}(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const RunState = Object.freeze({ Stopped: "Stopped", Running: "Running", Error: "Error" });
  const Policy = Object.freeze({ Lockstep: "Lockstep", Latest: "Latest", OnDemand: "OnDemand" });
  const DispatchCost = 5;
  const DefaultDeliveryPeriod = 16;   // EngineConfig.DefaultDeliveryPeriod, in milliseconds
  const SwitchInterval = 5000;   // sys.getswitchinterval(): 5 ms

  // ====== The configuration and the parameters (simulation_contract.py, T-670) ======

  // EngineConfig: a frozen record of four fields, the defaults of EngineConfig(). Its checks are those of
  // __post_init__: a speed is a finite number, zero or more; a period, an integer, zero or more; a flow,
  // one of Policy.
  const ConfigFields = ["speed", "tickPeriod", "deliveryPeriod", "deliveryPolicy"];
  function engineConfig({ speed = 1.0, tickPeriod = 0, deliveryPeriod = DefaultDeliveryPeriod, deliveryPolicy = Policy.OnDemand } = {}) {
    if (typeof speed !== "number" || !Number.isFinite(speed) || speed < 0) throw new RangeError(`speed must be a finite number, zero or more, got ${speed}`);
    for (const [name, period] of [["tickPeriod", tickPeriod], ["deliveryPeriod", deliveryPeriod]]) {
      if (!Number.isInteger(period) || period < 0) throw new RangeError(`${name} must be an integer, zero or more, got ${period}`);
    }
    if (!Object.values(Policy).includes(deliveryPolicy)) throw new TypeError(`deliveryPolicy must be a DeliveryPolicy, got ${deliveryPolicy}`);
    return Object.freeze({ speed, tickPeriod, deliveryPeriod, deliveryPolicy });
  }
  // dataclasses.replace(config, **changes): a copy with some fields changed, checked again.
  const replaceConfig = (config, changes) => engineConfig({ ...config, ...changes });
  const sameConfig = (a, b) => ConfigFields.every((field) => a[field] === b[field]);
  const changedFields = (a, b) => ConfigFields.filter((field) => a[field] !== b[field]);

  // The parameters of a simulation: a frozen record of values, whose fields marked reset recreate the
  // state when they change (field(metadata={"reset": True})). The model keeps the names of those fields
  // beside the values, as dataclasses.fields() reads them in the code.
  function simulationParameters(values, resetFields = []) {
    return Object.freeze({ values: Object.freeze({ ...values }), resetFields: Object.freeze([...resetFields]) });
  }
  const sameParameters = (a, b) => a === b || (a !== null && b !== null && Object.keys(a.values).length === Object.keys(b.values).length
    && Object.keys(a.values).every((key) => Object.is(a.values[key], b.values[key])));
  // needsReset(old, new): true if a field marked reset has another value.
  function needsReset(old, fresh) {
    if (old === null && fresh === null) return false;
    if (old === null || fresh === null) throw new TypeError("needsReset() compares parameters of one type");
    return fresh.resetFields.some((key) => !Object.is(old.values[key], fresh.values[key]));
  }
  // parametersFromDict(parameters, changes): a copy, some fields changed by their names; an unknown name
  // raises, as ValueError in the code, and changes nothing.
  function parametersFromDict(parameters, changes) {
    for (const key of Object.keys(changes)) {
      if (!(key in parameters.values)) throw new RangeError(`${key}: not a parameter`);
    }
    return simulationParameters({ ...parameters.values, ...changes }, parameters.resetFields);
  }

  // ====== Threads and event loops (the model) ======

  class Timer {
    constructor(thread, name, handler) {
      this.thread = thread;
      this.name = name;
      this.handler = handler;
      this.active = false;
      this.interval = 0;
      this.dueAt = 0;
      this.queuedAt = 0;
      this.restarted = false;
      thread.timers.push(this);
    }

    start(milliseconds) {
      this.interval = Math.max(0, Math.round(milliseconds * 1000));
      this.active = true;
      this.dueAt = this.thread.world.now + this.interval;
      this.queuedAt = this.dueAt;
      this.restarted = true;
    }

    // Its place among the events of an iteration (rule 1). A timer of 0 ms is an event that Qt posts
    // again at the end of each handler (Windows dispatcher, ZeroTimerEvent; measured, 10 of 10): an
    // event posted during the handler passes before the next tick.
    instant() {
      return this.interval === 0 ? this.queuedAt : this.dueAt;
    }

    stop() {
      this.active = false;
    }

    isActive() {
      return this.active;
    }
  }

  // The GIL: one thread at a time runs Python. A waiting thread gets it when
  // the holder releases it (end of its Python work, numpy, a blocking wait,
  // back to Qt's event loop), or after a switch interval of 5 ms.
  class Gil {
    constructor(world) {
      this.world = world;
      this.holder = null;
      this.waiters = [];
      this.lastSwitch = 0;
    }

    get enabled() {
      return this.world.options.gil && this.world.threaded;
    }

    acquire(thread) {
      if (!this.enabled || this.holder === thread) return true;
      if (this.holder === null) {
        this.holder = thread;
        this.lastSwitch = this.world.now;
        return true;
      }
      if (!this.waiters.includes(thread)) {
        this.waiters.push(thread);
        thread.gilWaitSince = this.world.now;
      }
      return false;
    }

    release(thread) {
      if (this.holder !== thread) return;
      this.holder = null;
      if (this.waiters.length > 0) {
        const next = this.waiters.shift();
        this.holder = next;
        this.lastSwitch = this.world.now;
        next.receiveGil();
      }
    }

    switchAt() {
      if (this.waiters.length === 0) return Infinity;
      return Math.max(this.lastSwitch, this.waiters[0].gilWaitSince) + SwitchInterval;
    }
  }

  // Rule 1: the rank of an event in an iteration. 0: posted by Qt (signals, commands, actions of
  // the code, the drain of a flow setting), in the order of the instants with the due timers; 1: the paint request; 2: a click
  // of the user, an input event, delivered after the posted events (review 32, 10 of 10 per case).
  function rankOf(event) {
    const m = event.message;
    if (!m) return 0;
    if (m.kind === "click" && m.source === "user") return 2;
    if (m.kind === "paintRequest") return 1;
    return 0;
  }

  class Thread {
    constructor(world, id) {
      this.world = world;
      this.id = id;
      this.queue = [];
      this.timers = [];
      this.batch = [];
      this.dueTimers = [];
      this.gen = null;
      this.span = null;
      this.work = null;
      this.wait = null;
      this.gilWaitSince = 0;
      this.interruptionRequested = false;
      this.quitRequested = false;
      this.finished = false;
      this.freeAt = 0;
      this.firing = null;
    }

    isIdle() {
      return this.gen === null;
    }

    holdsGil() {
      return this.world.gil.holder === this;
    }

    nextAction(now) {
      if (this.finished) return Infinity;
      if (this.gen !== null) {
        if (this.wait !== null) {
          if (this.wait.until()) return now;
          return this.wait.deadline;
        }
        const work = this.work;
        if (work === null) return now;
        if (!work.running) return Infinity;
        let next = work.segStart + work.remaining;
        if (work.gil && this.holdsGil()) next = Math.min(next, Math.max(this.world.gil.switchAt(), now));
        return next;
      }
      if (this.freeAt > now) return this.freeAt;
      if (this.quitRequested || this.batch.length > 0 || this.dueTimers.length > 0) return now;
      let next = Infinity;
      if (this.queue.length > 0) next = Math.min(next, this.queue[0].at);
      for (const timer of this.timers) if (timer.active) next = Math.min(next, timer.dueAt);
      return Math.max(next, now);
    }

    act(now) {
      if (this.gen !== null) {
        if (this.wait !== null) {
          const done = this.wait.until();
          const block = this.wait.block;
          block.end = now;
          if (!done) block.timedOut = true;
          this.wait = null;
          this.resume(done);
          return;
        }
        const work = this.work;
        if (work === null) {
          this.resume(undefined);
          return;
        }
        const elapsed = now - work.segStart;
        if (elapsed >= work.remaining - 1e-9) {
          work.seg.end = now;
          this.work = null;
          this.resume(undefined);
          return;
        }
        // The switch interval has elapsed and another thread waits: hand the GIL over.
        work.remaining -= elapsed;
        work.seg.end = now;
        this.world.gil.release(this);
        this.world.gil.acquire(this);
        this.waitForGil();
        return;
      }
      if (this.quitRequested) {
        this.finish();
        return;
      }
      // A click of the user waiting in the iteration passes after an event that Qt posts during the
      // iteration (rule 1; qt_clic_tour_du_tic.py, case B): such an event joins the iteration,
      // before the clicks. A paint request does not (case B, chained), nor a timer due during the
      // iteration (case A).
      if (this.batch.length > 0 && rankOf(this.batch[0]) === 2) {
        const arrived = this.queue.filter((event) => event.at <= now && rankOf(event) === 0);
        if (arrived.length > 0) {
          this.queue = this.queue.filter((event) => !arrived.includes(event));
          arrived.sort((a, b) => rankOf(a) - rankOf(b) || a.at - b.at || a.seq - b.seq);
          this.batch = arrived.concat(this.batch);
        }
      }
      // The events and the timers of the iteration, in the order of their instants (rule 1): a timer
      // due before an event arrived passes first.
      const timerFirst = this.dueTimers.length > 0 && this.batch.length > 0
        && this.dueTimers[0].active && (rankOf(this.batch[0]) > 0 || this.dueTimers[0].instant() < this.batch[0].at);
      if (this.batch.length > 0 && !timerFirst) {
        const event = this.batch.shift();
        if (event.message) event.message.handled = now;
        this.run(event.name, event.run, event.message, "event");
        return;
      }
      if (this.dueTimers.length > 0) {
        const timer = this.dueTimers.shift();
        if (!timer.active || timer.dueAt > now) return;
        const due = timer.dueAt;
        // A late repeating timer fires once; the missed due times are lost and
        // the next one stays on the original grid.
        if (timer.interval > 0) {
          while (timer.dueAt <= now) timer.dueAt += timer.interval;
        } else {
          timer.dueAt = now;
        }
        this.world.timerFires.push({ th: this.id, name: timer.name, due, at: now });
        timer.restarted = false;
        this.firing = timer;
        this.run(timer.name, timer.handler, null, "timer");
        return;
      }
      // A new iteration of the event loop.
      this.batch = this.queue.filter((event) => event.at <= now)
        .sort((a, b) => rankOf(a) - rankOf(b) || a.at - b.at || a.seq - b.seq);
      this.queue = this.queue.filter((event) => event.at > now);
      this.dueTimers = this.timers.filter((timer) => timer.active && timer.dueAt <= now)
        .sort((a, b) => a.instant() - b.instant());
    }

    run(name, handler, message, origin) {
      const world = this.world;
      // `cause`: the kind of the message that starts the handler (click, notification, paintRequest,
      // command), kept when the message itself is forgotten (prune); null for a timer.
      this.span = { id: world.nextId++, th: this.id, name, start: world.now, end: null, origin,
                    message: message ? message.id : null, cause: message ? message.kind : null };
      world.spans.push(this.span);
      const previous = world.current;
      world.current = this;
      let result;
      try {
        result = handler();
      } finally {
        world.current = previous;
      }
      if (result && typeof result.next === "function") {
        this.gen = result;
        this.resume(undefined);
      } else {
        this.closeSpan();
      }
    }

    resume(value) {
      const world = this.world;
      const previous = world.current;
      world.current = this;
      try {
        for (;;) {
          let step;
          try {
            step = this.gen.next(value);
          } catch (error) {
            world.uncaught.push({ th: this.id, at: world.now, error: String(error) });
            this.gen = null;
            this.closeSpan();
            return;
          }
          value = undefined;
          if (step.done) {
            this.gen = null;
            this.closeSpan();
            return;
          }
          const request = step.value;
          if (request.wait) {
            // A blocking wait releases the GIL.
            world.gil.release(this);
            const block = { th: this.id, start: world.now, end: null, kind: "wait", label: request.label || "",
                            span: this.span.id };
            world.blocks.push(block);
            this.wait = { until: request.wait, deadline: world.now + (request.timeout ?? Infinity), block };
            return;
          }
          const busy = Math.max(0, request.busy || 0);
          if (busy === 0) continue;
          const gil = request.gil !== false;
          if (!gil) world.gil.release(this);
          this.work = { remaining: busy, gil, request, running: false, seg: null, segStart: world.now };
          if (!gil || world.gil.acquire(this)) this.startSegment();
          else this.waitForGil();
          return;
        }
      } finally {
        world.current = previous;
      }
    }

    startSegment() {
      const world = this.world;
      const work = this.work;
      const request = work.request;
      work.running = true;
      work.segStart = world.now;
      // A piece of work cut by a GIL hand-over is drawn in several segments; only the first starts it.
      work.seg = { th: this.id, start: world.now, end: world.now + work.remaining, kind: request.kind || "work",
                   label: request.label || "", detail: request.detail ?? null, numpy: !work.gil, span: this.span.id,
                   first: !work.started && !request.continued };
      work.started = true;
      world.blocks.push(work.seg);
    }

    waitForGil() {
      const world = this.world;
      const work = this.work;
      work.running = false;
      work.seg = { th: this.id, start: world.now, end: null, kind: "gil", label: "GIL", span: this.span.id,
                   waitingFor: work.request.kind };
      world.blocks.push(work.seg);
    }

    receiveGil() {
      const work = this.work;
      if (work === null || work.running) return;
      work.seg.end = this.world.now;
      this.startSegment();
    }

    closeSpan() {
      if (this.span !== null) {
        this.span.end = this.world.now;
        this.span = null;
      }
      // A timer of 0 ms is posted again at the end of its handler, unless the handler restarted it.
      if (this.firing !== null) {
        if (!this.firing.restarted) this.firing.queuedAt = this.world.now;
        this.firing = null;
      }
      // Back to Qt's event loop: the GIL is released.
      this.world.gil.release(this);
      // Dispatching an event is never free: this also guarantees that time advances.
      this.freeAt = this.world.now + DispatchCost;
    }

    finish() {
      this.finished = true;
      for (const event of this.queue.concat(this.batch)) if (event.message) event.message.dropped = true;
      this.queue = [];
      this.batch = [];
      this.dueTimers = [];
      this.world.marks.push({ th: this.id, at: this.world.now, kind: "finished" });
    }
  }

  // ====== Shared tools (snapshot_mailbox.py and its neighbours in simulab/core/) ======

  class SnapshotMailbox {
    constructor(world) {
      this.world = world;
      this.snapshot = null;
      this.pending = false;
    }

    put(snapshot) {
      this.snapshot = snapshot;
      const notify = !this.pending;
      this.pending = true;
      this.world.mailboxLog.push({ at: this.world.now, op: "put", step: snapshot.stepCount, notify });
      return notify;
    }

    take() {
      const snapshot = this.snapshot;
      this.snapshot = null;
      this.pending = false;
      this.world.mailboxLog.push({ at: this.world.now, op: "take", step: snapshot ? snapshot.stepCount : null });
      return snapshot;
    }
  }

  // Counterfactual, never in the real engine: a box that keeps every snapshot
  // and notifies for each one. It shows why the real box has a single slot.
  class QueueingMailbox {
    constructor(world) {
      this.world = world;
      this.items = [];
    }

    get snapshot() {
      return this.items.length > 0 ? this.items[this.items.length - 1] : null;
    }

    get pending() {
      return this.items.length > 0;
    }

    put(snapshot) {
      this.items.push(snapshot);
      this.world.mailboxLog.push({ at: this.world.now, op: "put", step: snapshot.stepCount, notify: true, queued: this.items.length });
      return true;
    }

    take() {
      const snapshot = this.items.length > 0 ? this.items.shift() : null;
      this.world.mailboxLog.push({ at: this.world.now, op: "take", step: snapshot ? snapshot.stepCount : null, queued: this.items.length });
      return snapshot;
    }
  }

  class WindowMeter {
    constructor(window, clock) {
      this.window = window;
      this.clock = clock;
      this.rate = 0;
      this.load = 0;
      this.restart();
    }

    restart() {
      this.start = this.clock();
      this.count = 0;
      this.busy = 0;
    }

    reset() {
      this.rate = 0;
      this.load = 0;
      this.restart();
    }

    add(busy, count = 1) {
      this.count += count;
      this.busy += busy;
      const elapsed = this.clock() - this.start;
      if (elapsed >= this.window) {
        this.rate = this.count / elapsed;
        this.load = Math.min(this.busy / elapsed, 1);
        this.restart();
      }
    }
  }

  // ====== The team's simulation: a ball that bounces on the floor ======

  class SimulatedFailure extends Error {}

  // Without the option parameters, the ball declares none: parameters() gives null and its gravity is an
  // attribute, which a modification changes. With it ({ values, reset }), the ball reads its gravity and its
  // starting height there, at each step and at each reset; the engine alone changes them (T-670).
  // Its proposed configuration is the option engineConfig ({ speed, tickPeriod }), EngineConfig() without it.
  class BouncingBall {
    constructor(world, options) {
      this.world = world;
      this.dtValue = options.dt;
      this.stepCost = options.stepCost;
      this.copyCost = options.copyCost;
      this.gravity = 9.81;
      this.proposed = options.engineConfig || {};
      this.parameterValues = options.parameters ? simulationParameters(options.parameters.values, options.parameters.reset) : null;
      this.failNext = false;
      this.failAtStep = null;
      this.copies = 0;
      this.resetState();
    }

    get dt() {
      return this.dtValue;
    }

    engineConfig() {
      return engineConfig(this.proposed);
    }

    parameters() {
      return this.parameterValues;
    }

    // simulation_contract._assignParameters(simulation, parameters): the engine alone calls it, in its thread.
    assignParameters(parameters) {
      if (this.parameterValues === null) throw new TypeError("the simulation declares no parameters");
      this.parameterValues = parameters;
    }

    // A value of the parameters, when they declare it; the attribute otherwise.
    read(name) {
      return this.parameterValues !== null && name in this.parameterValues.values ? this.parameterValues.values[name] : this[name];
    }

    resetState() {
      this.height = this.parameterValues !== null && "height" in this.parameterValues.values ? this.parameterValues.values.height : 1.0;
      this.velocity = 0.0;
      this.failNext = false;
      this.stepsDone = 0;
    }

    *reset() {
      yield { busy: this.copyCost, kind: "reset", label: "reset()" };
      this.resetState();
    }

    *step() {
      const numpy = this.stepCost * this.world.options.numpyShare;
      yield { busy: this.stepCost - numpy, kind: "step", label: "step()" };
      if (numpy > 0) yield { busy: numpy, kind: "step", label: "step()", gil: false, continued: true };
      if (this.failNext || this.stepsDone + 1 === this.failAtStep) {
        this.failNext = false;
        this.failAtStep = null;
        throw new SimulatedFailure("simulated failure in step()");
      }
      // Read at each step: a gravity changed in live applies at the next one.
      this.velocity -= this.read("gravity") * this.dtValue;
      this.height += this.velocity * this.dtValue;
      if (this.height < 0) {
        this.height = -this.height;
        this.velocity = -this.velocity;
      }
      this.stepsDone += 1;
    }

    *frozenState() {
      yield { busy: this.copyCost, kind: "copy", label: "frozenState()" };
      this.copies += 1;
      return Object.freeze({ height: this.height, velocity: this.velocity });
    }
  }

  // ====== The worker (_QSimulationWorker), in the engine thread ======

  class Worker {
    // config: the configuration of the start, the default of the engine; only the speed, the tick and the
    // flow count here.
    constructor(world, simulation, mailbox, config = engineConfig()) {
      this.world = world;
      this.simulation = simulation;
      this.mailbox = mailbox;
      this.timer = new Timer(world.engineThread, "runTick", () => this.runTick());
      this.runState = RunState.Stopped;
      this.policy = config.deliveryPolicy;
      this.speed = config.speed;
      this.tickPeriodMs = config.tickPeriod;
      // The parameters applied last, by a request or adopted after a modification; the number of the last
      // request received, 0 before the first.
      this.appliedParameters = simulation.parameters();
      this.parametersRequest = 0;
      this.stepCount = 0;
      this.time = 0.0;
      this.accumulatorNs = 0;
      this.lastTickNs = 0;
      this.lagging = false;
      this.awaitingAck = false;
      this.requested = false;
      this.publishedStep = -1;
      // Simulation.finished, read after each step, reset and modification (T-380). A simulation of the
      // model without this property never finishes: undefined reads as false.
      this.finished = false;
      this.halted = false;
      this.haltDone = false;
      this.lastTick = null;
      const seconds = () => this.clock() / 1e9;
      this.stepMeter = new WindowMeter(0.5, seconds);
      this.copyMeter = new WindowMeter(0.5, seconds);
    }

    clock() {
      return pyRound(this.world.now * 1000);
    }

    *startRunning() {
      if (this.halted || this.runState !== RunState.Stopped || this.finished) return;
      this.accumulatorNs = 0;
      this.lastTickNs = this.clock();
      this.lagging = false;
      this.resetMeters();
      this.setRunState(RunState.Running);
      if (!this.awaitingAck) this.timer.start(this.tickPeriodMs);
    }

    *pauseRunning() {
      if (this.halted || this.runState !== RunState.Running) return;
      this.timer.stop();
      this.lagging = false;
      this.resetMeters();
      this.setRunState(RunState.Stopped);
      try {
        yield* this.publish();
      } catch (error) {
        this.fail(error);
      }
    }

    *togglePause() {
      if (this.runState === RunState.Running) yield* this.pauseRunning();
      else yield* this.startRunning();
    }

    *stepOnce() {
      if (this.halted || this.runState !== RunState.Stopped || this.awaitingAck || this.finished) return;
      try {
        yield* this.advance(1, this.readDt(), null);
        yield* this.publish();
      } catch (error) {
        this.fail(error);
      }
    }

    // A tick at rest (T-716, D33, D46): the work of a running tick, with the tick period for the time
    // elapsed and no deadline, as _QSimulationWorker.tickOnce and __advanceTick(manual=True). In slow
    // motion it may make no step; at the fastest tick and in lockstep, one. It publishes, even without a step.
    *tickOnce() {
      if (this.halted || this.runState !== RunState.Stopped || this.awaitingAck || this.finished) return;
      try {
        const dt = this.readDt();
        if (this.policy === Policy.Lockstep || this.tickPeriodMs === 0) {
          yield* this.advance(1, dt, null);
        } else {
          const dtNs = pyRound(dt * 1e9);
          this.accumulatorNs += pyRound(this.tickPeriodMs * 1000000 * this.speed);
          const owed = Math.floor(this.accumulatorNs / dtNs);
          const done = yield* this.advance(owed, dt, null);
          this.accumulatorNs -= done * dtNs;
          // Only the end of the simulation, or the halt of the thread, stops it short.
          if (done < owed) this.accumulatorNs %= dtNs;
        }
        // A tick at rest is never late; the end it may reach is not a delay either.
        this.lagging = false;
        yield* this.publish();
      } catch (error) {
        this.fail(error);
      }
    }

    *resetSimulation() {
      if (this.halted) return;
      this.timer.stop();
      try {
        yield* this.simulation.reset();
        this.finished = Boolean(this.simulation.finished);
      } catch (error) {
        this.fail(error);
        return;
      }
      this.stepCount = 0;
      this.time = 0.0;
      this.accumulatorNs = 0;
      this.lagging = false;
      this.awaitingAck = false;
      this.publishedStep = -1;
      this.resetMeters();
      this.setRunState(RunState.Stopped);
      try {
        yield* this.publish();
      } catch (error) {
        this.fail(error);
      }
    }

    // With reset, the reset follows in the same handler: no tick in between, a single publication.
    // A modification that raises is not followed by the reset. A modification that changes the
    // parameters is announced to the facade (parametersAdopted), even when it raises.
    *modifySimulation(modification, reset = false) {
      if (this.halted || this.runState === RunState.Error) return;
      try {
        yield { busy: this.world.options.modifyCost, kind: "modify", label: "modification(simulation)" };
        modification(this.simulation);
      } catch (error) {
        this.announceChangedParameters();
        this.fail(error);
        return;
      }
      this.announceChangedParameters();
      if (reset) {
        yield* this.resetSimulation();
        return;
      }
      try {
        // Without reset, a modification that finishes the simulation stops a running engine, as a step does.
        this.finished = Boolean(this.simulation.finished);
        if (this.finished && this.runState === RunState.Running) yield* this.stopAtEnd();
        else if (this.runState === RunState.Stopped) yield* this.publish();
      } catch (error) {
        this.fail(error);
      }
    }

    // The whole configuration in one command: the fields that differ apply, between two ticks, none in
    // between. The period of delivery concerns the facade only; the steps owed restart from zero only
    // when the period of the tick changes.
    applyConfig(config) {
      if (config.speed !== this.speed) this.setSpeed(config.speed);
      if (config.tickPeriod !== this.tickPeriodMs) this.setTickPeriod(config.tickPeriod);
      if (config.deliveryPolicy !== this.policy) this.setDeliveryPolicy(config.deliveryPolicy);
    }

    // The parameters of the request number `request`: kept, then a reset if a field marked reset changes.
    // Stopped, a publication follows; running, the effect comes at the next step, and a change in live that
    // finishes the simulation stops it. A finished simulation stays finished without a reset. In error,
    // they are kept only (SPEC_configuration.md §3.7).
    *applyParameters(parameters, request) {
      this.parametersRequest = request;
      if (this.halted) return;
      try {
        const old = this.simulation.parameters();
        this.simulation.assignParameters(parameters);
        this.appliedParameters = parameters;
        if (this.runState === RunState.Error) return;
        if (needsReset(old, parameters)) {
          yield* this.resetSimulation();
          return;
        }
        if (this.runState === RunState.Running) {
          this.finished = Boolean(this.simulation.finished);
          if (this.finished) yield* this.stopAtEnd();
        } else {
          // Only a reset leaves the end: a finished simulation stays finished, without reading finished.
          if (!this.finished) this.finished = Boolean(this.simulation.finished);
          yield* this.publish();
        }
      } catch (error) {
        this.fail(error);
      }
    }

    // A modification may assign new parameters: the facade adopts them, unless a later request replaces them.
    announceChangedParameters() {
      const current = this.simulation.parameters();
      if (current !== this.appliedParameters && !sameParameters(current, this.appliedParameters)) {
        this.appliedParameters = current;
        const request = this.parametersRequest;
        this.world.emitToGui("parametersAdopted", (facade) => facade.adoptParameters(current, request));
      }
    }

    setSpeed(factor) {
      this.speed = sanitizedSpeed(factor);
    }

    setTickPeriod(milliseconds) {
      this.tickPeriodMs = Math.max(Math.trunc(milliseconds), 0);
      this.accumulatorNs = 0;
      this.lastTickNs = this.clock();
      if (this.timer.isActive()) this.timer.start(this.tickPeriodMs);
    }

    setDeliveryPolicy(policy) {
      this.policy = policy;
      this.requested = false;
      this.acceptAcknowledgement();
    }

    acknowledgeSnapshot(stepCount) {
      if (stepCount === this.publishedStep) this.acceptAcknowledgement();
      else this.world.marks.push({ th: "engine", at: this.world.now, kind: "staleAck", step: stepCount });
    }

    *deliverOnDemand() {
      if (this.halted || this.runState === RunState.Error || this.requested) return;
      if (this.stepCount === this.publishedStep) {
        this.requested = true;
        return;
      }
      try {
        yield* this.publish();
      } catch (error) {
        this.fail(error);
      }
    }

    *runTick() {
      if (this.halted || this.runState !== RunState.Running || this.awaitingAck) return;
      // A tick that fell due before the halt command is served first: it starts no step (T-148).
      if (this.world.current && this.world.current.interruptionRequested) return;
      const info = { at: this.world.now, mode: "fastest", owed: 1, done: 0, lagging: false };
      this.lastTick = info;
      try {
        const dt = this.readDt();
        let done;
        if (this.policy === Policy.Lockstep || this.tickPeriodMs === 0) {
          info.mode = this.policy === Policy.Lockstep ? "lockstep" : "fastest";
          done = yield* this.advance(1, dt, null);
          this.lagging = false;
        } else {
          info.mode = "paced";
          const dtNs = pyRound(dt * 1e9);
          const now = this.clock();
          info.elapsedNs = now - this.lastTickNs;
          info.accumulatorBeforeNs = this.accumulatorNs;
          this.accumulatorNs += pyRound((now - this.lastTickNs) * this.speed);
          this.lastTickNs = now;
          // Option stepPerTick (B 4): the program shown makes one step per tick, whatever the time
          // elapsed; it keeps no remainder (task 11, n° 5).
          const owed = this.world.options.stepPerTick ? 1 : Math.floor(this.accumulatorNs / dtNs);
          info.accumulatorNs = this.accumulatorNs;
          info.dtNs = dtNs;
          info.owed = owed;
          // Option noDeadline (B 6): no limit, the tick makes every step owed; its deadline is never
          // reached, and never drawn.
          const limited = !this.world.options.noDeadline;
          info.deadline = limited ? now / 1000 + this.tickPeriodMs * 1000 : Infinity;
          if (!limited) info.unbounded = true;
          // The budget of a tick is its own period: at least one step, then the deadline rules.
          done = yield* this.advance(owed, dt, limited ? now + this.tickPeriodMs * 1000000 : null);
          this.accumulatorNs -= done * dtNs;
          if (this.world.options.stepPerTick) this.accumulatorNs = 0;
          this.lagging = done < owed;
          if (this.lagging) {
            info.droppedNs = this.accumulatorNs - (this.accumulatorNs % dtNs);
            this.accumulatorNs %= dtNs;
          }
          info.accumulatorAfterNs = this.accumulatorNs;
        }
        info.done = done;
        info.lagging = this.lagging;
        info.end = this.world.now;
        this.world.tickLog.push(info);
        if (this.world.options.program) {
          // The program of route b calls update() at every tick, even one that owes no step (x0.25).
          if (this.world.options.program === "paint") this.world.view.requestPaint(this.stepCount);
        } else if (this.finished) {
          // The step that finishes the simulation closes the tick: Stopped, and the final state published whatever the flow.
          yield* this.stopAtEnd();
        } else if (done > 0 && (this.policy !== Policy.OnDemand || this.requested)) {
          yield* this.publish();
        }
      } catch (error) {
        this.fail(error);
      }
    }

    halt() {
      this.halted = true;
      this.timer.stop();
      this.haltDone = true;
    }

    readDt() {
      const dt = this.simulation.dt;
      if (typeof dt !== "number" || !Number.isFinite(dt) || dt <= 0) {
        throw new Error(`Simulation.dt must be a positive finite number of seconds, got ${dt}`);
      }
      if (pyRound(dt * 1e9) === 0) throw new Error(`Simulation.dt must be at least one nanosecond, got ${dt}`);
      return dt;
    }

    *advance(count, dt, deadlineNs) {
      const thread = this.world.current;
      const start = this.clock();
      let done = 0;
      try {
        while (done < count && !this.finished) {
          // Each piece of work of a step carries its number, the one its snapshot will report:
          // the figures write it in the step, in the box and in the drawing.
          const number = this.stepCount + done + 1;
          const work = this.simulation.step();
          for (let r = work.next(); !r.done; r = work.next(yield { ...r.value, detail: number }));
          done += 1;
          // Read after each step: no step follows the one that ends the simulation.
          this.finished = Boolean(this.simulation.finished);
          if (deadlineNs !== null && this.clock() >= deadlineNs) break;
          if (thread.interruptionRequested) break;
        }
      } finally {
        this.stepCount += done;
        this.time += done * dt;
        this.stepMeter.add((this.clock() - start) / 1e9, done);
      }
      return done;
    }

    *publish() {
      if (this.world.options.program) {
        if (this.world.options.program === "paint") this.world.view.requestPaint(this.stepCount);
        return;
      }
      const dt = this.readDt();
      const start = this.clock();
      const frozenState = yield* this.simulation.frozenState();
      this.copyMeter.add((this.clock() - start) / 1e9);
      const snapshot = Object.freeze({
        time: this.time, stepCount: this.stepCount, dt, state: frozenState,
        stepsPerSecond: this.stepMeter.rate, lagging: this.lagging,
        computeLoad: this.stepMeter.load, copyLoad: this.copyMeter.load, finished: this.finished,
        // The parameters in force at the publication, without a copy: they are frozen (Snapshot.parameters).
        parameters: this.simulation.parameters(),
      });
      this.publishedStep = this.stepCount;
      this.requested = false;
      if (this.policy === Policy.Lockstep) {
        this.awaitingAck = true;
        this.timer.stop();
        // Drawn by the figures: the timer stays stopped until the acknowledgement.
        this.world.marks.push({ th: "engine", at: this.world.now, kind: "timerStop" });
      }
      const notify = this.mailbox.put(snapshot);
      // The synchronous and pulled flows are already bounded by the
      // acknowledgement or the request: they always notify.
      if (notify || this.policy !== Policy.Latest) this.world.emitToGui("deliveryReady", (facade) => facade.deliverNotifiedSnapshot());
    }

    acceptAcknowledgement() {
      this.awaitingAck = false;
      if (this.halted || this.runState !== RunState.Running || this.timer.isActive()) return;
      this.accumulatorNs = 0;
      this.lastTickNs = this.clock();
      this.timer.start(this.tickPeriodMs);
      this.world.marks.push({ th: "engine", at: this.world.now, kind: "timerStart" });
    }

    // Like a pause, but the final state is published whatever the flow: the interface must see the end.
    *stopAtEnd() {
      this.timer.stop();
      this.lagging = false;
      this.resetMeters();
      this.setRunState(RunState.Stopped);
      yield* this.publish();
    }

    resetMeters() {
      this.stepMeter.reset();
      this.copyMeter.reset();
    }

    fail(error) {
      // The exception, at the instant it is raised: the end of the method that raises it.
      this.world.marks.push({ th: this.world.current ? this.world.current.id : "engine", at: this.world.now, kind: "exception" });
      this.timer.stop();
      this.awaitingAck = false;
      // The message first: a slot of runStateChanged(Error) can read it.
      const message = teamTraceback(error);
      if (!this.world.options.program) this.world.emitToGui("errorOccurred", (facade) => facade.recordError(message));
      this.setRunState(RunState.Error);
    }

    setRunState(runState) {
      if (runState !== this.runState) {
        this.runState = runState;
        this.world.runStateLog.push({ at: this.world.now, who: "worker", runState });
        // A simple program has no engine: its run state is its own, nothing to signal.
        if (this.world.options.program) this.world.facade.recordRunState(runState);
        else this.world.emitToGui("runStateChanged", (facade) => facade.recordRunState(runState));
      }
    }
  }

  // ====== The facade (QSimulationEngine), in the GUI thread ======

  class Facade {
    // config: the default of the engine (QSimulationEngine.defaultConfig()), read by the world in the
    // configuration that the simulation proposes. The default parameters are those the worker reads in
    // the simulation, before the thread of the engine starts.
    constructor(world, worker, mailbox, config = engineConfig()) {
      this.world = world;
      this.worker = worker;
      this.mailbox = mailbox;
      this.runState = RunState.Stopped;
      this.errorMessage = "";
      this.lastSnapshot = null;
      this.defaultConfigValue = config;
      this.configValue = config;
      this.defaultParametersValue = worker.appliedParameters;
      this.parametersValue = this.defaultParametersValue;
      // The number of the last request of parameters sent to the worker.
      this.parametersRequest = 0;
      this.requestPending = false;
      this.drainPending = false;
      // Only for the settings before the origin of a figure (explainer.js, buildWorld): the drain is
      // served in the setting itself, where the box is still empty.
      this.drainAtOnce = false;
      this.shutDown = false;
      this.delivered = 0;
      this.deliveryMeter = new WindowMeter(0.5, () => world.now / 1e6);
      this.deliveryTimer = new Timer(world.gui, "__pollDelivery", () => this.pollDelivery());
    }

    // The fields of the configuration asked for, as the accessors of the engine read them.
    get speed() { return this.configValue.speed; }
    get tickPeriodMs() { return this.configValue.tickPeriod; }
    get deliveryPeriodMs() { return this.configValue.deliveryPeriod; }
    get policy() { return this.configValue.deliveryPolicy; }

    // The end of the constructor, in the thread of the interface: the periodic delivery runs from
    // the start (without it, the pulled flow would deliver state 0, then nothing more), then the
    // first request.
    construct() {
      if (!this.world.options.program && this.deliveryPeriodMs > 0) this.deliveryTimer.start(this.deliveryPeriodMs);
      this.requestSnapshot();
    }

    // True if the last snapshot delivered is that of a finished simulation (Snapshot.finished).
    isFinished() {
      return this.lastSnapshot !== null && Boolean(this.lastSnapshot.finished);
    }

    // Commands: each one posts a queued signal to the worker.
    start() { return this.send("_startRequested", (w) => w.startRunning()); }
    pause() { return this.send("_pauseRequested", (w) => w.pauseRunning()); }
    togglePause() { return this.send("_togglePauseRequested", (w) => w.togglePause()); }
    stepOnce() { return this.send("_stepRequested", (w) => w.stepOnce()); }
    tickOnce() { return this.send("_tickRequested", (w) => w.tickOnce()); }
    reset() { return this.send("_resetRequested", (w) => w.resetSimulation()); }

    // modify(f, { reset: true }): one signal for both, so that no tick runs in between.
    modify(modification, { reset = false } = {}) {
      if (typeof modification !== "function") throw new TypeError("modification must be callable");
      this.send("_modificationRequested", (w) => w.modifySimulation(modification, Boolean(reset)));
    }

    *shutdown() {
      if (this.shutDown) return;
      this.shutDown = true;
      this.deliveryTimer.stop();
      if (this.world.threaded) yield* this.world.stopEngineThread();
      else this.worker.halt();
      if (this.runState !== RunState.Stopped) {
        this.runState = RunState.Stopped;
        this.world.runStateLog.push({ at: this.world.now, who: "facade", runState: this.runState });
        this.emitDirect("runStateChanged");
      }
      this.emitDirect("shutDownChanged");
    }

    // A signal of the facade emitted in the thread of the interface, a direct call to its slots:
    // no queue, no wait (E l. 455-458, 473-539). Kept as a mark, at the instant of the emission.
    emitDirect(name) {
      const span = this.world.current && this.world.current.span ? this.world.current.span.id : null;
      this.world.marks.push({ th: "gui", at: this.world.now, kind: "direct", name, span });
    }

    // ====== The configuration (T-670): config() asked for, up to date as soon as a setter returns ======

    config() { return this.configValue; }
    defaultConfig() { return this.defaultConfigValue; }

    // The whole configuration. Equal to the current one: nothing, no signal. Otherwise, in this order: kept,
    // sent to the worker in one command (_configRequested, which names the fields changed), the delivery
    // restarted only if its period or its flow changed, then configChanged, once.
    *setConfig(config) {
      if (!config || !ConfigFields.every((field) => field in config)) throw new TypeError("config must be an EngineConfig");
      // Checked as EngineConfig checks itself, then kept as given, as the code keeps the object it receives.
      const checked = engineConfig(config);
      yield* this.applyConfig(Object.isFrozen(config) ? config : checked);
    }

    *restoreDefaultConfig() {
      yield* this.setConfig(this.defaultConfigValue);
    }

    // The four setters of a field, kept for good: each one brings its value back as before (an invalid
    // speed is 0, a negative period is 0), then goes through the configuration.
    *setSpeed(factor) {
      yield* this.applyConfig(replaceConfig(this.configValue, { speed: sanitizedSpeed(factor) }));
    }

    *setTickPeriod(milliseconds) {
      yield* this.applyConfig(replaceConfig(this.configValue, { tickPeriod: Math.max(Math.trunc(milliseconds), 0) }));
    }

    *setDeliveryPeriod(milliseconds) {
      yield* this.applyConfig(replaceConfig(this.configValue, { deliveryPeriod: Math.max(Math.trunc(milliseconds), 0) }));
    }

    *setDeliveryPolicy(policy) {
      if (!Object.values(Policy).includes(policy)) throw new TypeError("policy must be a DeliveryPolicy");
      yield* this.applyConfig(replaceConfig(this.configValue, { deliveryPolicy: policy }));
    }

    // The whole configuration in one command: the worker applies its fields between two ticks, none in
    // between. After shutdown(), the configuration asked for still changes, and nothing reaches the thread.
    *applyConfig(config) {
      const old = this.configValue;
      if (sameConfig(config, old)) return false;
      this.configValue = config;
      this.send("_configRequested", (w) => w.applyConfig(config), { changed: changedFields(old, config) });
      if (!this.shutDown && (config.deliveryPeriod !== old.deliveryPeriod || config.deliveryPolicy !== old.deliveryPolicy)) {
        // A request of the previous flow would never be served.
        if (config.deliveryPolicy !== old.deliveryPolicy) this.requestPending = false;
        yield* this.restartDelivery();
      }
      this.emitDirect("configChanged");
      return true;
    }

    // ====== The parameters (T-670): parameters() asked for, up to date as soon as a change returns ======

    parameters() { return this.parametersValue; }
    defaultParameters() { return this.defaultParametersValue; }

    // The whole parameters. Equal to the current ones: nothing, no signal. Otherwise, in this order: kept,
    // the request numbered and sent to the worker, behind the commands already sent, then parametersChanged.
    setParameters(parameters) {
      if (this.defaultParametersValue === null) throw new TypeError("the simulation declares no parameters");
      if (!parameters || !parameters.values) throw new TypeError("parameters must be parameters of the simulation");
      if (sameParameters(parameters, this.parametersValue)) return;
      this.parametersValue = parameters;
      this.parametersRequest += 1;
      const request = this.parametersRequest;
      const work = this.send("_parametersRequested", (w) => w.applyParameters(parameters, request));
      this.emitDirect("parametersChanged");
      return work;
    }

    // Some fields by their names, applied on the parameters asked for: two changes in a row add up.
    changeParameters(changes) {
      if (this.defaultParametersValue === null) throw new TypeError("the simulation declares no parameters");
      return Object.keys(changes).length ? this.setParameters(parametersFromDict(this.parametersValue, changes)) : undefined;
    }

    restoreDefaultParameters() {
      return this.defaultParametersValue !== null ? this.setParameters(this.defaultParametersValue) : undefined;
    }

    // The default configuration and parameters, then a reset: the simulation starts again from its
    // initial state, even from Error.
    *restoreDefaults() {
      yield* this.restoreDefaultConfig();
      // In a simple program (option program), the work of a command runs here; otherwise it is queued.
      for (const work of [this.restoreDefaultParameters(), this.reset()]) if (work) yield* work;
    }

    // A modification changed the parameters. A later request, still on its way, replaces them anyway.
    adoptParameters(parameters, request) {
      if (this.shutDown || request !== this.parametersRequest || sameParameters(parameters, this.parametersValue)) return;
      this.parametersValue = parameters;
      this.emitDirect("parametersChanged");
    }

    // A command: a queued signal to the worker; in a simple program (option program), a direct
    // call, whose work the caller runs (the generator returned). meta: what the message carries for the
    // figures (the fields of a configuration changed).
    send(name, call, meta = null) {
      if (this.shutDown) return undefined;
      if (this.world.options.program) return call(this.worker);
      this.world.postToEngine(name, () => call(this.worker), meta);
      return undefined;
    }

    *restartDelivery() {
      if (this.world.options.program) return;
      // Deliver what waits in the box: a box left full would silence the notifications of the new
      // configuration. The delivery waits for the next turn of the event loop (the drain, posted):
      // snapshotReady is never emitted inside a public call.
      if (this.drainAtOnce) yield* this.forwardSnapshot();
      else this.scheduleDrain();
      if (this.deliveryPeriodMs > 0 && this.policy !== Policy.Lockstep) this.deliveryTimer.start(this.deliveryPeriodMs);
      else this.deliveryTimer.stop();
      if (this.policy === Policy.OnDemand && this.deliveryPeriodMs === 0) this.requestSnapshot();
    }

    requestSnapshot() {
      if (this.world.options.program) return;
      if (!this.requestPending) {
        this.requestPending = true;
        this.send("_snapshotRequested", (w) => w.deliverOnDemand());
      }
    }

    // One drain at most waits in the queue, whatever the number of settings. An event that the
    // interface posts to itself, of rank 0 (rule 1; doc 42), drawn as a lone point on the queue line.
    scheduleDrain() {
      if (this.drainPending || this.shutDown) return;
      this.drainPending = true;
      this.world.post(this.world.gui, "__drainMailbox", () => this.drainMailbox(), { kind: "drain" });
    }

    *drainMailbox() {
      this.drainPending = false;
      if (!this.shutDown) yield* this.forwardSnapshot();
    }

    *forwardSnapshot() {
      const snapshot = this.mailbox.take();
      if (snapshot === null) return;
      // The model has no mark of reset in the box (simulationReset is not modelled): a reset between
      // two finished snapshots, which the engine sees by that mark, is not seen here (T-380).
      const wasFinished = this.isFinished();
      this.lastSnapshot = snapshot;
      const start = this.world.now;
      // snapshotReady, emitted in a direct call: its slot, the view's, runs at once (E l. 593).
      this.emitDirect("snapshotReady");
      yield* this.world.view.showSnapshot(snapshot);
      this.delivered += 1;
      this.deliveryMeter.add((this.world.now - start) / 1e6);
      if (snapshot.finished && !wasFinished) this.emitDirect("simulationFinished");
      if (this.policy === Policy.Lockstep) {
        // The slots of snapshotReady have run: the next tick may start.
        const step = snapshot.stepCount;
        this.send("_acknowledgeRequested", (w) => w.acknowledgeSnapshot(step));
      }
    }

    *deliverNotifiedSnapshot() {
      if (this.shutDown || (this.policy === Policy.Latest && this.deliveryPeriodMs > 0)) return;
      yield* this.forwardSnapshot();
      if (this.policy === Policy.OnDemand) {
        this.requestPending = false;
        if (this.deliveryPeriodMs === 0) this.requestSnapshot();
      }
    }

    *pollDelivery() {
      if (this.policy === Policy.Latest) yield* this.forwardSnapshot();
      else if (this.policy === Policy.OnDemand) this.requestSnapshot();
    }

    recordRunState(runState) {
      if (this.shutDown) return;
      if (runState === RunState.Running) this.deliveryMeter.reset();
      else if (runState === RunState.Stopped) this.errorMessage = "";
      this.runState = runState;
      this.world.runStateLog.push({ at: this.world.now, who: "facade", runState });
      // The facade's own signal, to the panel: a direct call (E l. 626).
      this.emitDirect("runStateChanged");
    }

    recordError(message) {
      if (this.shutDown) return;
      this.errorMessage = message;
      this.emitDirect("errorOccurred");
    }
  }

  // ====== The view: the slot of snapshotReady, then a merged paint request ======

  class View {
    constructor(world) {
      this.world = world;
      this.received = null;
      this.painted = null;
      this.paintPending = false;
      this.frames = 0;
      this.frameMeter = new WindowMeter(0.5, () => world.now / 1e6);
    }

    *showSnapshot(snapshot) {
      yield { busy: this.world.options.slotCost, kind: "slot", label: "showSnapshot()", detail: snapshot.stepCount };
      this.received = snapshot;
      this.update();
    }

    // QWidget.update(): a paint request in the queue of the interface, merged with the one that
    // already waits there. Recorded as an event of the queue (kind paintRequest).
    update() {
      if (this.paintPending) return;
      this.paintPending = true;
      this.world.post(this.world.gui, "paintEvent", () => this.paint(), { kind: "paintRequest" });
    }

    // A simple program (option program): the tick asks for a drawing of its last step.
    requestPaint(stepCount) {
      this.received = { stepCount: stepCount };
      this.update();
    }

    *paint() {
      this.paintPending = false;
      const snapshot = this.received;
      yield { busy: this.world.options.paintCost, kind: "paint", label: "paintEvent()",
              detail: snapshot ? snapshot.stepCount : null };
      this.painted = snapshot;
      this.frames += 1;
      this.frameMeter.add(this.world.options.paintCost / 1e6);
    }
  }

  // ====== The world: two threads, the engine, a recorder ======

  const Defaults = Object.freeze({
    threaded: true,
    dt: 0.010,           // simulated seconds per step
    stepCost: 3000,      // microseconds of wall time per step
    copyCost: 600,       // per snapshot
    slotCost: 400,       // the slots of snapshotReady
    paintCost: 3000,     // one paintEvent
    clickCost: 200,      // the GUI handling a click
    modifyCost: 300,     // a modification function
    gil: true,           // model the GIL: one thread runs Python at a time
    numpyShare: 0.75,    // part of a step spent in numpy, without the GIL
    queueAll: false,     // counterfactual box that keeps every snapshot
    program: null,       // one thread: a simple program, "steps" or "paint" (see the header)
    stepPerTick: false,  // the program makes one step per tick, the time elapsed aside (B 4)
    noDeadline: false,   // the program has no limit of the tick: every step owed is made (B 6)
    construction: false, // the construction of the engine is an action of the application, at 0
    engineConfig: null,  // the configuration the simulation proposes, { speed, tickPeriod }; EngineConfig() without it
    parameters: null,    // the parameters of the simulation, { values, reset: [names] }; none without it
  });

  class World {
    constructor(options = {}) {
      this.options = Object.assign({}, Defaults, options);
      this.threaded = this.options.threaded;
      this.now = 0;
      this.nextId = 1;
      this.seq = 0;
      this.blocks = [];
      this.spans = [];
      this.messages = [];
      this.marks = [];
      this.timerFires = [];
      this.mailboxLog = [];
      this.runStateLog = [];
      this.tickLog = [];
      this.uncaught = [];
      this.warnings = [];
      this.external = [];
      this.current = null;
      this.gil = new Gil(this);
      this.gui = new Thread(this, "gui");
      this.engineThread = this.threaded ? new Thread(this, "engine") : this.gui;
      this.mailbox = this.options.queueAll ? new QueueingMailbox(this) : new SnapshotMailbox(this);
      this.simulation = new BouncingBall(this, this.options);
      // The default of the engine, read once in its constructor, before its thread starts: the speed and
      // the tick that the simulation proposes, the delivery of EngineConfig() (SPEC_configuration.md §2.2).
      const preferred = this.simulation.engineConfig();
      this.defaultConfig = engineConfig({ speed: preferred.speed, tickPeriod: preferred.tickPeriod });
      this.worker = new Worker(this, this.simulation, this.mailbox, this.defaultConfig);
      this.view = new View(this);
      this.facade = new Facade(this, this.worker, this.mailbox, this.defaultConfig);
      // The facade's constructor runs in the GUI thread and asks for a first snapshot. With the
      // option construction (layer 5), the construction is an action of the code of the
      // application at 0, a block of its own, that ends with that request.
      if (this.options.construction) {
        this.user("construire", (facade) => facade.construct(), "code");
      } else {
        this.current = this.gui;
        this.facade.construct();
        this.current = null;
      }
    }

    threads() {
      return this.threaded ? [this.gui, this.engineThread] : [this.gui];
    }

    // A message keeps the handler that posts it (`span`, null outside any handler): the figures
    // colour a signal of the interface after the work that emits it (doc 22).
    post(thread, name, run, meta) {
      const message = meta === null ? null : {
        id: this.nextId++, name, from: this.current ? this.current.id : "user", to: thread.id,
        span: this.current && this.current.span ? this.current.span.id : null,
        posted: this.now, handled: null, dropped: false, kind: meta && meta.kind ? meta.kind : "signal",
        ...(meta && meta.source ? { source: meta.source } : {}),
        ...(meta && meta.changed ? { changed: meta.changed } : {}),
      };
      if (message) this.messages.push(message);
      if (thread.finished) {
        if (message) message.dropped = true;
        return message;
      }
      thread.queue.push({ at: this.now, seq: this.seq++, name, run, message });
      return message;
    }

    // meta: what the message carries besides its name, for the figures (the fields of a configuration).
    postToEngine(name, run, meta = null) {
      this.post(this.engineThread, name, run, { kind: "command", ...(meta || {}) });
    }

    // After shutdown(), the facade ignores the signals of the engine still in its queue: such a
    // message is handled, but marked ignored.
    emitToGui(signal, slot) {
      const message = this.post(this.gui, signal, () => {
        if (this.facade.shutDown) message.ignored = true;
        return slot(this.facade);
      }, { kind: "notification" });
    }

    // An action handled by the GUI thread, which then calls the facade. Its source is its trigger:
    // "user" (a click, a key) or "code" (the rest of the application, which the figure does not
    // show). The engine sees only the call, whatever the source.
    // `cost`: the duration of this action, in microseconds; clickCost by default (task 11, n° 6).
    user(label, action, source = "user", cost = null) {
      this.post(this.gui, label, () => this.clickHandler(label, action, cost), { kind: "click", source });
    }

    *clickHandler(label, action, cost = null) {
      yield { busy: cost === null ? this.options.clickCost : cost, kind: "click", label };
      const result = action(this.facade);
      if (result && typeof result.next === "function") yield* result;
    }

    // Schedules an action at a given wall time (scenarios), from the user by default.
    at(time, label, action, source = "user", cost = null) {
      this.external.push({ at: time, label, action, source, cost });
      this.external.sort((a, b) => a.at - b.at);
    }

    *stopEngineThread() {
      const thread = this.engineThread;
      if (thread.finished) return;
      thread.interruptionRequested = true;
      // The timer must be stopped in its own thread, before the event loop quits.
      this.post(thread, "halt", () => this.worker.halt(), { kind: "command" });
      while (!(yield { wait: () => this.worker.haltDone, timeout: 1000000, label: "waitUntilHalted(1.0)" })) {
        this.warnings.push({ at: this.now, text: "QSimulationEngine: still waiting for the engine thread to finish" });
      }
      thread.quitRequested = true;
      while (!(yield { wait: () => thread.finished, timeout: 1000000, label: "thread.wait(1000)" })) {
        this.warnings.push({ at: this.now, text: "QSimulationEngine: still waiting for the engine thread to finish" });
      }
    }

    advanceTo(end) {
      for (let guard = 0; guard < 1000000; guard += 1) {
        let best = null;
        let bestTime = Infinity;
        for (const thread of this.threads()) {
          const time = thread.nextAction(this.now);
          if (time < bestTime) {
            bestTime = time;
            best = thread;
          }
        }
        const external = this.external.length > 0 ? this.external[0].at : Infinity;
        if (external <= bestTime && external <= end) {
          const action = this.external.shift();
          this.now = Math.max(this.now, action.at);
          this.user(action.label, action.action, action.source, action.cost);
          continue;
        }
        if (bestTime > end) {
          this.now = Math.max(this.now, end);
          return;
        }
        this.now = Math.max(this.now, bestTime);
        best.act(this.now);
      }
      throw new Error("advanceTo: too many actions without progress");
    }

    // Forgets what ended before `time`, to bound memory.
    prune(time) {
      const keep = (item) => (item.end === null || item.end === undefined || item.end >= time);
      this.blocks = this.blocks.filter(keep);
      this.spans = this.spans.filter(keep);
      this.messages = this.messages.filter((m) => m.handled === null || m.handled >= time || m.posted >= time);
      this.marks = this.marks.filter((m) => m.at >= time);
      this.timerFires = this.timerFires.filter((f) => f.at >= time);
      // The last deposit not taken yet stays: the box holds it, and a take after `time` takes it
      // (doc 36, n° 18: without it, the widest view showed a take from an empty box).
      const before = this.mailboxLog.filter((e) => e.at < time);
      const last = before.length ? before[before.length - 1] : null;
      const held = last && last.op === "put" ? last : null;
      this.mailboxLog = this.mailboxLog.filter((e) => e.at >= time || e === held);
      this.runStateLog = this.runStateLog.filter((e) => e.at >= time);
      this.tickLog = this.tickLog.filter((e) => e.end >= time);
    }
  }

  function pyRound(value) {
    const floor = Math.floor(value);
    const diff = value - floor;
    if (diff > 0.5) return floor + 1;
    if (diff < 0.5) return floor;
    return floor % 2 === 0 ? floor : floor + 1;
  }

  function sanitizedSpeed(factor) {
    return Number.isFinite(factor) && factor > 0 ? factor : 0;
  }

  function teamTraceback(error) {
    const name = error && error.constructor ? error.constructor.name : "Exception";
    const kind = name === "SimulatedFailure" ? "SimulatedFailure" : name === "Error" ? "ValueError" : name;
    return "Traceback (most recent call last):\n"
      + '  File "bouncing_ball.py", line 42, in step\n'
      + "    raise SimulatedFailure(...)\n"
      + `${kind}: ${error && error.message ? error.message : error}`;
  }

  return { RunState, Policy, Defaults, DefaultDeliveryPeriod, World, Thread, Timer, SnapshotMailbox, QueueingMailbox, WindowMeter, BouncingBall,
           SimulatedFailure, Worker, Facade, View, Gil, pyRound, engineConfig, simulationParameters, needsReset, parametersFromDict };
}));
