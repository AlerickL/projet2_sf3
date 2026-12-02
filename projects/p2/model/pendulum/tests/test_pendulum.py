"""Tests de la simulation du pendule, sans Qt : le contrat du moteur, les paramètres, puis la physique.

Lancement, depuis sf3, avec le venv du projet :
    python -m unittest discover -s projects/p2/model/pendulum -p "test_*.py" -t .
"""

from __future__ import annotations

import math
import unittest

import numpy as np

from edustem.pyside6.simulab.core import simulation_contract
from edustem.pyside6.simulab.core.simulation_check import checkSimulation
from edustem.pyside6.simulab.core.simulation_contract import (EngineConfig, needsReset, parametersFromDict,
                                                              periodForRate)

from ..pendulum import Pendulum, PendulumParameters, PendulumState

G = 9.81
L = Pendulum.Length


def run(pendulum: Pendulum, seconds: float) -> PendulumState:
    """Avance *pendulum* de *seconds* de temps simulé et rend son état figé."""
    for _ in range(round(seconds / pendulum.dt)):
        pendulum.step()
    return pendulum.frozenState()


def applyAsTheEngine(pendulum: Pendulum, **changes: object) -> None:
    """Change les paramètres de *pendulum* comme le moteur entre deux tics : réinitialise pour un champ ``reset``."""
    old = pendulum.parameters()
    new = parametersFromDict(old, changes)
    # Only the engine changes the parameters of a simulation: this test stands in for it.
    simulation_contract._assignParameters(pendulum, new)  # pyright: ignore[reportPrivateUsage]
    if needsReset(old, new):
        pendulum.reset()


def rodLengths(state: PendulumState) -> np.ndarray:
    """La longueur de chaque tige de *state*, depuis le pivot."""
    return np.linalg.norm(np.diff(state.position, axis=0, prepend=np.zeros((1, 2))), axis=1)


class ContractTest(unittest.TestCase):
    """Le contrat du moteur, par `checkSimulation`, et la configuration proposée au moteur."""

    def testFollowsTheContract(self) -> None:
        for nodeCount in (1, 2):
            with self.subTest(nodeCount=nodeCount):
                pendulum = Pendulum(PendulumParameters(nodeCount=nodeCount))
                changes = {"nodeCount": 3 - nodeCount, "masses": (2.0, 0.5), "gravity": 3.7}
                self.assertEqual(checkSimulation(pendulum, changes=changes), [])

    def testFollowsTheContractOnceTheHistoryWrapsAround(self) -> None:
        pendulum = Pendulum()
        run(pendulum, (Pendulum.HistoryCapacity + 10) * Pendulum.TimeStep)
        self.assertEqual(checkSimulation(pendulum, steps=Pendulum.HistoryCapacity + 5), [])

    def testFollowsTheClock(self) -> None:
        self.assertEqual(Pendulum().engineConfig(), EngineConfig(tickPeriod=periodForRate(60.0)))


