"""
Artificial Cognitive Computer (ACC) - Safety-Critical Industrial Motor Controller (V1.2)
Implements per-sensor state tracking over bounded time windows to eliminate all edge-case flaws:
1. Ignores low-reliability noise (e.g., 30°C @ 0.05) when evaluating cooling or heating.
2. Enforces strict time-window corroboration (default 10.0s) so readings hours apart never combine.
3. Tracks latest valid state per distinct sensor so rapid polling from Sensor A never erases Sensor B.
4. Guarantees any corroborated overheat ALWAYS triggers at least a high-priority alert (never normal op).
5. Enforces Fail-Safe default (policy_allow_shutdown=False).
Author: BOX
"""

import time

class DCRMotorEntity:
    """Represents the Industrial Motor entity with lossless, dual-time history."""
    def __init__(self, motor_id):
        self.motor_id = motor_id
        self.observations = []  # Immutable append-only log

    def add_observation(self, sensor_id, temp_c, reliability, event_time):
        seq_id = len(self.observations) + 1
        self.observations.append({
            "seq_id": seq_id,
            "sensor": sensor_id,
            "temp_c": temp_c,
            "reliability": reliability,
            "event_time": event_time,
            "record_time": time.time()
        })
        self.observations.sort(key=lambda x: (x["event_time"], x["seq_id"]))

class SafetyCriticalCP:
    """Safety-hardened Cognitive Processor evaluating per-sensor state within a bounded time window."""
    CRITICAL_TEMP_C = 65.0
    SAFE_COOL_TEMP_C = 50.0
    MIN_TRUST_RELIABILITY = 0.70
    CORROBORATION_WINDOW_SEC = 10.0

    @staticmethod
    def _get_latest_trusted_per_sensor(observations, current_time, window_sec):
        """Returns the most recent trusted reading per sensor within [current_time - window_sec, current_time]."""
        latest_by_sensor = {}
        for obs in observations:
            if obs["reliability"] < SafetyCriticalCP.MIN_TRUST_RELIABILITY:
                continue  # Ignore untrusted/noisy readings completely
            if (current_time - obs["event_time"]) > window_sec:
                continue  # Ignore stale readings outside the safety window
            latest_by_sensor[obs["sensor"]] = obs
        return latest_by_sensor

    @staticmethod
    def evaluate_evidence(observations, window_sec=CORROBORATION_WINDOW_SEC):
        if not observations:
            return "NO_DATA", 0.0

        current_time = observations[-1]["event_time"]
        trusted_sensors = SafetyCriticalCP._get_latest_trusted_per_sensor(
            observations, current_time, window_sec
        )

        if not trusted_sensors:
            return "NO_TRUSTED_DATA_IN_WINDOW", 0.0

        hot_sensors = [
            obs for obs in trusted_sensors.values()
            if obs["temp_c"] >= SafetyCriticalCP.CRITICAL_TEMP_C
        ]
        cool_sensors = [
            obs for obs in trusted_sensors.values()
            if obs["temp_c"] <= SafetyCriticalCP.SAFE_COOL_TEMP_C
        ]

        # 1. Corroborated Overheat: >= 2 distinct trusted sensors hot within the time window
        if len(hot_sensors) >= 2:
            avg_conf = sum(o["reliability"] for o in hot_sensors) / len(hot_sensors)
            return "CORROBORATED_CRITICAL_OVERHEAT", round(avg_conf, 2)

        # 2. Single Trusted Sensor Hot: Uncorroborated spike (requires secondary check)
        if len(hot_sensors) == 1:
            return "UNCORROBORATED_SINGLE_SOURCE_SPIKE", hot_sensors[0]["reliability"]

        # 3. Safe Cooling / Normal: No trusted sensors hot, and all active trusted sensors are in safe range
        if len(cool_sensors) == len(trusted_sensors):
            avg_conf = sum(o["reliability"] for o in cool_sensors) / len(cool_sensors)
            return "SAFE_NORMAL_OR_COOLED", round(avg_conf, 2)

        return "TRANSIENT_WARM_STATE", 0.75

    @staticmethod
    def decide_and_gate_execution(evaluation_status, confidence, policy_allow_shutdown=False):
        """Fail-safe decision logic: Corroborated overheat NEVER falls back to normal operation."""
        if evaluation_status == "CORROBORATED_CRITICAL_OVERHEAT":
            if confidence >= 0.80:
                decision = "EMERGENCY_MOTOR_SHUTDOWN"
                execution_permitted = policy_allow_shutdown  # False by default (human/policy gate)
            else:
                # Medium confidence (0.70 - 0.79) still triggers mandatory critical alarm
                decision = "HIGH_PRIORITY_CRITICAL_ALARM_AND_DERATE"
                execution_permitted = True
        elif evaluation_status == "UNCORROBORATED_SINGLE_SOURCE_SPIKE":
            decision = "REQUEST_SECONDARY_SENSOR_POLL_AND_WARN"
            execution_permitted = True
        elif evaluation_status in ("NO_TRUSTED_DATA_IN_WINDOW", "TRANSIENT_WARM_STATE"):
            decision = "SUPERVISORY_WARNING_CHECK_SENSORS"
            execution_permitted = True
        else:
            decision = "CONTINUE_NORMAL_OPERATION"
            execution_permitted = True

        return decision, execution_permitted

