"""Pruebas básicas del motor de simulación (unittest)."""

from __future__ import annotations

import unittest

from simulation.engine import SimulationEngine
from simulation.models import respiration_rate
from utils.export import build_payload, payload_to_excel_bytes, payload_to_json_bytes


class EngineTests(unittest.TestCase):
    def test_chambers_evolve_independently(self) -> None:
        engine = SimulationEngine()
        engine.add_component(0, "glutamate", 1.0)
        engine.add_component(1, "glutamate", 0.2)
        engine.advance(20)

        self.assertLess(engine.chambers[0].o2, engine.chambers[1].o2)

    def test_adp_increases_respiration(self) -> None:
        engine = SimulationEngine()
        engine.add_component(0, "glutamate", 1.0)
        chamber = engine.chambers[0]
        before = respiration_rate(chamber, chamber.state_dict())
        engine.add_component(0, "adp", 1.0)
        after = respiration_rate(chamber, chamber.state_dict())
        self.assertGreater(after, before)

    def test_inhibitor_reduces_respiration(self) -> None:
        engine = SimulationEngine()
        engine.add_component(0, "glutamate", 1.0)
        chamber = engine.chambers[0]
        before = respiration_rate(chamber, chamber.state_dict())
        engine.add_component(0, "cyanide", 1.0)
        after = respiration_rate(chamber, chamber.state_dict())
        self.assertLess(after, before)

    def test_event_registered_with_time(self) -> None:
        engine = SimulationEngine()
        engine.add_component(0, "succinate", 1.0)
        engine.advance(10)
        engine.add_component(1, "fccp", 0.5)

        self.assertEqual(len(engine.events), 2)
        self.assertAlmostEqual(engine.events[-1].time, 10.0, places=6)
        self.assertEqual(engine.events[-1].chamber, 2)

    def test_reset_clears_experiment(self) -> None:
        engine = SimulationEngine()
        engine.add_component(0, "glutamate", 1.0)
        engine.advance(5)
        engine.reset()

        self.assertEqual(engine.sim_time, 0.0)
        self.assertEqual(engine.events, [])
        self.assertEqual(engine.status, "idle")
        self.assertEqual(len(engine.series_df()), 2)

    def test_o2_never_negative(self) -> None:
        engine = SimulationEngine()
        engine.add_component(0, "glutamate", 5.0)
        engine.add_component(0, "adp", 5.0)
        for _ in range(30):
            engine.advance(120)
        self.assertGreaterEqual(engine.chambers[0].o2, 0.0)

    def test_export_payload(self) -> None:
        engine = SimulationEngine()
        engine.add_component(0, "glutamate", 1.0)
        engine.advance(2)
        payload = build_payload(engine, "Prueba")

        self.assertEqual(payload["schema"], "oroboros-datalab/experiment-v1")
        self.assertEqual(len(payload["chambers"]), 2)
        self.assertGreater(len(payload["series"]), 0)
        self.assertGreater(len(payload_to_json_bytes(payload)), 100)
        self.assertGreater(len(payload_to_excel_bytes(payload)), 1000)


if __name__ == "__main__":
    unittest.main()