class ParametersTest(unittest.TestCase):
    """Les paramètres : leurs valeurs par défaut, leur domaine et les champs qui réinitialisent la simulation."""

    def testDefaultsAreTheStartOfThePanel(self) -> None:
        parameters = Pendulum().parameters()
        self.assertEqual(parameters, PendulumParameters(2, (math.radians(120.0),) * 2, (1.0, 1.0), 9.81))

    def testDomainRefusesEachInvalidValue(self) -> None:
        cases: list[dict[str, object]] = [
            {"nodeCount": 0}, {"nodeCount": 3}, {"initialAngles": (0.0, float("nan"))},
            {"initialAngles": (3.2, 0.0)}, {"masses": (1.0, 0.0)}, {"masses": (float("inf"), 1.0)},
            {"masses": (0.05, 1.0)}, {"masses": (1.0, 10.5)}, {"gravity": -9.81}, {"gravity": float("nan")},
            {"gravity": 30.5},
        ]
        for values in cases:
            with self.subTest(values=values), self.assertRaises(ValueError):
                PendulumParameters(**values)  # type: ignore[arg-type]

    def testDomainHoldsTheBoundsOfTheBoxes(self) -> None:
        # The boxes of the panel show degrees: their bounds, converted, are in the domain.
        parameters = PendulumParameters(1, (math.radians(-180.0), math.radians(180.0)), (0.5, 5.0), 30.0)
        self.assertEqual(parameters.gravity, PendulumParameters.MaxGravity)

    def testFileRefusesAValueOfAnotherType(self) -> None:
        cases: list[dict[str, object]] = [
            {"nodeCount": 2.0}, {"nodeCount": True}, {"initialAngles": (0.0,)}, {"gravity": "9.81"},
        ]
        for values in cases:
            with self.subTest(values=values), self.assertRaises(ValueError):
                parametersFromDict(PendulumParameters(), values)

    def testOnlyGravityAppliesLive(self) -> None:
        start = PendulumParameters()
        for changes, resets in (({"nodeCount": 1}, True), ({"initialAngles": (0.3, 0.1)}, True),
                                ({"masses": (2.0, 0.5)}, True), ({"gravity": 1.62}, False)):
            with self.subTest(changes=changes):
                self.assertEqual(needsReset(start, parametersFromDict(start, changes)), resets)


class StateTest(unittest.TestCase):
    """L'état initial, les paramètres et l'historique."""

    def testInitialStateIsReleasedAtRest(self) -> None:
        state = Pendulum(PendulumParameters(initialAngles=(math.pi / 2, math.pi), masses=(1.0, 2.0))).frozenState()
        self.assertEqual(state.nodeCount, 2)
        np.testing.assert_allclose(state.position, [[L, 0.0], [L, L]], atol=1e-15)
        np.testing.assert_array_equal(state.velocity, np.zeros((2, 2)))
        self.assertEqual(state.kinetic, 0.0)
        # Mass 1 is one rod above its rest position, mass 2 is three rods above its own.
        self.assertAlmostEqual(state.potential, G * (1.0 * L + 2.0 * 3.0 * L))
        self.assertEqual(state.history.time.tolist(), [0.0])
        self.assertFalse(state.position.flags.writeable)

    def testFieldsOfTheInitialStateReset(self) -> None:
        pendulum = Pendulum()
        for changes in ({"nodeCount": 1}, {"initialAngles": (0.3, 0.1)}, {"masses": (2.0, 0.5)}):
            with self.subTest(changes=changes):
                run(pendulum, 0.1)
                applyAsTheEngine(pendulum, **changes)
                self.assertEqual(pendulum.frozenState().history.time.tolist(), [0.0])
        state = pendulum.frozenState()
        self.assertEqual(state.nodeCount, 1)
        np.testing.assert_allclose(state.position, [[L * math.sin(0.3), -L * math.cos(0.3)]])
        np.testing.assert_array_equal(state.mass, [2.0])

    def testGravityAppliesLive(self) -> None:
        pendulum = Pendulum()
        before = run(pendulum, 0.1)
        applyAsTheEngine(pendulum, gravity=1.62)
        after = pendulum.frozenState()
        np.testing.assert_array_equal(after.position, before.position)
        self.assertEqual(len(after.history.time), len(before.history.time))
        np.testing.assert_allclose(after.weight, [[0.0, -1.62], [0.0, -1.62]])

    def testHistoryKeepsTheLastSteps(self) -> None:
        pendulum = Pendulum()
        steps = Pendulum.HistoryCapacity + 100
        state = run(pendulum, steps * Pendulum.TimeStep)
        history = state.history
        self.assertEqual(len(history.time), Pendulum.HistoryCapacity)
        self.assertTrue((np.diff(history.time) > 0.0).all())
        self.assertAlmostEqual(history.time[-1], steps * Pendulum.TimeStep, places=9)
        self.assertEqual((history.endX[-1], history.endY[-1]), tuple(state.position[-1]))
        self.assertEqual(history.tension.shape, (2, Pendulum.HistoryCapacity))
        np.testing.assert_allclose(history.tension[:, -1], state.tension)
        self.assertEqual((history.kinetic[-1], history.potential[-1]), (state.kinetic, state.potential))
        self.assertFalse(history.tension.flags.writeable)

    def testOneMassHasOneTension(self) -> None:
        state = run(Pendulum(PendulumParameters(nodeCount=1)), 0.2)
        self.assertEqual(state.history.tension.shape[0], 1)
        np.testing.assert_array_equal(state.pullBelow, np.zeros((1, 2)))


