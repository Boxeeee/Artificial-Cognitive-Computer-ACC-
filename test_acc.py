"""
Artificial Cognitive Computer (ACC) - Automated Unit Test Suite
Verifies core architectural invariants defined in the ACC Whitepaper:
1. DCR History Preservation (No silent overwrites)
2. DCR Conflict Awareness (Rejecting untrusted anomalous spikes)
3. DCR Dual-Time Ordering (Handling late-arriving out-of-order events)
4. QRA Threshold Gate (Keeping network quiescent during sub-threshold noise)
5. CP Execution Gate (Strict separation of decision and policy-gated execution)
Author: BOX
"""

import unittest
from benchmark_suite import HardenedDCRNode, ACCBenchmarkEngine
from motor_example import CognitiveProcessor

class TestACCInvariants(unittest.TestCase):

    def test_01_dcr_history_preservation(self):
        """Ensure DCR preserves prior observations rather than erasing them."""
        node = HardenedDCRNode(node_id=1)
        node.ingest_event(value=30.0, source="Sensor_1", event_time=100.0, confidence=0.95)
        node.ingest_event(value=35.0, source="Sensor_1", event_time=200.0, confidence=0.95)

        self.assertEqual(len(node.history), 2)
        self.assertEqual(node.history[0]["value"], 30.0)
        self.assertEqual(node.history[1]["value"], 35.0)
        self.assertEqual(node.current_value, 35.0)

    def test_02_dcr_conflict_rejection(self):
        """Ensure untrusted conflicting spikes are flagged and do not corrupt current state."""
        node = HardenedDCRNode(node_id=2)
        node.ingest_event(value=40.0, source="Reliable_Sensor", event_time=100.0, confidence=0.95)
        
        # Inject massive spike with low confidence (0.20)
        is_conflict = node.ingest_event(value=130.0, source="Faulty_Sensor", event_time=105.0, confidence=0.20)

        self.assertTrue(is_conflict)
        self.assertEqual(node.current_value, 40.0)  # State must remain protected at 40.0
        self.assertEqual(len(node.history), 2)      # Conflicting observation still logged for audit

    def test_03_dcr_dual_time_late_arrival(self):
        """Ensure late-arriving events are sorted by event_time, not arrival/record_time."""
        node = HardenedDCRNode(node_id=3)
        # Event at t=200 arrives FIRST
        node.ingest_event(value=50.0, source="Sensor_A", event_time=200.0, confidence=0.90)
        # Event at t=150 arrives LATE
        node.ingest_event(value=42.0, source="Sensor_B", event_time=150.0, confidence=0.90)

        self.assertEqual(node.history[0]["event_time"], 150.0)
        self.assertEqual(node.history[1]["event_time"], 200.0)
        # Current state must reflect the chronologically latest event (t=200 -> 50.0)
        self.assertEqual(node.current_value, 50.0)

    def test_04_qra_quiescent_noise_filtering(self):
        """Ensure sub-threshold noise does not trigger unnecessary network wake-ups."""
        engine = ACCBenchmarkEngine(num_nodes=100, degree=4)
        noise_events = [
            {"node_id": 10, "value": 26.0, "confidence": 0.80, "urgency": 0.10,
             "event_time": 100.0, "source": "Ambient"}
        ]
        result = engine.process_acc_batch(noise_events)
        self.assertEqual(result["acc_wakeups"], 0)

    def test_05_cp_policy_execution_gate(self):
        """Ensure high-confidence emergency decisions are still blocked if policy forbids execution."""
        decision, permitted = CognitiveProcessor.decide_and_gate_execution(
            evaluation_status="CONFLICT_RESOLVED_FAVOR_HIGH_RELIABILITY",
            confidence=0.95,
            policy_allow_shutdown=False
        )
        self.assertEqual(decision, "EMERGENCY_MOTOR_SHUTDOWN")
        self.assertFalse(permitted)

if __name__ == "__main__":
    unittest.main(verbosity=2)
