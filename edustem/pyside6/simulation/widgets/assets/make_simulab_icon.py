"""Génère l'icône de Simulab, `simulab.svg`, à côté de ce script : un pendule à trois nœuds et la traînée de son bout.

La chaîne reprend une pose d'un vrai pendule à trois nœuds. La traînée, elle,
est dessinée : une spline cubique qui passe par des points de passage
choisis pour la lisibilité, et non calculés. Lue depuis le bout, le présent,
elle longe le bas vers la gauche et remonte le bord gauche. Elle monte ensuite
en diagonale et fait une boucle en haut à gauche, puis redescend en croisant son propre
tracé, en huit. Elle traverse la tige du bas entre le joint 2 et le bout,
remonte tout le côté droit et s'éteint en haut, à droite de la tige du haut :
le passé. Elle s'épaissit et s'éclaircit du passé vers le présent.

Chaque tronçon de la traînée est un ruban plein, et non un trait : deux
tronçons voisins partagent exactement leur bord, sans bouts de trait qui se
chevauchent aux jonctions.

Dépendances locales : aucune. Le script n'importe que numpy et la bibliothèque standard.

Lancement, depuis ``new/sf3`` : ::

    python edustem/pyside6/simulation/widgets/assets/make_simulab_icon.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

SIZE = 256
PIVOT = (128.0, 28.0)
JOINTS = ((139.1, 93.1), (117.2, 155.3))
TIP = (150.7, 212.2)
ROD_COLOR = "#e8f0fa"
AMBER = "#ffb21e"
OUTPUT = Path(__file__).resolve().with_name("simulab.svg")

TRAIL_WAYPOINTS = (
    (166.1, 53.2),  # the oldest point, right of the upper rod
    (211.2, 64.5),
    (229.0, 98.3),  # down the whole right side
    (219.3, 140.3),
    (190.3, 167.7),
    (130.6, 180.6),  # across the lower rod, between joint 2 and the tip, heading left
    (88.6, 174.1),
    (37.0, 88.6),  # loop at the top left
    (53.2, 48.3),
    (79.0, 38.6),
    (95.1, 56.4),
    (88.6, 88.6),
    (27.4, 169.3),  # wide swing, all the way to the left
    (27.4, 198.3),
    (53.2, 222.5),
    (88.6, 229.0),  # along the bottom, heading right
    (125.7, 224.1),
    TIP,  # the present: the tip
)
"""Les points de passage de la traînée, du passé vers le présent.

La traînée est la spline cubique naturelle qui passe par ces points,
paramétrée par la longueur des cordes. Sa courbure est continue partout. Aucun
point n'est posé au croisement du huit : chaque branche y passe en un seul
arc, et les deux se croisent d'elles-mêmes.
"""
PIECES = 60
"""Le nombre de tronçons de la traînée, chacun d'une opacité."""


def trail_points() -> np.ndarray:
    """Les points de la traînée, du passé au présent : la spline cubique naturelle qui passe par les points de passage."""
    waypoints = np.array(TRAIL_WAYPOINTS)
    knots = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(waypoints, axis=0), axis=1))))
    h = np.diff(knots)
    # Natural cubic spline: second derivatives zero at both ends, continuous at every waypoint.
    n = len(waypoints)
    system = np.zeros((n, n))
    right = np.zeros((n, 2))
    system[0, 0] = system[-1, -1] = 1.0
    for i in range(1, n - 1):
        system[i, i - 1:i + 2] = h[i - 1], 2.0 * (h[i - 1] + h[i]), h[i]
        right[i] = 6.0 * ((waypoints[i + 1] - waypoints[i]) / h[i] - (waypoints[i] - waypoints[i - 1]) / h[i - 1])
    second = np.linalg.solve(system, right)
    t = np.linspace(0.0, knots[-1], 3000)
    i = np.clip(np.searchsorted(knots, t, side="right") - 1, 0, n - 2)
    a = ((knots[i + 1] - t) / h[i])[:, None]
    b = 1.0 - a
    hh = (h[i] ** 2 / 6.0)[:, None]
    return a * waypoints[i] + b * waypoints[i + 1] + ((a**3 - a) * second[i] + (b**3 - b) * second[i + 1]) * hh


def trail_svg() -> str:
    """Les tronçons de la traînée : transparents et fins dans le passé, ambre et épais au présent."""
    points = trail_points()
    arc = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))))
    age = arc / arc[-1]  # 0: oldest, 1: present
    # The ribbon: both edges, offset along the normal by half the width, which grows continuously.
    tangents = np.gradient(points, axis=0)
    tangents /= np.linalg.norm(tangents, axis=1, keepdims=True)
    normals = np.column_stack((-tangents[:, 1], tangents[:, 0]))
    half_widths = (2.5 + 5.5 * age)[:, None] / 2.0
    left, right = points + half_widths * normals, points - half_widths * normals
    # Cut by arc length, so that the fading follows the distance travelled.
    bounds = np.searchsorted(arc, np.linspace(0.0, arc[-1], PIECES + 1))
    bounds[-1] = len(points) - 1
    shapes = []
    for piece in range(PIECES):
        start, end = bounds[piece], max(bounds[piece + 1], bounds[piece] + 1)
        outline = np.concatenate((left[start:end + 1], right[start:end + 1][::-1]))
        coordinates = " ".join(f"{x:.2f},{y:.2f}" for x, y in outline)
        opacity = 0.18 + 0.82 * ((piece + 1) / PIECES) ** 1.2
        shapes.append(f'  <polygon points="{coordinates}" fill="{AMBER}" fill-opacity="{opacity:.3f}"/>')
    return "\n".join(shapes)


def svg() -> str:
    """Le texte SVG de l'icône."""
    chain = (PIVOT, *JOINTS, TIP)
    rods = " ".join(f"{x:.1f},{y:.1f}" for x, y in chain)
    nodes = "\n".join(f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="{ROD_COLOR}"/>' for x, y in JOINTS)
    tip_x, tip_y = TIP
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIZE} {SIZE}" width="{SIZE}" height="{SIZE}">
  <title>Simulab</title>
  <!-- Generated by edustem/pyside6/simulation/widgets/assets/make_simulab_icon.py: do not edit by hand. -->
  <defs>
    <linearGradient id="background" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#23497a"/>
      <stop offset="1" stop-color="#0c1d33"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="{AMBER}" stop-opacity="0.6"/>
      <stop offset="1" stop-color="{AMBER}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect x="8" y="8" width="240" height="240" rx="56" fill="url(#background)"/>
  <rect x="8.5" y="8.5" width="239" height="239" rx="55.5" fill="none" stroke="#ffffff" stroke-opacity="0.14"/>
  <!-- Trail of the tip: transparent and thin in the past, amber and thick at present -->
{trail_svg()}
  <!-- Pivot, rods and joints -->
  <rect x="{PIVOT[0] - 34:.1f}" y="{PIVOT[1] - 12:.1f}" width="68" height="10" rx="5" fill="#9fb8d6"/>
  <polyline points="{rods}" fill="none" stroke="{ROD_COLOR}" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="{PIVOT[0]:.1f}" cy="{PIVOT[1]:.1f}" r="7" fill="{ROD_COLOR}"/>
{nodes}
  <!-- Tip: amber, no outline -->
  <circle cx="{tip_x:.1f}" cy="{tip_y:.1f}" r="34" fill="url(#glow)"/>
  <circle cx="{tip_x:.1f}" cy="{tip_y:.1f}" r="19" fill="{AMBER}"/>
</svg>
"""


if __name__ == "__main__":
    OUTPUT.write_text(svg(), encoding="utf-8")
    print(OUTPUT)
