import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as anim

from abc import ABC, abstractmethod
from typing import override

class Simulation:
    def __init__(self, points : np.ndarray[(_, 2), float], links : np.ndarray[(_, 2), int], m : float = 1, dt : float = 1 / 60):
        self.__init_pos : np.ndarray[(_, 2), float] = points
        self.__init_links : np.ndarray[(_, 2), int] = links

        self.__m : Parameter = Parameter("point mass (kg)", m)

        self.__points : np.ndarray[(_, 6), float] = np.zeros((points.shape[0], 6), dtype=np.float64)
        self.__points[:, :2] = points

        self.__links : np.ndarray[(_, 2), int] = links.copy()

        self.__dt : float = dt

        self.__mods : list[Modifier] = []
    
    @property
    def parameters(self) -> list[Parameter]:
        return [self.__m]
    
    @property
    def points(self) -> np.ndarray[(_, 6), float]:
        return self.__points
    
    @property
    def links(self) -> np.ndarray[(_, 2), int]:
        return self.__links
    
    @property 
    def link_data(self) -> np.ndarray[(_, 2), float]:
        return self.__link_data
    
    @property
    def dt(self) -> float:
        return self.__dt
    
    @property
    def m(self) -> float:
        return self.__m.value 
    
    @m.setter
    def m(self, value : float) -> None:
        self.__m.value = value
    
    @property
    def mods(self) -> list[Modifier]:
        return self.__mods
    
    def add_mod(self, mod : Modifier) -> None:
        self.mods.append(mod)
        self.mods.sort(key=lambda x: -x.priority)

    def step(self) -> None:
        for mod in self.mods:
            mod.apply(self)

        self.points[:, 2:4] += self.points[:, 4:] * self.dt
        self.points[:, :2] += self.points[:, 2:4] * self.dt
        self.points[:, 4:] = 0
    
    def reset(self) -> None:
        for mod in self.mods:
            mod.reset()

        self.__points[:, :2] = self.__init_pos
        self.__links[:] = self.__init_links

class Parameter:
    def __init__(self, name : str, value : float, min_val : float | None = None, max_val : float | None = None) -> None:
        self.__name : str = name
        self.__value : float = value
        self.__init : float = value
        self.__min : float | None = min_val
        self.__max : float | None = max_val
    
    @property
    def name(self) -> str:
        return self.__name
    
    @property
    def value(self) -> float:
        return self.__value

    @value.setter
    def value(self, val : float) -> None:
        self.__value = val
    
    @property
    def min(self) -> float | None:
        return self.__min
    
    @property
    def max(self) -> float | None:
        return self.__max
    
    def reset(self) -> None:
        self.__value = self.__init

class Modifier(ABC):
    @property
    @abstractmethod
    def params(self) -> list[Parameter]:
        pass
    
    @property
    def priority(self) -> int:
        # High priority => Apply first
        # Low priority => Apply last
        return 10

    @abstractmethod
    def apply(self, sim : Simulation) -> None:
        pass

    def reset(self) -> None:
        for p in self.params:
            p.reset()

class LinkApplier(Modifier, ABC):
    def __init__(self, sim : Simulation, link_data : np.ndarray) -> None:
        self.__link_data = link_data
    
    @property
    def link_data(self) -> np.ndarray:
        return self.__link_data

class DampedSpring(LinkApplier):
    def __init__(self, sim : Simulation, k : float = 500, damp : float = 20):
        self.__k : float = Parameter("k", k, 100, 500)
        self.__damp : float = Parameter("c", damp, 0, 20)

        link_data : np.ndarray[(_, 1), float] = np.zeros((links.shape[0], 1), dtype=np.float64)
        a = sim.points[sim.links[:, 0], :]
        b = sim.points[sim.links[:, 1], :]
        dp = b[:, :2] - a[:, :2]
        d2 = dp[:, 0] ** 2 + dp[:, 1] ** 2
        d = np.sqrt(d2)
        link_data[:, 0] = d

        super().__init__(sim, link_data)
    
    @property
    @override
    def params(self) -> list[Parameter]:
        return [self.__k, self.__damp]
    
    @property
    def k(self) -> float:
        return self.__k.value
    
    @k.setter
    def k(self, value : float) -> None:
        self.__k.value = value
    
    @property
    def damp(self) -> float:
        return self.__damp.value
    
    @damp.setter
    def damp(self, value : float) -> None:
        self.__damp.value = value
    
    @override
    def apply(self, sim : Simulation) -> None:
        a = sim.points[sim.links[:, 0], :]
        b = sim.points[sim.links[:, 1], :]
        dp = b[:, :2] - a[:, :2]
        d2 = dp[:, 0] ** 2 + dp[:, 1] ** 2
        d = np.sqrt(d2)
        dx = d - self.link_data[:, 0]

        print(dx)
        
        v1 = np.vecdot(a[:, 2:4], dp, axis=1) / d
        v2 = np.vecdot(b[:, 2:4], dp, axis=1) / d
        v_rel = v2 - v1

        f = -self.k * dx - self.damp * v_rel
        f_vec = f[:, np.newaxis] * dp / d[:, np.newaxis]
        accel = f_vec / sim.m

        sim.points[sim.links[:, 0], 4:] -= accel
        sim.points[sim.links[:, 1], 4:] += accel

