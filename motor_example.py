# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

import time

class DCRMotorEntity:
    def __init__(self, motor_id, registered_sensors):
        self.motor_id = motor_id
        self.registered_sensors = {s.strip() for s in registered_sensors}
        self.observations = []
        self.rejected_events = []

    def add_observation(self, sensor_id, temp_c, reliability, event_time, controller_now):
        clean_id = sensor_id.strip() if isinstance(sensor_id, str) else ""
        if clean_id not in self.registered_sensors:
            self.rejected_events.append({"reason": "UNREGISTERED_SENSOR", "raw_id": sensor_id, "time": controller_now})
            return False
        if event_time > controller_now + 0.5:
            self.rejected_events.append({"reason": "FUTURE_TIMESTAMP", "sensor": clean_id, "event_time": event_time, "now": controller_now})
            return False

        seq_id = len(self.observations) + 1
        self.observations.append({
            "seq_id": seq_id,
            "sensor": clean_id,
            "temp_c": temp_c,
            "reliability": reliability,
            "event_time": event_time,
            "record_time": controller_now
        })
        self.observations.sort(key=lambda x: (x["event_time"], x["seq_id"]))
        return True

class LatchedMotorSafetyFSM:
    CRITICAL_TEMP_C = 65.0
    SAFE_COOL_TEMP_C = 50.0
    MIN_TRUST = 0.70
    WINDOW_SEC = 10.0
    MIN_COOL_HOLD_SEC = 5.0

    def __init__(self):
        self.state = "NORMAL"
        self.cool_since = None

    def step(self, motor, controller_now, policy_allow_derate=False, policy_allow_shutdown=False, operator_reset=False):
        latest_trusted = {}
        for obs in motor.observations:
            if obs["reliability"] < self.MIN_TRUST:
                continue
            if obs["event_time"] > controller_now or (controller_now - obs["event_time"]) > self.WINDOW_SEC:
                continue
            latest_trusted[obs["sensor"]] = obs

        hot = [o for o in latest_trusted.values() if o["temp_c"] >= self.CRITICAL_TEMP_C]
        all_cool = (len(latest_trusted) >= 2) and all(o["temp_c"] <= self.SAFE_COOL_TEMP_C for o in latest_trusted.values())
        recovery_ready = (len(latest_trusted) >= 2) and all(o["temp_c"] < self.CRITICAL_TEMP_C for o in latest_trusted.values())

        if all_cool:
            if self.cool_since is None:
                self.cool_since = controller_now
        else:
            self.cool_since = None

        if not latest_trusted and self.state in ("NORMAL", "WARNING", "SENSOR_FAULT"):
            self.state = "SENSOR_FAULT"

        if len(hot) >= 2:
            avg_conf = sum(o["reliability"] for o in hot) / len(hot)
            if avg_conf >= 0.80:
                self.state = "EMERGENCY_SHUTDOWN"
            else:
                if self.state != "EMERGENCY_SHUTDOWN":
                    self.state = "LATCHED_ALARM"
        elif len(hot) == 1:
            if self.state == "NORMAL":
                self.state = "WARNING"
            elif self.state == "SENSOR_FAULT":
                self.state = "WARNING"
        else:
            if self.state in ("LATCHED_ALARM", "EMERGENCY_SHUTDOWN"):
                sustained = (self.cool_since is not None) and ((controller_now - self.cool_since) >= self.MIN_COOL_HOLD_SEC)
                if sustained and operator_reset:
                    self.state = "NORMAL"
            elif self.state in ("WARNING", "SENSOR_FAULT") and recovery_ready:
                self.state = "NORMAL"

        if self.state == "EMERGENCY_SHUTDOWN":
            return self.state, ("EXECUTE_SHUTDOWN" if policy_allow_shutdown else "HOLD_SHUTDOWN_AWAITING_POLICY")
        if self.state == "LATCHED_ALARM":
            return self.state, ("EXECUTE_DERATE" if policy_allow_derate else "HOLD_DERATE_AWAITING_POLICY")
        if self.state == "SENSOR_FAULT":
            return self.state, "RAISE_SENSOR_FAULT"
        if self.state == "WARNING":
            return self.state, "POLL_SECONDARY_SENSORS"
        return self.state, "NORMAL_RUN"


if __name__ == "__main__":
    motor = DCRMotorEntity("M1", ["S1", "S2"])
    fsm = LatchedMotorSafetyFSM()

    motor.add_observation("S1", 72.0, 0.95, 100.0, controller_now=100.0)
    motor.add_observation("S2", 74.0, 0.93, 100.0, controller_now=100.0)
    state, action = fsm.step(motor, controller_now=100.0)
    print(f"Motor {motor.motor_id}: {state} - {action}")
