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
    MAX_VALEURS : int = 1024

    def __init__(self, titre:str, noms:list[str], yrange : tuple[float, float] | None = None):
        super().__init__()
        pg.setConfigOptions(antialias=False)

        couleurs = ["red","blue","green","yellow","purple"]

        self.__nombreCourbe:int = len(noms)

        # self.showGrid(x=True, y=True)
        self.setTitle(titre)
        # self.setAspectLocked(True)
        # self.setAntialiasing(False)

        legend : pg.LegendItem = pg.LegendItem(colCount=self.__nombreCourbe, labelTextSize="10pt")

        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
        self.setMinimumSize(350, 200)
        self.setMaximumWidth(500)

        self.__temps:NDArray[np.float64] = np.zeros(self.MAX_VALEURS, dtype=np.float64)
        self.__valeursVisuelles:NDArray[np.float64] = np.zeros((self.MAX_VALEURS, self.__nombreCourbe), dtype=np.float64)
        self.__valeurs : NDArray[np.float64] = np.empty((self.MAX_VALEURS, self.__nombreCourbe), dtype=np.float64)
        self.__nbreValeurs : int = 0
        self.__courbes : list[pg.PlotDataItem] = []
        for i in range(self.__nombreCourbe):
            self.__courbes.append(pg.PlotDataItem([], [], pen=pg.mkPen(couleurs[i%len(couleurs)],width=1), width=4, name = noms[i]))
            self.__courbes[i].setDownsampling(auto=True, method="peak")
            self.__courbes[i].setClipToView(True)
            legend.addItem(self.__courbes[i], noms[i])
        self.__viewBox : pg.ViewBox = self.getViewBox()

        self.__yrange : tuple[float, float] = yrange if yrange else (0, 100)
        self.__yrangeInital : tuple[float, float] = yrange
        self.__viewBox.setYRange(self.__yrange[0], self.__yrange[1])
        self.__viewBox.disableAutoRange()

        for i in range(self.__nombreCourbe):
            self.addItem(self.__courbes[i])
        legend.setParentItem(self.getPlotItem())

    def rangeY(self) -> tuple[float, float]:
        return self.__yrange

    def setRangeY(self, min : float, max : float) -> None:
        self.__yrange = (min, max)
        self.__viewBox.setYRange(min, max)

    def valeurs(self) -> NDArray[np.float64]:
        return self.__valeurs[:self.__nbreValeurs, :]

    def ajouterPoints(self, temps:float, valeurs:list[float]):
        self.__temps[:-1] = self.__temps[1:]
        self.__valeursVisuelles[:-1, :] = self.__valeursVisuelles[1:, :]
        self.__temps[-1] = temps
        for i in range(self.__nombreCourbe):
            if self.__valeurs.shape[0] == self.__nbreValeurs:
                temp = self.__valeurs
                self.__valeurs = np.empty((self.MAX_VALEURS + self.__nbreValeurs, self.__nombreCourbe), dtype=np.float64)
                self.__valeurs[:self.__nbreValeurs, :] = temp[:, :]
            self.__valeurs[self.__nbreValeurs] = valeurs[i]
            self.__valeursVisuelles[-1, i] = valeurs[i]
            self.__viewBox.setXRange(self.__temps[0], self.__temps[-1])
            self.__courbes[i].setData(self.__temps[:], self.__valeursVisuelles[:, i])
        self.__nbreValeurs += 1

    @Slot()
    def toggleGraphique(self):
        if self.isVisible():
            self.hide()
        else:
            self.show()

    @Slot()
    def reset(self):
        self.__nbreValeurs = 0
        self.__temps[:] = 0
        self.__valeurs = np.empty((self.MAX_VALEURS, self.__nombreCourbe), dtype=np.float64)
        self.__valeursVisuelles[:, :] = 0
        self.setRangeY(self.__yrangeInital[0], self.__yrangeInital[1])