class GeometricLink(LinkApplier):
    def __init__(self, sim : Simulation):
        link_data : np.ndarray[(_, 1), float] = np.zeros((links.shape[0], 1), dtype=np.float64)
        a = sim.points[sim.links[:, 0], :]
        b = sim.points[sim.links[:, 1], :]
        dp = b[:, :2] - a[:, :2]
        d2 = dp[:, 0] ** 2 + dp[:, 1] ** 2
        d = np.sqrt(d2)
        print(d)
        link_data[:, 0] = d

        super().__init__(sim, link_data)
    
    @property
    @override
    def params(self) -> list[Parameter]:
        return []
    
    @property
    @override
    def priority(self) -> int:
        return 0
    
    @override
    def apply(self, sim : Simulation) -> None:
        a = sim.points[sim.links[:, 0], :]
        b = sim.points[sim.links[:, 1], :]

        # Distance correction
        dp = a[:, :2] - b[:, :2]
        d2 = dp[:, 0] ** 2 + dp[:, 1] ** 2
        d = np.sqrt(d2)
        dx = d - self.link_data[:, 0]

        offset = dx[:, np.newaxis] / d[:, np.newaxis] * dp / 2
        sim.points[sim.links[:, 0], :2] -= offset
        sim.points[sim.links[:, 1], :2] += offset

        # Speed correction
        sim.points[sim.links[:, 0], 2:4] = np.vecdot(a[:, 2:4], dp, axis=1)[:, np.newaxis] / d2[:, np.newaxis] * dp
        sim.points[sim.links[:, 1], 2:4] = np.vecdot(b[:, 2:4], dp, axis=1)[:, np.newaxis] / d2[:, np.newaxis] * dp

        # Acceleration correction
        sim.points[sim.links[:, 0], 4:] = np.vecdot(a[:, 4:], dp, axis=1)[:, np.newaxis] / d2[:, np.newaxis] * dp
        sim.points[sim.links[:, 1], 4:] = np.vecdot(b[:, 4:], dp, axis=1)[:, np.newaxis] / d2[:, np.newaxis] * dp


class Gravity(Modifier):
    def __init__(self, g : float = 9.8):
        self.__g : Parameter = Parameter("g (m/s^2)", g)
    
    @property
    def g(self) -> float:
        return self.__g.value
    
    @g.setter
    def g(self, value : float) -> None:
        self.__g.value = value

    @property
    @override
    def params(self) -> list[Parameter]:
        return [self.__g]
    
    @override
    def apply(self, sim : Simulation) -> None:
        sim.points[:, 5] += -self.g

class GroundCollision(Modifier):
    def __init__(self, h : float = 0, friction : float = 0.8):
        self.__h : Parameter = Parameter("height (m)", h, -5, 20)
        self.__friction : Parameter = Parameter("friction coefficient", friction, 0)
    
    @property
    def h(self) -> float:
        return self.__h.value
    
    @h.setter
    def h(self, value : float) -> None:
        self.__h.value = value
    
    @property
    def friction(self) -> float:
        return self.__friction.value

    @friction.setter
    def friction(self, value : float) -> None:
        self.__friction.value = value
    
    @property
    @override
    def params(self) -> list[Parameter]:
        return [self.__h, self.__friction]
    
    @property
    @override
    def priority(self) -> int:
        return -1
    
    @override
    def apply(self, sim : Simulation) -> None:
        under = sim.points[:, 1] <= self.h
        # sim.points[under, 1] = self.h
        sim.points[under, 3] = np.sqrt(self.h - sim.points[under, 1])
        down_accel = np.logical_and(under, sim.points[:, 5] < 0)
        sim.points[down_accel, 5] = 0
        sim.points[under, 2] *= self.friction

if __name__ == "__main__":
    points = np.array([(-1, 0), (-1, 2), (1, 2), (1, 0), (-1, 4), (1, 4)], dtype=np.float64)
    links = np.array([(0, 1), (1, 2), (2, 3), (3, 0), (2, 0), (1, 3), (1, 4), (2, 5), (4, 5), (2, 4), (5, 1)], dtype=np.int16)

    simu = Simulation(points, links)
    
    g = Gravity(0.5)
    simu.add_mod(g)

    link_applier = DampedSpring(simu, 200, 0)
    #link_applier = GeometricLink(simu)
    simu.add_mod(link_applier)

    ground = GroundCollision()
    simu.add_mod(ground)

    fig, ax = plt.subplots(figsize=(6,6))
    ax.set_ylim(-5, 15)

    xs_lnks = np.ravel([simu.points[links[:, 0], 0], simu.points[links[:, 1], 0]], "F")
    ys_lnks = np.ravel([simu.points[links[:, 0], 1], simu.points[links[:, 1], 1]], "F")
    lnks = plt.plot(xs_lnks, ys_lnks, "-ok")[0]

    grnd = plt.plot([-10, 10], [0, 0], color="r")[0]

    def animate(_):
        simu.step()

        xs_lnks = np.ravel([simu.points[links[:, 0], 0], simu.points[links[:, 1], 0]], "F")
        ys_lnks = np.ravel([simu.points[links[:, 0], 1], simu.points[links[:, 1], 1]], "F")
        lnks.set_data(xs_lnks, ys_lnks)

        xcenter = np.mean(simu.points[:, 0])
        ycenter = np.mean(simu.points[:, 1])

        grnd.set_data([xcenter - 10, xcenter + 10], [ground.h, ground.h])

        ax.set_xlim(xcenter - 10, xcenter + 10)
        ax.set_ylim(ycenter - 10, ycenter + 10)

        return [lnks, grnd]
    
    _anim = anim.FuncAnimation(fig, animate, interval=16, blit=False)
    plt.show()