"""Tests of the chain pendulum simulation, without Qt: the engine contract, then the physics.

Run (from new/sf3, with the project venv):
    python -m unittest discover -s projects/p2/model/chain_pendulum -p "test_*.py" -t .
"""

from __future__ import annotations

import math
import unittest

import numpy as np

from edustem.pyside6.simulation.core.simulation_check import check_simulation

from ..chain_pendulum import ChainPendulum, ChainPendulumState

Integrator = ChainPendulum.Integrator


def run(pendulum: ChainPendulum, seconds: float) -> ChainPendulumState:
    """Advance *pendulum* by *seconds* of simulated time and return its frozen state."""
    for _ in range(round(seconds / pendulum.dt)):
        pendulum.step()
    return pendulum.frozen_state()


def max_drift(pendulum: ChainPendulum, seconds: float) -> float:
    """The largest |ΔE/E₀| over *seconds*, read from the history after each batch of steps."""
    worst = 0.0
    batch = ChainPendulum.HISTORY_CAPACITY // 2
    remaining = round(seconds / pendulum.dt)
    while remaining > 0:
        count = min(batch, remaining)
        for _ in range(count):
            pendulum.step()
        worst = max(worst, float(np.abs(pendulum.frozen_state().history.drift).max()))
        remaining -= count
    return worst


class ContractTest(unittest.TestCase):
    """The engine contract, by check_simulation, for every integrator and node count."""

    def testFollowsTheContract(self) -> None:
        for integrator in Integrator:
            for node_count in (1, 2, 4, ChainPendulum.MAX_NODE_COUNT):
                with self.subTest(integrator=integrator, node_count=node_count):
                    pendulum = ChainPendulum(node_count=node_count, integrator=integrator)
                    self.assertEqual(check_simulation(pendulum), [])

    def testFollowsTheContractOnceTheHistoryWrapsAround(self) -> None:
        pendulum = ChainPendulum(node_count=2)
        run(pendulum, (ChainPendulum.HISTORY_CAPACITY + 10) * pendulum.dt)
        # check_simulation resets first: the history starts over, then fills again.
        self.assertEqual(check_simulation(pendulum, steps=ChainPendulum.HISTORY_CAPACITY + 5), [])

    def testInvalidArguments(self) -> None:
        cases: list[dict[str, object]] = [
            {"node_count": 0}, {"node_count": ChainPendulum.MAX_NODE_COUNT + 1}, {"node_count": 2.0},
            {"node_count": True}, {"length": 0.0}, {"length": -1.0}, {"mass": 0.0}, {"mass": float("nan")},
            {"initial_angle": float("inf")}, {"gravity": -9.81}, {"damping": -0.1}, {"damping": float("nan")},
            {"dt": 0.0}, {"dt": float("inf")}, {"integrator": "rk4"},
        ]
        for arguments in cases:
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                ChainPendulum(**arguments)  # type: ignore[arg-type]

    def testInvalidSettings(self) -> None:
        pendulum = ChainPendulum()
        setters = [(pendulum.set_node_count, 0), (pendulum.set_length, 0.0), (pendulum.set_mass, -1.0),
                   (pendulum.set_initial_angle, float("nan")), (pendulum.set_integrator, "euler"),
                   (pendulum.set_dt, -0.001), (pendulum.set_gravity, -1.0), (pendulum.set_damping, -1.0)]
        for setter, value in setters:
            with self.subTest(setter=setter.__name__), self.assertRaises(ValueError):
                setter(value)  # type: ignore[operator]


