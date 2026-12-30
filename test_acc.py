import random
import unittest
from benchmark_suite import HardenedDCRNode, ACCBenchmarkEngine
from motor_example import DCRMotorEntity, LatchedMotorSafetyFSM

class TestACCInvariants(unittest.TestCase):

    def test_01_dcr_lossless_history(self):
        m = DCRMotorEntity("M1", ["S1", "S2"])
        for i in range(10):
            m.add_observation("S1", 70.0, 0.95, 100.0 + i, controller_now=110.0)
        self.assertEqual(len(m.observations), 10)

    def test_02_reject_future_timestamp_and_unregistered_sensor(self):
        m = DCRMotorEntity("M1", ["S1", "S2"])
        m.add_observation("S1", 90.0, 0.90, 100.0, controller_now=100.0)
        m.add_observation("S2", 90.0, 0.90, 101.0, controller_now=101.0)
        ok_future = m.add_observation("S2", 30.0, 0.05, 99999.0, controller_now=102.0)
        ok_spoof = m.add_observation("S1 ", 90.0, 0.95, 102.0, controller_now=102.0)

        self.assertFalse(ok_future)
        self.assertTrue(ok_spoof)
        self.assertEqual(m.observations[-1]["sensor"], "S1")

        fsm = LatchedMotorSafetyFSM()
        state, action = fsm.step(m, controller_now=102.0, policy_allow_shutdown=False)
        self.assertEqual(state, "EMERGENCY_SHUTDOWN")
        self.assertEqual(action, "HOLD_SHUTDOWN_AWAITING_POLICY")

    def test_03_latched_alarm_and_separate_derate_policy(self):
        m = DCRMotorEntity("M2", ["S1", "S2"])
        fsm = LatchedMotorSafetyFSM()

        m.add_observation("S1", 120.0, 0.75, 100.0, controller_now=100.0)
        m.add_observation("S2", 120.0, 0.75, 101.0, controller_now=101.0)
        state, action = fsm.step(m, controller_now=101.0, policy_allow_derate=False)
        self.assertEqual(state, "LATCHED_ALARM")
        self.assertEqual(action, "HOLD_DERATE_AWAITING_POLICY")

        m.add_observation("S1", 49.0, 0.95, 102.0, controller_now=102.0)
        m.add_observation("S2", 49.0, 0.95, 102.0, controller_now=102.0)
        state_still_latched, _ = fsm.step(m, controller_now=102.0, operator_reset=False)
        self.assertEqual(state_still_latched, "LATCHED_ALARM")

        m.add_observation("S1", 45.0, 0.95, 108.0, controller_now=108.0)
        m.add_observation("S2", 45.0, 0.95, 108.0, controller_now=108.0)
        state_cleared, _ = fsm.step(m, controller_now=108.0, operator_reset=True)
        self.assertEqual(state_cleared, "NORMAL")

    def test_04_fsm_fuzz_invariant_1000_steps(self):
        random.seed(42)
        m = DCRMotorEntity("M_FUZZ", ["S1", "S2"])
        fsm = LatchedMotorSafetyFSM()
        was_latched = False

        for t in range(1, 1001):
            sensor = random.choice(["S1", "S2", "S1 ", "ROGUE"])
            temp = random.uniform(20.0, 130.0)
            rel = random.uniform(0.01, 0.99)
            ev_t = float(t) + random.choice([-2.0, 0.0, 50.0])
            m.add_observation(sensor, temp, rel, ev_t, controller_now=float(t))
            state, _ = fsm.step(m, controller_now=float(t), operator_reset=False)
            if state in ("LATCHED_ALARM", "EMERGENCY_SHUTDOWN"):
                was_latched = True
            if was_latched:
                self.assertIn(state, ("LATCHED_ALARM", "EMERGENCY_SHUTDOWN"))

    def test_05_qra_noise_filtering(self):
        engine = ACCBenchmarkEngine(num_nodes=100, degree=4)
        noise = [{"node_id": 10, "value": 26.0, "confidence": 0.80, "urgency": 0.10, "event_time": 100.0, "source": "Amb"}]
        res = engine.process_acc_batch(noise)
        self.assertEqual(res["acc_wakeups"], 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