class ForcesTest(unittest.TestCase):
    """Les forces : au repos, le pendule simple, les deux masses, les lois de Newton."""

    def testAtRestTheRodsCarryTheMassesBelow(self) -> None:
        state = run(Pendulum(PendulumParameters(initialAngles=(0.0, 0.0), masses=(2.0, 3.0))), 0.5)
        np.testing.assert_allclose(state.tension, [5.0 * G, 3.0 * G])
        np.testing.assert_allclose(state.netForce, np.zeros((2, 2)), atol=1e-12)
        np.testing.assert_allclose(state.position, [[0.0, -L], [0.0, -2.0 * L]], atol=1e-15)

    def testSinglePendulumTensionFollowsTheEnergy(self) -> None:
        # Released at rest from theta0: T = m g (3 cos(theta) - 2 cos(theta0)), from the conservation of energy.
        pendulum = Pendulum(PendulumParameters(nodeCount=1, initialAngles=(math.pi / 2, 0.0), masses=(1.5, 1.0)))
        for seconds in (0.0, 0.2, 0.36, 0.8):
            with self.subTest(seconds=seconds):
                state = run(pendulum, seconds)
                cosTheta = -state.position[0, 1] / L
                self.assertAlmostEqual(float(state.tension[0]), 1.5 * G * 3.0 * cosTheta, places=6)

    def testThirdLawOnTheLowerRod(self) -> None:
        state = run(Pendulum(), 0.7)
        # Rod 2 pulls both of its ends towards each other with the same tension.
        np.testing.assert_allclose(state.pullBelow[0], -state.pullAbove[1])
        self.assertAlmostEqual(float(np.linalg.norm(state.pullAbove[1])), abs(float(state.tension[1])))

    def testNetForceIsTheSumAndGivesTheRodConstraint(self) -> None:
        # Each rod keeps its length: along the rod, the relative acceleration is the centripetal one.
        masses = (1.0, 2.5)
        parameters = PendulumParameters(initialAngles=(math.radians(80.0), math.radians(-140.0)), masses=masses)
        state = run(Pendulum(parameters), 0.6)
        np.testing.assert_allclose(state.netForce, state.weight + state.pullAbove + state.pullBelow)
        a = state.netForce / np.array(masses)[:, None]
        r, v = state.position, state.velocity
        u1, u2 = r[0], r[1] - r[0]
        self.assertAlmostEqual(float(u1 @ a[0]), -float(v[0] @ v[0]), places=6)
        self.assertAlmostEqual(float(u2 @ (a[1] - a[0])), -float((v[1] - v[0]) @ (v[1] - v[0])), places=6)

    def testTwoMassesMatchTheLagrangeEquations(self) -> None:
        # The accelerations by the forces against those of the Lagrange equations of the double pendulum, both rods
        # of length L.
        pendulum = Pendulum(PendulumParameters(initialAngles=(math.radians(100.0), math.radians(30.0)),
                                               masses=(1.0, 2.0)))
        state = run(pendulum, 0.43)
        r, v = state.position, state.velocity
        theta1, theta2 = math.atan2(r[0, 0], -r[0, 1]), math.atan2(r[1, 0] - r[0, 0], -(r[1, 1] - r[0, 1]))
        # The angular velocity of a rod: the cross product of the rod and of the relative velocity, over L².
        omega1 = (r[0, 0] * v[0, 1] - r[0, 1] * v[0, 0]) / L ** 2
        d = r[1] - r[0]
        dv = v[1] - v[0]
        omega2 = (d[0] * dv[1] - d[1] * dv[0]) / L ** 2
        m1, m2, delta = 1.0, 2.0, theta1 - theta2
        den = 2 * m1 + m2 - m2 * math.cos(2 * delta)
        alpha1 = (-G * (2 * m1 + m2) * math.sin(theta1) - m2 * G * math.sin(theta1 - 2 * theta2)
                  - 2 * math.sin(delta) * m2 * L * (omega2 ** 2 + omega1 ** 2 * math.cos(delta))) / (L * den)
        alpha2 = (2 * math.sin(delta) * (omega1 ** 2 * L * (m1 + m2) + G * (m1 + m2) * math.cos(theta1)
                                         + omega2 ** 2 * L * m2 * math.cos(delta))) / (L * den)
        # Acceleration of mass 1 from the angles: tangential alpha, centripetal omega², each times L.
        a1 = L * (alpha1 * np.array([math.cos(theta1), math.sin(theta1)])
                  + omega1 ** 2 * np.array([-math.sin(theta1), math.cos(theta1)]))
        a2 = a1 + L * (alpha2 * np.array([math.cos(theta2), math.sin(theta2)])
                       + omega2 ** 2 * np.array([-math.sin(theta2), math.cos(theta2)]))
        np.testing.assert_allclose(state.netForce[0] / m1, a1, rtol=1e-6, atol=1e-6)
        np.testing.assert_allclose(state.netForce[1] / m2, a2, rtol=1e-6, atol=1e-6)


