"""
Artificial Cognitive Computer (ACC) - End-to-End Operational Example (Whitepaper Sec. 8)
Demonstrates DCR conflict awareness, QRA selective wake-up, and CP separation of
Inference, Evaluation, Decision, and Policy-Gated Execution.
Author: BOX
"""

import time

class DCRMotorEntity:
    """Represents the Industrial Motor entity and its historical observations."""
    def __init__(self, motor_id):
        self.motor_id = motor_id
        self.operating_mode = "NORMAL_LOAD"
        self.observations = []  # Preserves full history & provenance
        self.is_awake = False   # QRA default: Quiescent

    def add_observation(self, sensor_id, temp_c, reliability, event_time):
        self.observations.append({
            "sensor": sensor_id,
            "temp_c": temp_c,
            "reliability": reliability,
            "event_time": event_time,
            "record_time": time.time()
        })

class CognitiveProcessor:
    """Implements CP functions: Inference -> Evaluation -> Policy-Controlled Decision."""
    
    @staticmethod
    def infer_hypotheses(observations):
        """Step 1: Generate candidate explanations (NOT accepted as facts yet)."""
        latest = observations[-1]
        previous = observations[-2] if len(observations) > 1 else None
        hypotheses = []

        if latest["temp_c"] >= 60.0:
            hypotheses.append("HYPOTHESIS_A: Genuine motor overheating")
        if previous and abs(latest["temp_c"] - previous["temp_c"]) > 20.0:
            hypotheses.append("HYPOTHESIS_B: Possible sensor drift or hardware glitch")
        
        return hypotheses

    @staticmethod
    def evaluate_evidence(observations, hypotheses):
        """Step 2: Assess evidence, sensor reliability, and contradictions."""
        if len(observations) < 2:
            return "INSUFFICIENT_DATA", 0.5

        s1, s2 = observations[-2], observations[-1]
        conflict_detected = abs(s1["temp_c"] - s2["temp_c"]) > 15.0

        if conflict_detected:
            # Weight by sensor reliability profile
            if s2["reliability"] > s1["reliability"]:
                return "CONFLICT_RESOLVED_FAVOR_HIGH_RELIABILITY", s2["reliability"]
            else:
                return "UNRESOLVED_SENSOR_CONFLICT", 0.40
        
        return "CONSISTENT_READINGS", 0.95

    @staticmethod
    def decide_and_gate_execution(evaluation_status, confidence, policy_allow_shutdown=False):
        """Step 3: Separate Decision from Execution using strict Policy Gates."""
        if evaluation_status == "UNRESOLVED_SENSOR_CONFLICT":
            decision = "ISSUE_MAINTENANCE_WARNING"
            execution_permitted = True  # Safe alert allowed
        elif evaluation_status == "CONFLICT_RESOLVED_FAVOR_HIGH_RELIABILITY" and confidence > 0.85:
            decision = "EMERGENCY_MOTOR_SHUTDOWN"
            # Execution Gate checks external safety policy
            execution_permitted = policy_allow_shutdown
        else:
            decision = "CONTINUE_MONITORING"
            execution_permitted = True

        return decision, execution_permitted

def run_motor_scenario():
    print("--- ACC End-to-End Operational Example (Industrial Motor) ---\n")
    motor = DCRMotorEntity("MOTOR_UNIT_01")
    cp = CognitiveProcessor()

    # Event 1: Earlier reading from Sensor A (High reliability)
    print("[Event 1] Sensor_A reports 40.0°C (Reliability: 0.92)")
    motor.add_observation("Sensor_A", temp_c=40.0, reliability=0.92, event_time="08:00:00")

    # Event 2: Later reading from Sensor B (Lower reliability, conflicting spike)
    print("[Event 2] Sensor_B reports 68.0°C (Reliability: 0.45)")
    motor.add_observation("Sensor_B", temp_c=68.0, reliability=0.45, event_time="08:05:00")

    # QRA Threshold Check -> Wakes up Motor's local cognitive region
    print("\n[QRA] Anomaly threshold exceeded -> Waking up Motor local region...")
    motor.is_awake = True

    # CP Pipeline execution
    hypotheses = cp.infer_hypotheses(motor.observations)
    print(f"[CP - Inference] Candidate explanations generated: {hypotheses}")

    eval_status, confidence = cp.evaluate_evidence(motor.observations, hypotheses)
    print(f"[CP - Evaluation] Status: {eval_status} (Confidence: {confidence:.2f})")

    decision, permitted = cp.decide_and_gate_execution(eval_status, confidence, policy_allow_shutdown=False)
    print(f"[CP - Decision] Selected Action: {decision}")
    print(f"[Execution Gate] Permitted by Policy: {permitted}")

    # QRA Stabilization & Return to Quiescence
    motor.is_awake = False
    print("\n[QRA] Local region stabilized -> Returned to Quiescent state.")
    print(f"[DCR] Total historical records preserved: {len(motor.observations)} (No data overwritten)")

if __name__ == "__main__":
    run_motor_scenario()
