from __future__ import annotations
from abc import ABC


from PySide6.QtCore import Slot, QPointF
from PySide6.QtGui import QPolygonF
from PySide6.QtWidgets import QGraphicsPolygonItem, QSizePolicy
from numpy.typing import NDArray
import pyqtgraph as pg

from edustem.pyside6.simulab.core.simulation_contract import Snapshot


class QGraphique(pg.PlotWidget):
    def __init__(self : pg.PlotWidget,titre:str, noms:list[str], axes:tuple[str]):
        super().__init__()

        couleurs = ["red","blue"]

        self.__nombreCourbe:int = len(noms) 

        self.showGrid(x=True, y=True)
        self.setTitle(titre)
        self.setAspectLocked(True)


        self.__temps:list[list[float]] = [[] for _ in range(self.__nombreCourbe) ]
        self.__valeurs:list[list[float]] = [[] for _ in range(self.__nombreCourbe) ]
        self.__courbes : list[pg.PlotDataItem] = []
        for i in range(self.__nombreCourbe):
            self.__courbes.append(pg.PlotDataItem(self.__temps[i],self.__valeurs[i], pen=couleurs[i%2], width=4, name = noms[i]))
        self.__viewBox : pg.ViewBox = self.getViewBox()

        for i in range(self.__nombreCourbe):
            self.addItem(self.__courbes[i])

    def ajouterPoints(self, temps:float, valeurs:list[float]):
        for i in range(self.__nombreCourbe):
            self.__temps[i].append(temps)
            self.__valeurs[i].append(valeurs[i])
            self.__courbes[i].setData(self.__temps[i], self.__valeurs[i])
        
        

    