class StateTest(unittest.TestCase):
    """The initial state, the settings and the history."""

    def testInitialStateIsAStraightChainAtRest(self) -> None:
        state = ChainPendulum(node_count=3, length=0.5, initial_angle=math.pi / 2).frozen_state()
        self.assertEqual(state.node_count, 3)
        np.testing.assert_allclose(state.theta, [math.pi / 2] * 3)
        np.testing.assert_array_equal(state.omega, np.zeros(3))
        np.testing.assert_allclose(state.x, [0.5, 1.0, 1.5])
        np.testing.assert_allclose(state.y, np.zeros(3), atol=1e-15)
        self.assertEqual(state.kinetic, 0.0)
        # Horizontal chain: node i is (i + 1) * 0.5 m above its rest position.
        self.assertAlmostEqual(state.potential, 9.81 * (0.5 + 1.0 + 1.5))
        self.assertAlmostEqual(state.reference_energy, state.energy)
        self.assertEqual(state.history.time.tolist(), [0.0])
        self.assertEqual(state.history.drift.tolist(), [0.0])

    def testChainHangingAtRestStaysThere(self) -> None:
        pendulum = ChainPendulum(node_count=4, initial_angle=0.0)
        state = run(pendulum, 1.0)
        np.testing.assert_array_equal(state.theta, np.zeros(4))
        self.assertEqual(state.reference_energy, 0.0)
        self.assertTrue((state.history.drift == 0.0).all())

    def testSettersOfTheInitialStateReset(self) -> None:
        pendulum = ChainPendulum(node_count=4)
        changes = [(pendulum.set_node_count, 2), (pendulum.set_length, 0.7), (pendulum.set_mass, 2.0),
                   (pendulum.set_initial_angle, 0.3)]
        for setter, value in changes:
            with self.subTest(setter=setter.__name__):
                run(pendulum, 0.1)
                setter(value)  # type: ignore[operator]
                self.assertEqual(pendulum.frozen_state().history.time.tolist(), [0.0])
        state = pendulum.frozen_state()
        self.assertEqual(state.node_count, 2)
        self.assertEqual(state.length, 0.7)
        np.testing.assert_allclose(state.theta, [0.3, 0.3])

    def testLiveSettersKeepTheState(self) -> None:
        pendulum = ChainPendulum()
        run(pendulum, 0.1)
        before = pendulum.frozen_state()
        pendulum.set_damping(0.2)
        pendulum.set_dt(0.002)
        pendulum.set_integrator(Integrator.SEMI_IMPLICIT_EULER)
        after = pendulum.frozen_state()
        np.testing.assert_array_equal(after.theta, before.theta)
        self.assertEqual(len(after.history.time), len(before.history.time))
        self.assertEqual((pendulum.damping, pendulum.dt, pendulum.integrator),
                         (0.2, 0.002, Integrator.SEMI_IMPLICIT_EULER))

    def testResetKeepsTheSettings(self) -> None:
        pendulum = ChainPendulum()
        pendulum.set_damping(0.3)
        pendulum.set_gravity(3.7)
        run(pendulum, 0.2)
        pendulum.reset()
        self.assertEqual((pendulum.damping, pendulum.gravity), (0.3, 3.7))
        np.testing.assert_allclose(pendulum.frozen_state().theta, [math.radians(120.0)] * 4)

    def testHistoryKeepsTheLastSteps(self) -> None:
        pendulum = ChainPendulum(node_count=2, dt=0.001)
        steps = ChainPendulum.HISTORY_CAPACITY + 100
        state = run(pendulum, steps * 0.001)
        history = state.history
        self.assertEqual(len(history.time), ChainPendulum.HISTORY_CAPACITY)
        self.assertTrue((np.diff(history.time) > 0.0).all())
        self.assertAlmostEqual(history.time[-1], steps * 0.001, places=9)
        self.assertAlmostEqual(history.time[0], (steps - ChainPendulum.HISTORY_CAPACITY + 1) * 0.001, places=9)
        self.assertEqual(history.x.shape, (2, ChainPendulum.HISTORY_CAPACITY))
        np.testing.assert_array_equal(history.x[:, -1], state.x)
        np.testing.assert_array_equal(history.y[:, -1], state.y)
        self.assertFalse(history.x.flags.writeable)
        self.assertEqual((history.theta1[-1], history.omega1[-1]), (state.theta[0], state.omega[0]))
        self.assertEqual((history.kinetic[-1], history.potential[-1]), (state.kinetic, state.potential))


