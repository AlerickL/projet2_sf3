/*
 * The figures of the first layer (the system and its evolution), drawn in a
 * canvas like the chronograms: same fonts, same colours, text at its real
 * size. Each figure has two parts: on the left, the notion (the state, the
 * sequence of states, the samples of the trajectory); on the right, a ball
 * bouncing vertically, which moves with the time shown on the left.
 *
 * The ball falls from 1 m without losing energy, so that its motion repeats.
 * The exact state comes from the closed formula; the computed states from
 * the transition f (semi-implicit Euler, bounce by reflection), as a program
 * would compute them.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Layer1Figures = factory();
}(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const G = 9.81;
  const H = 1.0;
  const Period = 2 * Math.sqrt((2 * H) / G);

  // The exact state at time t: a parabola repeated every Period, starting at rest at the top.
  function exact(t) {
    const w = (((t + Period / 2) % Period) + Period) % Period - Period / 2;
    return { h: H - (G / 2) * w * w, v: -G * w };
  }

  // The transition f over dt. At the bounce, the position is reflected and the speed set from
  // the energy before the step: the bounce itself neither creates nor destroys energy, so the gap
  // with the exact motion comes from the division of time alone.
  function transition(s, dt) {
    const energy = G * s.h + (s.v * s.v) / 2;
    let v = s.v - G * dt;
    let h = s.h + v * dt;
    if (h < 0) {
      h = -h;
      v = Math.sqrt(Math.max(0, 2 * (energy - G * h)));
    }
    return { h, v };
  }

  function computed(dt, count) {
    const states = [{ h: H, v: 0 }];
    while (states.length <= count) states.push(transition(states[states.length - 1], dt));
    return states;
  }

  const fmt = (x, digits = 2) => x.toFixed(digits).replace(".", ",").replace("-", "−");

  // The effect of a time step on the simulation, over the 2 s of the figure of the time: the
  // number of steps, the mean gap with the exact ball, and the highest computed state between the
  // first and the second bounce (the exact ball goes back up to H).
  const Span = 2;
  function effectOf(dt) {
    const states = computed(dt, Math.round(Span / dt));
    const gap = states.reduce((sum, s, k) => sum + Math.abs(s.h - exact(k * dt).h), 0) / states.length;
    const bounces = [];
    for (let k = 1; k < states.length; k += 1) if (states[k].v > 0 && states[k - 1].v <= 0) bounces.push(k);
    const arc = states.slice(bounces[0], bounces[1] ?? states.length);
    return { steps: states.length - 1, gap, apex: Math.max(...arc.map((s) => s.h)) };
  }

  // The choices of time step, each half the previous one (task 12, n° 18), written with the same
  // number of digits so that the halving reads at a glance.
  const TimeSteps = [0.2, 0.1, 0.05, 0.025, 0.0125];
  const CostWords = { 2: "deux", 4: "quatre", 8: "huit", 16: "seize" };
  // The tooltip of a choice of time step, with the cost compared to the largest step.
  function effectText(dt) {
    const e = effectOf(dt);
    const cost = Math.round(TimeSteps[0] / dt);
    const work = cost === 1 ? "" : `, ${CostWords[cost] || cost} fois plus de calcul qu'à ${fmt(TimeSteps[0], 4)} s`;
    return `${e.steps} pas pour ${Span} s simulées${work}. Écart moyen avec la balle exacte : ${fmt(e.gap)} m. ` +
      `Après le premier rebond, la balle calculée remonte à ${fmt(e.apex)} m au plus, au lieu de ${fmt(H)} m.`;
  }
  const Sub = "₀₁₂₃₄₅₆₇₈₉";
  const sub = (n) => String(n).split("").map((d) => Sub[d]).join("");

  const Mono = "11px 'IBM Plex Mono', ui-monospace, monospace";
  const Sans = "600 11.5px 'IBM Plex Sans', system-ui, sans-serif";
  const Small = "11.5px 'IBM Plex Sans', system-ui, sans-serif";
  const Math_ = (size = 14) => `italic ${size}px 'Cambria Math', 'STIX Two Math', 'Latin Modern Math', serif`;
  const MathUp = (size = 14) => `${size}px 'Cambria Math', 'STIX Two Math', 'Latin Modern Math', serif`;

  function colors() {
    const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return {
      ink: css("--ink"), muted: css("--muted"), grid: css("--grid"), line: css("--line"), panel: css("--panel"),
      state: css("--box"), annot: css("--annot"), bg: css("--bg"),
      // The yellow of the new, unless the reader hides it (the class no-novelty on the root).
      novelty: document.documentElement.classList.contains("no-novelty") ? null : css("--novelty"),
    };
  }

  // The mark of the new in a figure: an underline alone, 3 px, in the yellow of the new (doc 18,
  // §3; task 13, n° 6, doc 40, n° 17). Nothing when the reader hides the marks.
  function freshLine(g, c, x0, x1, y) {
    if (!c.novelty) return;
    g.fillStyle = c.novelty;
    g.fillRect(x0, y, x1 - x0, 3);
  }

  // Sizes the canvas for its design width: 1:1 when there is room, centred; scaled down otherwise,
  // but never below a legible size: the figure then scrolls sideways inside its frame.
  const MinScale = 0.62;

  function setup(canvas, design, height) {
    const ratio = window.devicePixelRatio || 1;
    const frame = canvas.parentElement;
    const room = frame.clientWidth - parseFloat(getComputedStyle(frame).paddingLeft) - parseFloat(getComputedStyle(frame).paddingRight);
    const scale = Math.max(MinScale, Math.min(1, room / design));
    const width = Math.max(room, design * scale);
    canvas.style.width = `${width}px`;
    const shown = height * scale;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(shown * ratio);
    canvas.style.height = `${shown}px`;
    canvas.dataset.scale = String(scale);
    const g = canvas.getContext("2d");
    g.setTransform(ratio * scale, 0, 0, ratio * scale, ratio * Math.max(0, (width - design * scale) / 2), 0);
    g.clearRect(-1000, -10, design + 2000, height + 20);
    g.textBaseline = "middle";
    return g;
  }

  function arrowHead(g, x, y, angle, size = 6) {
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(x - size * Math.cos(angle - 0.45), y - size * Math.sin(angle - 0.45));
    g.lineTo(x - size * Math.cos(angle + 0.45), y - size * Math.sin(angle + 0.45));
    g.closePath();
    g.fill();
  }

  function axis(g, c, x0, y0, x1, y1) {
    g.strokeStyle = c.muted;
    g.fillStyle = c.muted;
    g.lineWidth = 1.3;
    g.beginPath();
    g.moveTo(x0, y0);
    g.lineTo(x1, y1);
    g.stroke();
    arrowHead(g, x1, y1, Math.atan2(y1 - y0, x1 - x0));
    g.lineWidth = 1;
  }

  // A dimension line between two points, with open arrow heads and a label in italics.
  function cote(g, color, x0, y0, x1, y1, label, dx = 0, dy = -9) {
    g.strokeStyle = color;
    g.fillStyle = color;
    g.lineWidth = 1.2;
    g.beginPath();
    g.moveTo(x0, y0);
    g.lineTo(x1, y1);
    g.stroke();
    const angle = Math.atan2(y1 - y0, x1 - x0);
    for (const [x, y, a] of [[x0, y0, angle + Math.PI], [x1, y1, angle]]) {
      g.beginPath();
      g.moveTo(x - 6 * Math.cos(a - 0.5), y - 6 * Math.sin(a - 0.5));
      g.lineTo(x, y);
      g.lineTo(x - 6 * Math.cos(a + 0.5), y - 6 * Math.sin(a + 0.5));
      g.stroke();
    }
    g.lineWidth = 1;
    g.font = Math_(14);
    g.textAlign = "center";
    g.fillText(label, (x0 + x1) / 2 + dx, (y0 + y1) / 2 + dy);
  }

  function ground(g, c, x0, x1, y) {
    g.strokeStyle = c.muted;
    g.lineWidth = 1.3;
    g.beginPath();
    g.moveTo(x0, y);
    g.lineTo(x1, y);
    g.stroke();
    g.lineWidth = 1;
    for (let x = x0 + 8; x <= x1; x += 10) {
      g.beginPath();
      g.moveTo(x, y);
      g.lineTo(x - 6, y + 6);
      g.stroke();
    }
  }

  // A column vector in brackets: rows of text, centred on (x, y).
  function columnVector(g, c, x, y, rows, color, font = Mono) {
    g.font = font;
    const width = Math.max(...rows.map((r) => g.measureText(r).width)) + 16;
    const height = rows.length * 17 + 6;
    g.strokeStyle = color;
    g.lineWidth = 1.2;
    g.beginPath();
    g.moveTo(x - width / 2 + 5, y - height / 2);
    g.lineTo(x - width / 2, y - height / 2);
    g.lineTo(x - width / 2, y + height / 2);
    g.lineTo(x - width / 2 + 5, y + height / 2);
    g.moveTo(x + width / 2 - 5, y - height / 2);
    g.lineTo(x + width / 2, y - height / 2);
    g.lineTo(x + width / 2, y + height / 2);
    g.lineTo(x + width / 2 - 5, y + height / 2);
    g.stroke();
    g.lineWidth = 1;
    g.fillStyle = c.ink;
    g.textAlign = "center";
    rows.forEach((row, i) => g.fillText(row, x, y - ((rows.length - 1) * 17) / 2 + i * 17));
    return width;
  }

  // The panel of the bouncing ball: balls side by side, each at its height, over a hatched ground.
  function ballPanel(g, c, x, width, top, bottom, balls) {
    ground(g, c, x, x + width, bottom);
    const scale = (bottom - top - 24) / H;
    const step = width / (balls.length + 1);
    balls.forEach((ball, i) => {
      const bx = x + step * (i + 1);
      const by = bottom - 9 - ball.h * scale;
      g.beginPath();
      g.arc(bx, by, 9, 0, Math.PI * 2);
      if (ball.outline) {
        g.strokeStyle = ball.color;
        g.lineWidth = 1.6;
        g.setLineDash([3, 2]);
        g.stroke();
        g.setLineDash([]);
        g.lineWidth = 1;
      } else {
        g.fillStyle = ball.color;
        g.fill();
      }
      if (ball.label) {
        g.fillStyle = c.muted;
        g.font = Small;
        g.textAlign = "center";
        g.fillText(ball.label, bx, bottom + 18);
      }
    });
  }

  // A run of formula text: [text, italic] pieces, left-aligned from x; returns the end.
  function formulaText(g, pieces, x, y, size = 15) {
    g.textAlign = "left";
    for (const [text, italic] of pieces) {
      g.font = italic ? Math_(size) : MathUp(size);
      g.fillText(text, x, y);
      x += g.measureText(text).width + (italic ? 1 : 0);
    }
    return x;
  }

  // A time axis from x0 to x1 over [0, span] seconds, with a marker at t.
  function timeAxis(g, c, x0, x1, y, span, t, label) {
    const x = (u) => x0 + (u / span) * (x1 - x0 - 16);
    axis(g, c, x0, y, x1, y);
    g.font = Math_(14);
    g.fillStyle = c.muted;
    g.textAlign = "left";
    g.fillText("t", x1 + 6, y);
    g.font = Mono;
    g.textAlign = "center";
    for (let u = 0; u <= span + 1e-9; u += 0.5) {
      g.strokeStyle = c.muted;
      g.beginPath();
      g.moveTo(x(u), y - 4);
      g.lineTo(x(u), y + 4);
      g.stroke();
      g.fillText(`${fmt(u, u % 1 ? 1 : 0)} s`, x(u), y + 16);
    }
    const xm = x(t);
    g.fillStyle = c.ink;
    g.beginPath();
    g.moveTo(xm, y - 6);
    g.lineTo(xm - 5, y - 15);
    g.lineTo(xm + 5, y - 15);
    g.closePath();
    g.fill();
    g.font = Mono;
    g.textAlign = "center";
    g.fillText(label, xm, y - 26);
    return x;
  }

  // ====== 1.1 The state ======

  const StateSpan = 2;

  function drawState(g, c, t) {
    const s = exact(t);
    const shown = t % StateSpan;
    // Left: the instant t on the time axis.
    timeAxis(g, c, 40, 380, 128, StateSpan, shown, `t = ${fmt(shown)} s`);
    g.fillStyle = c.muted;
    g.font = Small;
    g.textAlign = "left";
    g.fillText("l'instant dont l'état est montré", 40, 178);
    // Centre: the state vector and its values.
    g.strokeStyle = c.state;
    g.lineWidth = 1.6;
    g.strokeRect(440, 40, 230, 136);
    g.lineWidth = 1;
    g.fillStyle = c.ink;
    const end = formulaText(g, [["𝒔(", false], ["t", true], [") =", false]], 458, 86);
    columnVector(g, c, end + 36, 86, ["h(t)", "v(t)"], c.ink, Math_(14));
    g.font = Mono;
    g.textAlign = "left";
    g.fillStyle = c.ink;
    g.fillText(`h = ${fmt(s.h)} m`, 458, 136);
    g.fillText(`v = ${fmt(s.v)} m/s`, 458, 154);
    freshLine(g, c, 440, 670, 180);
    // Right: the ball, its height h and its velocity v.
    const groundY = 186;
    const scale = 140;
    const bx = 820;
    const bottom = groundY - s.h * scale;
    ground(g, c, 720, 890, groundY);
    g.strokeStyle = c.muted;
    g.setLineDash([2, 3]);
    g.beginPath();
    g.moveTo(742, bottom);
    g.lineTo(bx - 4, bottom);
    g.stroke();
    g.setLineDash([]);
    if (s.h > 0.06) {
      cote(g, c.annot, 750, groundY, 750, bottom, "h", -12, 0);
      freshLine(g, c, 733, 743, (groundY + bottom) / 2 + 5);
    }
    g.fillStyle = c.state;
    g.beginPath();
    g.arc(bx, bottom - 11, 11, 0, Math.PI * 2);
    g.fill();
    if (Math.abs(s.v) > 0.15) {
      const y0 = bottom - 11;
      // At least 12 px of arrow out of the ball, whatever the speed (doc 40, n° 28).
      const y1 = y0 - Math.sign(s.v) * Math.max(Math.abs(s.v) * 10, 13 + 12);
      g.strokeStyle = c.annot;
      g.fillStyle = c.annot;
      g.lineWidth = 1.8;
      g.beginPath();
      g.moveTo(bx, y0 + Math.sign(-s.v) * 13);
      g.lineTo(bx, y1);
      g.stroke();
      g.lineWidth = 1;
      arrowHead(g, bx, y1, s.v < 0 ? Math.PI / 2 : -Math.PI / 2);
      g.font = Math_(14);
      g.textAlign = "left";
      // The name 3 px clear of the ball.
      g.fillText("v", bx + 14, (y0 + Math.sign(-s.v) * 13 + y1) / 2);
      freshLine(g, c, bx + 13, bx + 23, (y0 + Math.sign(-s.v) * 13 + y1) / 2 + 6);
    }
  }

  // ====== 1.2 The step ======

  const StepDt = 0.05;

  function drawSteps(g, c, k) {
    const states = computed(StepDt, k);
    const visible = 6;
    const first = Math.max(0, k - visible + 1);
    const axisY = 182;
    const xOf = (i) => 110 + (i - first) * 112;
    // The names of the rows of each state vector, once, on the left.
    g.font = Math_(14);
    g.fillStyle = c.muted;
    g.textAlign = "right";
    g.fillText("h (m)", 66, 83);
    g.fillText("v (m/s)", 66, 100);
    axis(g, c, 40, axisY, 712, axisY);
    g.font = Math_(14);
    g.fillStyle = c.muted;
    g.textAlign = "left";
    g.fillText("t", 718, axisY);
    for (let i = first; i <= k; i += 1) {
      const x = xOf(i);
      const current = i === k;
      g.globalAlpha = current ? 1 : 0.6;
      g.strokeStyle = c.muted;
      g.beginPath();
      g.moveTo(x, axisY - 4);
      g.lineTo(x, axisY + 4);
      g.stroke();
      g.fillStyle = c.ink;
      g.font = MathUp(13);
      g.textAlign = "center";
      g.fillText(i === 0 ? "0" : `${i === 1 ? "" : i}Δt`, x, axisY + 17);
      g.font = MathUp(15);
      g.fillText(`𝒔${sub(i)}`, x, 46);
      columnVector(g, c, x, 92, [fmt(states[i].h), fmt(states[i].v)], current ? c.state : c.ink);
      // The transition from the previous state.
      if (i > first) {
        const x0 = xOf(i - 1) + 32;
        const x1 = x - 32;
        g.strokeStyle = c.annot;
        g.fillStyle = c.annot;
        g.lineWidth = 1.5;
        g.beginPath();
        g.moveTo(x0, 82);
        g.quadraticCurveTo((x0 + x1) / 2, 64, x1, 82);
        g.stroke();
        g.lineWidth = 1;
        arrowHead(g, x1, 82, Math.atan2(82 - 73, x1 - (x0 + x1) / 2));
        g.font = Math_(14);
        g.textAlign = "center";
        g.fillText("f", (x0 + x1) / 2, 62);
        if (i > k - 2) freshLine(g, c, (x0 + x1) / 2 - 6, (x0 + x1) / 2 + 6, 66);
      }
      g.globalAlpha = 1;
    }
    if (k > first) {
      cote(g, c.annot, xOf(k - 1), 150, xOf(k), 150, "Δt", 0, -9);
      freshLine(g, c, (xOf(k - 1) + xOf(k)) / 2 - 11, (xOf(k - 1) + xOf(k)) / 2 + 11, 146.5);
    }
    // The marker of the current step, under the axis.
    const xm = xOf(k);
    g.fillStyle = c.ink;
    g.beginPath();
    g.moveTo(xm, axisY + 26);
    g.lineTo(xm - 5, axisY + 34);
    g.lineTo(xm + 5, axisY + 34);
    g.closePath();
    g.fill();
    g.font = MathUp(13);
    g.textAlign = "left";
    g.fillText(`k = ${k}`, xm + 9, axisY + 31);
    ballPanel(g, c, 760, 120, 30, 182, [{ h: states[k].h, color: c.state, label: `état 𝒔${sub(k)}` }]);
  }

  // ====== 1.3 The simulated time ======

  const TimeSpan = 2;

  function drawTime(g, c, t, dt) {
    const x = (u) => 60 + (u / TimeSpan) * 640;
    const y = (h) => 190 - (h / 1.05) * 156;
    axis(g, c, 60, 190, 712, 190);
    axis(g, c, 60, 190, 60, 22);
    g.font = Math_(14);
    g.fillStyle = c.muted;
    g.textAlign = "left";
    g.fillText("t", 718, 190);
    g.fillText("h", 48, 20);
    g.font = Mono;
    g.textAlign = "center";
    for (const u of [0, 0.5, 1, 1.5, 2]) {
      g.strokeStyle = c.muted;
      g.beginPath();
      g.moveTo(x(u), 186);
      g.lineTo(x(u), 194);
      g.stroke();
      g.fillText(`${fmt(u, u % 1 ? 1 : 0)} s`, x(u), 205);
    }
    g.textAlign = "right";
    for (const h of [0.5, 1]) g.fillText(`${fmt(h, 1)} m`, 54, y(h));
    // The exact trajectory, entirely, dashed.
    g.strokeStyle = c.muted;
    g.setLineDash([5, 4]);
    g.lineWidth = 1.3;
    g.beginPath();
    for (let u = 0; u <= TimeSpan + 1e-9; u += 0.01) {
      const p = exact(u);
      if (u === 0) g.moveTo(x(u), y(p.h));
      else g.lineTo(x(u), y(p.h));
    }
    g.stroke();
    g.setLineDash([]);
    g.lineWidth = 1;
    // The computed samples up to t.
    const count = Math.floor(t / dt + 1e-9);
    const states = computed(dt, Math.floor(TimeSpan / dt + 1e-9));
    for (let k = 0; k <= count; k += 1) {
      const px = x(k * dt);
      g.strokeStyle = c.line;
      g.beginPath();
      g.moveTo(px, 190);
      g.lineTo(px, y(states[k].h));
      g.stroke();
      g.fillStyle = c.state;
      g.beginPath();
      // Smaller samples when they crowd: never wider than the gap between two of them.
      g.arc(px, y(states[k].h), Math.max(1.6, Math.min(3.5, (x(dt) - x(0)) * 0.4)), 0, Math.PI * 2);
      g.fill();
    }
    // The marker of the time shown on the right.
    g.strokeStyle = c.ink;
    g.globalAlpha = 0.5;
    g.beginPath();
    g.moveTo(x(t), 26);
    g.lineTo(x(t), 190);
    g.stroke();
    g.globalAlpha = 1;
    // Legend, under the axis.
    g.strokeStyle = c.muted;
    g.setLineDash([5, 4]);
    g.beginPath();
    g.moveTo(60, 226);
    g.lineTo(88, 226);
    g.stroke();
    g.setLineDash([]);
    g.fillStyle = c.muted;
    g.font = Small;
    g.textAlign = "left";
    g.fillText("trajectoire exacte", 96, 226);
    g.fillStyle = c.state;
    g.beginPath();
    g.arc(244, 226, 3.5, 0, Math.PI * 2);
    g.fill();
    g.fillStyle = c.muted;
    g.fillText(`états calculés, Δt = ${fmt(dt, 4)} s`, 256, 226);
    freshLine(g, c, 238, 256 + g.measureText(`états calculés, Δt = ${fmt(dt, 4)} s`).width, 232);
    const k = Math.min(count, states.length - 1);
    ballPanel(g, c, 740, 150, 30, 190, [
      { h: exact(t).h, color: c.ink, outline: true, label: "exacte" },
      { h: states[k].h, color: c.state, label: "calculée" },
    ]);
  }

  // ====== Controllers ======

  const Designs = {
    // `focus`: where the new element of the figure starts, in design units. A figure that scrolls
    // in its frame opens there (doc 40, n° 2): the state vector, the cote h, the arrow v.
    state: { design: 900, height: 200, focus: 430, label: "La balle au-dessus du sol, sa hauteur h et sa vitesse v, et son vecteur d'état." },
    // steps: the two applications of f and the dimension Δt, then the current state (task 9, n° 1).
    steps: { design: 900, height: 232, focus: 300, label: "La suite des états calculés, chacun obtenu du précédent par la fonction f, et la balle à l'état courant." },
    time: { design: 900, height: 240, label: "La trajectoire exacte de la balle et ses échantillons calculés ; à droite, la balle exacte et la balle calculée." },
  };

  // onEnd: kept for the caller; since task 12 (n° 18) the playbacks loop and never call it.
  function create(kind, figure, onEnd) {
    const spec = Designs[kind];
    const canvas = document.createElement("canvas");
    canvas.className = "chrono";
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", spec.label);
    // The canvas scrolls sideways in a frame of its own when the figure is wider than the page.
    const scroller = document.createElement("div");
    scroller.className = "l1-scroll";
    scroller.append(canvas);
    figure.append(scroller);
    const controls = document.createElement("div");
    controls.className = "fig-controls";
    figure.append(controls);

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const model = { t: kind === "state" ? 0.2 : TimeSpan, k: 4, dt: 0.1 };
    let frame = null;
    let last = null;
    let stepClock = 0;

    function render() {
      const g = setup(canvas, spec.design, spec.height);
      const c = colors();
      if (kind === "state") drawState(g, c, model.t);
      else if (kind === "steps") drawSteps(g, c, model.k);
      else drawTime(g, c, model.t, model.dt);
    }

    function button(text, action, pressed) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "btn small";
      b.innerHTML = text;
      if (pressed !== undefined) b.setAttribute("aria-pressed", String(pressed));
      b.addEventListener("click", action);
      controls.append(b);
      return b;
    }

    if (kind === "steps") {
      button("Appliquer <i>f</i>", () => {
        model.k = model.k >= LastStep ? 0 : model.k + 1;
        render();
      });
      button("Recommencer", () => {
        model.k = 0;
        render();
      });
    } else if (kind === "time") {
      const label = document.createElement("span");
      label.className = "fig-label";
      label.innerHTML = "Pas de temps <i>Δt</i> :";
      controls.append(label);
      const choices = TimeSteps.map((dt) => {
        const b = button(`${fmt(dt, 4)} s`, () => {
          model.dt = dt;
          for (const other of choices) other.setAttribute("aria-pressed", String(other === b));
          render();
        }, dt === model.dt);
        b.title = effectText(dt);
        return b;
      });
    } else {
      controls.hidden = true;
    }

    // Playback: the state, endless, slowed down twice; the time, slowed down twice, up to the end
    // of its axis; the steps, one every 0,6 s, up to the last one. Those two hold their last image
    // for a perceptible moment, then start again from the beginning (task 12, n° 18).
    const LastStep = 24;
    const HoldAtEnd = 1.4;
    let held = 0;

    function tick(time) {
      if (frame === null) return;
      const elapsed = last === null ? 0 : Math.min(time - last, 100) / 1000;
      last = time;
      let ended = false;
      if (held > 0) {
        held -= elapsed;
        if (held <= 0) {
          held = 0;
          if (kind === "steps") model.k = 0;
          else model.t = 0;
          stepClock = 0;
          render();
        }
        frame = requestAnimationFrame(tick);
        return;
      }
      if (kind === "steps") {
        stepClock += elapsed;
        if (stepClock >= 0.6) {
          stepClock = 0;
          model.k += 1;
          ended = model.k >= LastStep;
        }
      } else {
        model.t += elapsed * 0.5;
        if (kind === "time" && model.t >= TimeSpan) {
          model.t = TimeSpan;
          ended = true;
        }
      }
      render();
      if (ended) held = HoldAtEnd;
      frame = requestAnimationFrame(tick);
    }

    function play() {
      if (frame !== null || reduced) return;
      if (kind === "time" && model.t >= TimeSpan) model.t = 0;
      if (kind === "steps" && model.k >= LastStep) model.k = 0;
      last = null;
      frame = requestAnimationFrame(tick);
    }

    function pause() {
      if (frame !== null) cancelAnimationFrame(frame);
      frame = null;
      held = 0;
    }

    // Scrolls the frame to the new element, when the figure is wider than its frame; called once the
    // figure is shown and set in its place in the page.
    function focus() {
      if (spec.focus && scroller.scrollWidth > scroller.clientWidth) scroller.scrollLeft = spec.focus * Number(canvas.dataset.scale) - 8;
    }

    render();
    return { render, play, pause, focus, playing: () => frame !== null, destroy: pause };
  }

  return { create, exact, transition, computed, effectOf, effectText, Period };
}));
