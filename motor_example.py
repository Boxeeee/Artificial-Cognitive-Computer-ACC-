"""
Artificial Cognitive Computer (ACC) - Safety-Hardened Industrial Motor Example
Fixes safety & logic edge cases identified in peer review:
1. Directional Thermal Trend: Distinguishes dangerous heating from safe cooling (68°C -> 40°C).
2. Two-Source Confirmation Rule: Emergency shutdown requires independent confirmation from >= 2 sensors.
3. Lossless History: Every observation is assigned a unique sequence ID (no duplicate overwrites).
Author: BOX
"""

import time

class DCRMotorEntity:
    """Represents the Industrial Motor entity with lossless, dual-time history."""
    def __init__(self, motor_id):
        self.motor_id = motor_id
        self.operating_mode = "NORMAL_LOAD"
        self.observations = []  # Immutable append-only log
        self.is_awake = False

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
        # Maintain chronological order by event_time, breaking ties by seq_id
        self.observations.sort(key=lambda x: (x["event_time"], x["seq_id"]))

class SafetyHardenedCP:
    """Implements CP with directional trend awareness and multi-source corroboration."""
    CRITICAL_TEMP_C = 65.0

    @staticmethod
    def infer_hypotheses(observations):
        latest = observations[-1]
        previous = observations[-2] if len(observations) > 1 else None
        hypotheses = []

        if previous:
            delta = latest["temp_c"] - previous["temp_c"]
            if delta > 15.0:
                hypotheses.append("HYPOTHESIS_A: Rapid upward thermal spike")
            elif delta < -15.0:
                hypotheses.append("HYPOTHESIS_B: Rapid cooling or recovery from prior spike")

        if latest["temp_c"] >= SafetyHardenedCP.CRITICAL_TEMP_C:
            hypotheses.append("HYPOTHESIS_C: Critical overheating threshold exceeded")

        return hypotheses if hypotheses else ["HYPOTHESIS_NORMAL: Nominal thermal behavior"]

    @staticmethod
    def evaluate_evidence(observations):
        latest = observations[-1]
        previous = observations[-2] if len(observations) > 1 else None

        # Safe Cooling Check: If temperature dropped into safe range, never trigger emergency
        if previous and latest["temp_c"] < SafetyHardenedCP.CRITICAL_TEMP_C and latest["temp_c"] < previous["temp_c"]:
            return "SAFE_COOLING_RECOVERY", latest["reliability"]

        # Check for critical temperature readings across recent window (last 3 events)
        recent_window = observations[-3:]
        critical_readings = [
            obs for obs in recent_window
            if obs["temp_c"] >= SafetyHardenedCP.CRITICAL_TEMP_C and obs["reliability"] >= 0.70
        ]
        distinct_sensors = {obs["sensor"] for obs in critical_readings}

        if len(distinct_sensors) >= 2:
            avg_conf = sum(o["reliability"] for o in critical_readings) / len(critical_readings)
            return "CORROBORATED_CRITICAL_OVERHEAT", round(avg_conf, 2)
        elif latest["temp_c"] >= SafetyHardenedCP.CRITICAL_TEMP_C:
            return "UNCORROBORATED_SINGLE_SOURCE_SPIKE", latest["reliability"]

        return "NORMAL_OPERATION", latest["reliability"]

    @staticmethod
    def decide_and_gate_execution(evaluation_status, confidence, policy_allow_shutdown=True):
        if evaluation_status == "CORROBORATED_CRITICAL_OVERHEAT" and confidence >= 0.80:
            decision = "EMERGENCY_MOTOR_SHUTDOWN"
            execution_permitted = policy_allow_shutdown
        elif evaluation_status == "UNCORROBORATED_SINGLE_SOURCE_SPIKE":
            decision = "REQUEST_SECONDARY_SENSOR_POLL_AND_WARN"
            execution_permitted = True  # Safe diagnostic action
        else:
            decision = "CONTINUE_NORMAL_OPERATION"
            execution_permitted = True

        return decision, execution_permitted

def run_safety_scenarios():
    print("=== ACC Safety-Hardened Motor Scenarios ===\n")
    cp = SafetyHardenedCP()

    # Scenario 1: Cooling edge case (Noisy 68°C followed by reliable 40°C)
    print("--- Test 1: Cooling Edge Case (68.0°C -> 40.0°C) ---")
    motor1 = DCRMotorEntity("MOTOR_01")
    motor1.add_observation("Sensor_B", temp_c=68.0, reliability=0.45, event_time=100.0)
    motor1.add_observation("Sensor_A", temp_c=40.0, reliability=0.92, event_time=105.0)
    status1, conf1 = cp.evaluate_evidence(motor1.observations)
    dec1, perm1 = cp.decide_and_gate_execution(status1, conf1)
    print(f"Evaluation: {status1} | Decision: {dec1} (Shutdown Prevented!)\n")

    # Scenario 2: Single-source spike vs. Two-source corroboration
    print("--- Test 2: Two-Source Confirmation for Emergency Shutdown ---")
    motor2 = DCRMotorEntity("MOTOR_02")
    motor2.add_observation("Sensor_A", temp_c=72.0, reliability=0.90, event_time=200.0)
    status2a, conf2a = cp.evaluate_evidence(motor2.observations)
    dec2a, _ = cp.decide_and_gate_execution(status2a, conf2a)
    print(f"After 1st Sensor (72°C): {status2a} -> Decision: {dec2a}")

    motor2.add_observation("Sensor_B", temp_c=74.0, reliability=0.88, event_time=202.0)
    status2b, conf2b = cp.evaluate_evidence(motor2.observations)
    dec2b, perm2b = cp.decide_and_gate_execution(status2b, conf2b, policy_allow_shutdown=True)
    print(f"After 2nd Sensor (74°C): {status2b} (Conf: {conf2b}) -> Decision: {dec2b} | Permitted: {perm2b}")

if __name__ == "__main__":
    run_safety_scenarios()