class PhysicsTest(unittest.TestCase):
    """The physics: the single pendulum, the energy and its drift, the damping."""

    def testSinglePendulumMatchesTheSmallAngleSolution(self) -> None:
        # theta(t) = theta0 cos(sqrt(g / l) t), up to the anharmonic correction, in theta0² / 16 of the period.
        theta0, gravity, length = 0.05, 9.81, 0.8
        pendulum = ChainPendulum(node_count=1, length=length, gravity=gravity, initial_angle=theta0, dt=0.001)
        history = run(pendulum, 2.0).history
        expected = theta0 * np.cos(math.sqrt(gravity / length) * history.time)
        np.testing.assert_allclose(history.theta1, expected, atol=2e-3 * theta0)

    def testSinglePendulumPeriod(self) -> None:
        # Two upward zero crossings of theta are one period apart: 2 pi sqrt(l / g) at small angles.
        length = 0.6
        pendulum = ChainPendulum(node_count=1, length=length, initial_angle=0.02, dt=0.002)
        # 4 s is 2000 steps: the history keeps them all.
        history = run(pendulum, 4.0).history
        theta, time = history.theta1, history.time
        upward = np.flatnonzero((theta[:-1] < 0.0) & (theta[1:] >= 0.0))
        # Each crossing time, interpolated linearly between the two steps around it.
        crossings = time[upward] - theta[upward] * (time[upward + 1] - time[upward]) / (theta[upward + 1]
                                                                                         - theta[upward])
        self.assertGreaterEqual(len(crossings), 2)
        expected = 2.0 * math.pi * math.sqrt(length / 9.81)
        np.testing.assert_allclose(np.diff(crossings), expected, rtol=2e-4)

    def testRk4ConservesTheEnergy(self) -> None:
        # The default panel settings: 4 nodes, 120 degrees, a 5 ms step, over 13 s.
        self.assertLess(max_drift(ChainPendulum(), 13.0), 1e-4)

    def testRk4DriftIsOfOrderFour(self) -> None:
        drifts = [max_drift(ChainPendulum(node_count=2, initial_angle=math.pi / 2, dt=dt), 2.0)
                  for dt in (0.01, 0.005)]
        # Halving the step divides the error by about 2⁴ = 16.
        self.assertGreater(drifts[0] / drifts[1], 8.0)

    def testEulerMethodsDoNotConserveTheEnergy(self) -> None:
        for integrator in (Integrator.EXPLICIT_EULER, Integrator.SEMI_IMPLICIT_EULER):
            with self.subTest(integrator=integrator):
                drift = max_drift(ChainPendulum(integrator=integrator), 5.0)
                self.assertGreater(drift, 1e-2)

    def testExplicitEulerGainsEnergyOnTheSinglePendulum(self) -> None:
        pendulum = ChainPendulum(node_count=1, initial_angle=0.5, integrator=Integrator.EXPLICIT_EULER)
        drift = run(pendulum, 5.0).history.drift
        self.assertGreater(drift[-1], 0.05)

    def testDampingDissipatesTheEnergy(self) -> None:
        pendulum = ChainPendulum(damping=0.5)
        history = run(pendulum, 8.0).history
        energy = history.kinetic + history.potential
        # Each step loses b |v|² dt, far more than the error of RK4: the energy never rises.
        self.assertTrue((np.diff(energy) <= 1e-9 * energy[0]).all())
        self.assertLess(history.drift[-1], -0.3)

    def testDampedSinglePendulumDecaysAtTheExpectedRate(self) -> None:
        # Small angles: theta'' = -(g / l) theta - (b / m) theta', the envelope decays as exp(-b t / (2 m)).
        damping, mass = 0.4, 2.0
        pendulum = ChainPendulum(node_count=1, mass=mass, damping=damping, initial_angle=0.05, dt=0.004)
        # 7 s is 1750 steps: the history keeps them all.
        history = run(pendulum, 7.0).history
        energy = history.kinetic + history.potential
        # The energy, averaged over the oscillation, decays as exp(-b t / m); compared at full periods.
        period = 2.0 * math.pi / math.sqrt(9.81 / 1.0 - (damping / (2.0 * mass)) ** 2)
        index = np.searchsorted(history.time, 3.0 * period)
        expected = energy[0] * math.exp(-damping / mass * history.time[index])
        self.assertAlmostEqual(energy[index] / expected, 1.0, delta=0.02)

    def testGravityChangeKeepsTheDriftToTheIntegrator(self) -> None:
        pendulum = ChainPendulum()
        run(pendulum, 2.0)
        pendulum.set_gravity(4.0)
        state = run(pendulum, 2.0)
        self.assertLess(float(np.abs(state.history.drift).max()), 1e-4)
        self.assertAlmostEqual(state.energy, state.reference_energy, delta=1e-4 * state.reference_energy)

    def testChaosSeparatesCloseStarts(self) -> None:
        first = run(ChainPendulum(node_count=3, initial_angle=2.0), 15.0)
        second = run(ChainPendulum(node_count=3, initial_angle=2.0 + 1e-6), 15.0)
        self.assertGreater(float(np.abs(first.theta - second.theta).max()), 0.1)


if __name__ == "__main__":
    unittest.main()