class IntegrationTest(unittest.TestCase):
    """Runge-Kutta 4 et les longueurs remises après chaque pas : l'énergie se conserve, les longueurs restent."""

    def testEnergyAndLengthsHold(self) -> None:
        for nodeCount in (1, 2):
            with self.subTest(nodeCount=nodeCount):
                pendulum = Pendulum(PendulumParameters(nodeCount=nodeCount))
                start = pendulum.frozenState().energy
                state = run(pendulum, 10.0)
                self.assertLess(abs(state.energy - start) / start, 1e-6)
                np.testing.assert_allclose(rodLengths(state), Pendulum.Length, rtol=0.0, atol=1e-12)

    def testLongRunKeepsTheEnergy(self) -> None:
        # With the settings of the panel, the energy moves by 0.0000016 % in 1 min (measured).
        pendulum = Pendulum()
        start = pendulum.frozenState().energy
        state = run(pendulum, 60.0)
        self.assertLess(abs(state.energy - start) / start, 1e-6)
        np.testing.assert_allclose(rodLengths(state), Pendulum.Length, rtol=0.0, atol=1e-12)

    def testWhipKeepsTheLengthsWithoutNaN(self) -> None:
        # A light mass holding a heavy one under a strong gravity, the worst case of the bounds (m2/m1 = 10): without
        # the correction, such a whip shortened the rods to nothing and the state became NaN. The step loses some
        # energy at this ratio (0.18 % in 20 s, measured).
        pendulum = Pendulum(PendulumParameters(masses=(PendulumParameters.MinMass, PendulumParameters.MaxMass),
                                               gravity=PendulumParameters.MaxGravity))
        start = pendulum.frozenState().energy
        worst = 0.0
        for _ in range(round(20.0 / Pendulum.TimeStep)):
            pendulum.step()
            worst = max(worst, float(np.abs(rodLengths(pendulum.frozenState()) - Pendulum.Length).max()))
        state = pendulum.frozenState()
        self.assertTrue(np.all(np.isfinite(state.position)) and np.all(np.isfinite(state.velocity)))
        self.assertLess(worst, 1e-12)
        self.assertLess(abs(state.energy - start) / start, 0.005)


if __name__ == "__main__":
    unittest.main()
