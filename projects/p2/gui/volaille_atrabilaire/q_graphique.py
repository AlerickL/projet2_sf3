from __future__ import annotations
from abc import ABC


from PySide6.QtCore import Slot, QPointF
from PySide6.QtGui import QPolygonF
from PySide6.QtWidgets import QGraphicsPolygonItem, QSizePolicy
from numpy.typing import NDArray
import pyqtgraph as pg

import numpy as np
from numpy.typing import NDArray
from edustem.pyside6.simulab.core.simulation_contract import Snapshot


class QGraphique(pg.PlotWidget):
    MAX_VALEURS : int = 150

    def __init__(self, titre:str, noms:list[str], axes:tuple[str], yrange : tuple[float, float] | None = None):
        super().__init__()
        pg.setConfigOptions(antialias=False)

        couleurs = ["red","blue"]

        self.__nombreCourbe:int = len(noms)

        # self.showGrid(x=True, y=True)
        self.setTitle(titre)
        # self.setAspectLocked(True)
        # self.setAntialiasing(False)

        self.setSizePolicy(QSizePolicy.Policy.Maximum,QSizePolicy.Policy.Maximum)

        self.__temps:NDArray[np.float64] = np.zeros(self.MAX_VALEURS, dtype=np.float64)
        self.__valeurs:NDArray[np.float64] = np.zeros((self.MAX_VALEURS, self.__nombreCourbe), dtype=np.float64)
        self.__courbes : list[pg.PlotDataItem] = []
        for i in range(self.__nombreCourbe):
            self.__courbes.append(pg.PlotDataItem([], [], pen=pg.mkPen(couleurs[i%2],width=1), width=4, name = noms[i]))
        self.__viewBox : pg.ViewBox = self.getViewBox()

        if yrange is not None:
            self.__viewBox.setYRange(yrange[0], yrange[1])

        for i in range(self.__nombreCourbe):
            self.addItem(self.__courbes[i])

    def ajouterPoints(self, temps:float, valeurs:list[float]):
        self.__temps[:-1] = self.__temps[1:]
        self.__valeurs[:-1, :] = self.__valeurs[1:, :]
        self.__temps[-1] = temps
        for i in range(self.__nombreCourbe):
            self.__valeurs[-1, i] = valeurs[i]
            self.__courbes[i].setData(self.__temps[:], self.__valeurs[:, i])

    @Slot()
    def reset(self):
        self.__temps[:] = 0
        self.__valeurs[:, :] = 0
    