"""Couche ``widgets`` du cadre UML : les fichiers d'un diagramme, SVG et PNG.

Réexporte ce qu'un appelant importe, pour un seul import court.
"""

from .uml_files import PNG_SCALES, offscreen_application, png_file, render_png, svg_file, write_diagram, write_svg

__all__ = ["PNG_SCALES", "offscreen_application", "png_file", "render_png", "svg_file", "write_diagram", "write_svg"]
