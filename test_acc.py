"""
Artificial Cognitive Computer (ACC) - Automated Unit Test Suite (V1.2)
Verifies all architectural invariants and safety-critical motor scenarios:
1. DCR Lossless History Preservation (10 identical readings preserved)
2. DCR Conflict Rejection & Dual-Time Late Arrival Ordering
3. QRA Quiescent Noise Filtering
4. Motor Safety Case A: Untrusted low-reliability reading (30°C @ 0.05) cannot cancel overheat
5. Motor Safety Case B: Medium-confidence overheat (120°C @ 0.75) triggers mandatory critical alarm
6. Motor Safety Case C: Hot readings 24 hours apart do NOT falsely corroborate
7. Motor Safety Case D: Rapid polling from Sensor A does NOT erase Sensor B's confirmation
8. Fail-Safe Default: policy_allow_shutdown defaults to False
Author: BOX
"""

import unittest
from benchmark_suite import HardenedDCRNode, ACCBenchmarkEngine
from motor_example import DCRMotorEntity, SafetyCriticalCP

class TestACCInvariants(unittest.TestCase):

    def test_01_dcr_lossless_history(self):
        motor = DCRMotorEntity("M_HIST")
        for i in range(10):
            motor.add_observation("Sensor_A", 70.0, 0.95, 100.0 + i)
        self.assertEqual(len(motor.observations), 10)

    def test_02_dcr_conflict_and_dual_time(self):
        node = HardenedDCRNode(node_id=2)
        node.ingest_event(value=50.0, source="S_A", event_time=200.0, confidence=0.90)
        node.ingest_event(value=42.0, source="S_B", event_time=150.0, confidence=0.90)
        is_conflict = node.ingest_event(value=130.0, source="Bad", event_time=205.0, confidence=0.20)

        self.assertTrue(is_conflict)
        self.assertEqual(node.history[0]["event_time"], 150.0)
        self.assertEqual(node.current_value, 50.0)

    def test_03_qra_noise_filtering(self):
        engine = ACCBenchmarkEngine(num_nodes=100, degree=4)
        noise = [{"node_id": 10, "value": 26.0, "confidence": 0.80, "urgency": 0.10, "event_time": 100.0, "source": "Amb"}]
        res = engine.process_acc_batch(noise)
        self.assertEqual(res["acc_wakeups"], 0)

    def test_04_motor_untrusted_cooling_noise_ignored(self):
        """Case A: 2 sensors at 90°C + 1 untrusted reading (30°C @ 0.05) must remain CRITICAL."""
        m = DCRMotorEntity("M1")
        m.add_observation("S1", 90.0, 0.90, 100.0)
        m.add_observation("S2", 90.0, 0.90, 101.0)
        m.add_observation("S3", 30.0, 0.05, 102.0)

        status, conf = SafetyCriticalCP.evaluate_evidence(m.observations)
        decision, permitted = SafetyCriticalCP.decide_and_gate_execution(status, conf)

        self.assertEqual(status, "CORROBORATED_CRITICAL_OVERHEAT")
        self.assertEqual(decision, "EMERGENCY_MOTOR_SHUTDOWN")
        self.assertFalse(permitted)  # Fail-safe default must be False

    def test_05_motor_medium_confidence_overheat_never_normal(self):
        """Case B: 2 sensors at 120°C @ 0.75 confidence must trigger mandatory critical alarm."""
        m = DCRMotorEntity("M2")
        m.add_observation("S1", 120.0, 0.75, 100.0)
        m.add_observation("S2", 120.0, 0.75, 101.0)

        status, conf = SafetyCriticalCP.evaluate_evidence(m.observations)
        decision, _ = SafetyCriticalCP.decide_and_gate_execution(status, conf)

        self.assertEqual(status, "CORROBORATED_CRITICAL_OVERHEAT")
        self.assertEqual(decision, "HIGH_PRIORITY_CRITICAL_ALARM_AND_DERATE")

    def test_06_motor_stale_readings_24h_apart_not_corroborated(self):
        """Case C: Two hot readings 24 hours apart must NOT trigger corroborated shutdown."""
        m = DCRMotorEntity("M3")
        m.add_observation("S1", 90.0, 0.95, 1000.0)
        m.add_observation("S2", 90.0, 0.95, 87400.0)

        status, conf = SafetyCriticalCP.evaluate_evidence(m.observations)
        decision, _ = SafetyCriticalCP.decide_and_gate_execution(status, conf)

        self.assertEqual(status, "UNCORROBORATED_SINGLE_SOURCE_SPIKE")
        self.assertNotEqual(decision, "EMERGENCY_MOTOR_SHUTDOWN")

    def test_07_motor_rapid_polling_preserves_secondary_confirmation(self):
        """Case D: Sensor B confirms 90°C, followed by 3 rapid readings from Sensor A."""
        m = DCRMotorEntity("M4")
        m.add_observation("S_B", 90.0, 0.90, 100.0)
        m.add_observation("S_A", 91.0, 0.90, 101.0)
        m.add_observation("S_A", 92.0, 0.90, 102.0)
        m.add_observation("S_A", 93.0, 0.90, 103.0)

        status, conf = SafetyCriticalCP.evaluate_evidence(m.observations)
        decision, permitted = SafetyCriticalCP.decide_and_gate_execution(status, conf, policy_allow_shutdown=True)

        self.assertEqual(status, "CORROBORATED_CRITICAL_OVERHEAT")
        self.assertEqual(decision, "EMERGENCY_MOTOR_SHUTDOWN")
        self.assertTrue(permitted)

if __name__ == "__main__":
    unittest.main(verbosity=2)