if __name__ == "__main__":
    print("=== ACC Safety-Critical Motor Verification (All Reviewer Edge Cases) ===\n")
    cp = SafetyCriticalCP()

    # Case A: Two sensors at 90°C, followed by untrusted noise (30°C @ 0.05) -> Must stay CRITICAL!
    m1 = DCRMotorEntity("M1")
    m1.add_observation("S1", 90.0, 0.90, 100.0)
    m1.add_observation("S2", 90.0, 0.90, 101.0)
    m1.add_observation("S3", 30.0, 0.05, 102.0)  # Untrusted noise
    st1, cf1 = cp.evaluate_evidence(m1.observations)
    dc1, _ = cp.decide_and_gate_execution(st1, cf1)
    print(f"[Case A - Noise After Overheat] Status: {st1} | Decision: {dc1}")

    # Case B: Two sensors at 120°C with 0.75 reliability -> Must trigger HIGH_PRIORITY_CRITICAL_ALARM!
    m2 = DCRMotorEntity("M2")
    m2.add_observation("S1", 120.0, 0.75, 100.0)
    m2.add_observation("S2", 120.0, 0.75, 101.0)
    st2, cf2 = cp.evaluate_evidence(m2.observations)
    dc2, _ = cp.decide_and_gate_execution(st2, cf2)
    print(f"[Case B - 120°C @ 0.75 Conf]    Status: {st2} | Decision: {dc2}")

    # Case C: Two hot readings 24 hours (86400s) apart -> Must NOT corroborate!
    m3 = DCRMotorEntity("M3")
    m3.add_observation("S1", 90.0, 0.95, 1000.0)
    m3.add_observation("S2", 90.0, 0.95, 87400.0)
    st3, cf3 = cp.evaluate_evidence(m3.observations)
    dc3, _ = cp.decide_and_gate_execution(st3, cf3)
    print(f"[Case C - 24h Apart Spikes]     Status: {st3} | Decision: {dc3}")

    # Case D: Sensor B confirms 90°C, then Sensor A sends 3 rapid readings -> Sensor B confirmation preserved!
    m4 = DCRMotorEntity("M4")
    m4.add_observation("S_B", 90.0, 0.90, 100.0)
    m4.add_observation("S_A", 91.0, 0.90, 101.0)
    m4.add_observation("S_A", 92.0, 0.90, 102.0)
    m4.add_observation("S_A", 93.0, 0.90, 103.0)
    st4, cf4 = cp.evaluate_evidence(m4.observations)
    dc4, _ = cp.decide_and_gate_execution(st4, cf4)
    print(f"[Case D - Rapid S_A Polling]    Status: {st4} | Decision: {dc4}")
