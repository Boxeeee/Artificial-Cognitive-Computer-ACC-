"""
Artificial Cognitive Computer (ACC) - Automated Unit Test Suite (Hardened V1.1)
Verifies core architectural invariants and peer-review safety requirements:
1. DCR Lossless History Preservation (10 identical readings preserved without overwrite)
2. DCR Conflict Awareness (Rejecting untrusted anomalous spikes)
3. DCR Dual-Time Ordering (Handling late-arriving out-of-order events)
4. QRA Threshold Gate (Keeping network quiescent during sub-threshold noise)
5. CP Thermal Cooling Safety (68°C -> 40°C cooling must NOT trigger emergency shutdown)
6. CP Two-Source Confirmation & Policy Gate (Requires >=2 corroborated sources + policy approval)
Author: BOX
"""

import unittest
from benchmark_suite import HardenedDCRNode, ACCBenchmarkEngine
from motor_example import DCRMotorEntity, SafetyHardenedCP

class TestACCInvariants(unittest.TestCase):

    def test_01_dcr_lossless_history_preservation(self):
        """Ensure 10 consecutive identical readings are all preserved in history."""
        motor = DCRMotorEntity("MOTOR_TEST_01")
        for i in range(10):
            motor.add_observation("Sensor_A", temp_c=70.0, reliability=0.95, event_time=100.0 + i)

        self.assertEqual(len(motor.observations), 10)
        self.assertEqual(motor.observations[0]["seq_id"], 1)
        self.assertEqual(motor.observations[-1]["seq_id"], 10)

    def test_02_dcr_conflict_rejection(self):
        """Ensure untrusted conflicting spikes are flagged and do not corrupt current state."""
        node = HardenedDCRNode(node_id=2)
        node.ingest_event(value=40.0, source="Reliable_Sensor", event_time=100.0, confidence=0.95)
        
        is_conflict = node.ingest_event(value=130.0, source="Faulty_Sensor", event_time=105.0, confidence=0.20)

        self.assertTrue(is_conflict)
        self.assertEqual(node.current_value, 40.0)
        self.assertEqual(len(node.history), 2)

    def test_03_dcr_dual_time_late_arrival(self):
        """Ensure late-arriving events are sorted by event_time, not arrival/record_time."""
        node = HardenedDCRNode(node_id=3)
        node.ingest_event(value=50.0, source="Sensor_A", event_time=200.0, confidence=0.90)
        node.ingest_event(value=42.0, source="Sensor_B", event_time=150.0, confidence=0.90)

        self.assertEqual(node.history[0]["event_time"], 150.0)
        self.assertEqual(node.history[1]["event_time"], 200.0)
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

    def test_05_cp_cooling_trend_safety(self):
        """Ensure temperature drop from 68°C to 40°C does NOT trigger emergency shutdown."""
        motor = DCRMotorEntity("MOTOR_COOLING")
        motor.add_observation("Sensor_B", temp_c=68.0, reliability=0.45, event_time=10.0)
        motor.add_observation("Sensor_A", temp_c=40.0, reliability=0.92, event_time=15.0)

        status, conf = SafetyHardenedCP.evaluate_evidence(motor.observations)
        decision, _ = SafetyHardenedCP.decide_and_gate_execution(status, conf)

        self.assertEqual(status, "SAFE_COOLING_RECOVERY")
        self.assertNotEqual(decision, "EMERGENCY_MOTOR_SHUTDOWN")

    def test_06_cp_two_source_confirmation_and_policy_gate(self):
        """Ensure emergency shutdown requires >=2 independent sensors AND policy approval."""
        motor = DCRMotorEntity("MOTOR_CORROBORATE")
        motor.add_observation("Sensor_A", temp_c=75.0, reliability=0.95, event_time=20.0)

        # Single source must NOT trigger shutdown
        status1, conf1 = SafetyHardenedCP.evaluate_evidence(motor.observations)
        dec1, _ = SafetyHardenedCP.decide_and_gate_execution(status1, conf1, policy_allow_shutdown=True)
        self.assertEqual(dec1, "REQUEST_SECONDARY_SENSOR_POLL_AND_WARN")

        # Second independent source confirms overheat
        motor.add_observation("Sensor_B", temp_c=76.0, reliability=0.90, event_time=21.0)
        status2, conf2 = SafetyHardenedCP.evaluate_evidence(motor.observations)
        self.assertEqual(status2, "CORROBORATED_CRITICAL_OVERHEAT")

        # Blocked when policy_allow_shutdown=False
        dec_blocked, perm_blocked = SafetyHardenedCP.decide_and_gate_execution(status2, conf2, policy_allow_shutdown=False)
        self.assertEqual(dec_blocked, "EMERGENCY_MOTOR_SHUTDOWN")
        self.assertFalse(perm_blocked)

if __name__ == "__main__":
    unittest.main(verbosity=2)
