# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

import asyncio
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from benchmarks.benchmark_suite import HardenedDCRNode, ACCBenchmarkEngine
from experiments.distributed_quiescence_sim import simulate_quiescence
from src.motor_example import DCRMotorEntity, LatchedMotorSafetyFSM
from benchmarks.real_world_telemetry_benchmark import run_benchmark
from benchmarks.nasa_cmapss_benchmark import run_benchmark as run_nasa_cmapss_benchmark
from benchmarks.nasa_cmapss_benchmark import (
    _acc_predictions,
    _confidence_filtered_rows,
    _persistence_filter,
)
from src.context_management import ContextSnapshot, ContextStore
from src.distributed_control import (
    ExactTokenLedger,
    DistributedTerminationTracker,
    bloom_false_positive_probability,
)
from benchmarks.scalability_ablation import run_study

class TestACCInvariants(unittest.TestCase):

    def test_17_context_suspend_restore_replays_pending_events_losslessly(self):
        store = ContextStore()
        saved = store.suspend(ContextSnapshot(
            node_id=7,
            epoch=3,
            active_state={"temperature": 75.0},
            short_term={"candidate": "derate"},
            long_term={"motor_id": "M7"},
            pending_events=[{"event_id": "e1", "value": 80.0}],
        ))
        self.assertEqual(saved.version, 1)
        restored, replay = store.resume(7)
        self.assertEqual(restored.active_state["temperature"], 75.0)
        self.assertEqual(replay[0]["event_id"], "e1")
        self.assertEqual(restored.pending_events, [])

    def test_18_context_switch_does_not_cross_node_state(self):
        store = ContextStore()
        store.save(ContextSnapshot(node_id="A", epoch=1, short_term={"x": 1}))
        store.save(ContextSnapshot(node_id="B", epoch=1, short_term={"x": 2}))
        snapshot_a = store.restore("A")
        snapshot_b = store.restore("B")
        self.assertEqual(snapshot_a.short_term["x"], 1)
        self.assertEqual(snapshot_b.short_term["x"], 2)

    def test_19_exact_ledger_guarantees_critical_duplicate_rejection(self):
        ledger = ExactTokenLedger()
        self.assertTrue(ledger.accept(4, "critical-1"))
        self.assertFalse(ledger.accept(4, "critical-1"))
        ledger.clear_epoch(4)
        self.assertTrue(ledger.accept(4, "critical-1"))

    def test_20_bloom_false_positive_formula_is_bounded_and_measured(self):
        probability = bloom_false_positive_probability(m=4096, k=2, n=100)
        self.assertGreater(probability, 0.0)
        self.assertLess(probability, 0.05)
        probability_full = bloom_false_positive_probability(m=128, k=2, n=100)
        self.assertGreater(probability_full, probability)

    def test_21_distributed_termination_rejects_queue_and_inflight_race(self):
        tracker = DistributedTerminationTracker([0, 1, 2])
        tracker.begin_event(0)
        tracker.send_message(0, 1)
        tracker.dequeue_message(1)
        self.assertFalse(tracker.globally_quiescent())
        tracker.acknowledge_message(0, 1)
        tracker.finish_event(0)
        self.assertTrue(tracker.globally_quiescent())

    def test_22_scalability_study_covers_requested_node_sizes_and_modes(self):
        report = run_study()
        self.assertEqual(report["node_counts"], [4, 8, 16, 32, 64, 128])
        self.assertEqual(len(report["results"]), 24)
        full = next(row for row in report["results"] if row["node_count"] == 128 and row["mode"] == "full_acc")
        no_memory = next(row for row in report["results"] if row["node_count"] == 128 and row["mode"] == "no_memory_optimization")
        self.assertGreater(no_memory["memory_reads"], full["memory_reads"])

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

    def test_06_lossless_event_log_includes_below_threshold_events(self):
        engine = ACCBenchmarkEngine(num_nodes=10, degree=2)
        critical = [
            {"node_id": 3, "value": 100.0, "confidence": 0.95, "urgency": 1.0,
             "event_time": 100.0 + i, "source": "S1"}
            for i in range(10)
        ]
        engine.process_acc_batch(critical)
        self.assertEqual(len(engine.nodes[3].event_log), 10)

    def test_07_no_fresh_trusted_reading_enters_sensor_fault(self):
        m = DCRMotorEntity("M_SENSOR", ["S1", "S2"])
        fsm = LatchedMotorSafetyFSM()
        state, action = fsm.step(m, controller_now=100.0)
        self.assertEqual((state, action), ("SENSOR_FAULT", "RAISE_SENSOR_FAULT"))

        m.add_observation("S1", 200.0, 0.95, 110.0, controller_now=110.0)
        state, action = fsm.step(m, controller_now=110.0)
        self.assertEqual(state, "WARNING")
        state, action = fsm.step(m, controller_now=121.0)
        self.assertEqual((state, action), ("SENSOR_FAULT", "RAISE_SENSOR_FAULT"))

    def test_08_sensor_fault_recovers_from_two_fresh_trusted_sensors(self):
        m = DCRMotorEntity("M_RECOVERY", ["S1", "S2"])
        fsm = LatchedMotorSafetyFSM()
        fsm.step(m, controller_now=100.0)
        m.add_observation("S1", 49.0, 0.95, 101.0, controller_now=101.0)
        m.add_observation("S2", 48.0, 0.95, 101.0, controller_now=101.0)
        state, action = fsm.step(m, controller_now=101.0)
        self.assertEqual((state, action), ("NORMAL", "NORMAL_RUN"))

        state, _ = fsm.step(m, controller_now=130.0)
        self.assertEqual(state, "SENSOR_FAULT")

    def test_09_low_confidence_outlier_is_flagged_without_value_change(self):
        node = HardenedDCRNode("outlier")
        node.current_value = 30.0
        flagged = node.ingest_event(90.0, "sensor", 100.0, 0.50)
        self.assertTrue(flagged)
        self.assertTrue(node.history[-1]["conflict_flagged"])
        self.assertEqual(node.current_value, 30.0)

    def test_10_late_older_event_does_not_overwrite_newer_value(self):
        node = HardenedDCRNode("timed")
        node.ingest_event(40.0, "sensor", 200.0, 0.95)
        node.ingest_event(60.0, "sensor", 300.0, 0.95)
        node.ingest_event(35.0, "sensor", 150.0, 0.95)
        self.assertEqual(node.current_value, 60.0)

    def test_11_telemetry_benchmark_reports_all_methods_and_metrics(self):
        results = run_benchmark()
        self.assertEqual(
            set(results),
            {"ACC (DCR + QRA + CP)", "Periodic Polling", "Std EDQ"},
        )
        for metrics in results.values():
            self.assertGreater(metrics["total_logical_operations"], 0)
            for name in (
                "recall_pct",
                "precision_pct",
                "false_positive_alert_rate_pct",
            ):
                self.assertGreaterEqual(metrics[name], 0.0)
                self.assertLessEqual(metrics[name], 100.0)
        acc = results["ACC (DCR + QRA + CP)"]
        self.assertIn("operation_reduction_vs_periodic_polling", acc)
        self.assertIn("operation_reduction_vs_std_edq", acc)
        self.assertGreater(acc["operation_reduction_vs_periodic_polling"], 0.0)
        self.assertGreater(acc["operation_reduction_vs_std_edq"], 0.0)

    def test_12_distributed_credit_recovery_reaches_quiescence(self):
        result = asyncio.run(simulate_quiescence(node_count=1_000, seed=7))
        self.assertEqual(result["root_returned_credit"], 1.0)
        self.assertTrue(result["quiescence_detected"])
        self.assertTrue(result["queues_empty"])
        self.assertEqual(result["deadlocks"], 0)
        self.assertEqual(result["livelocks"], 0)
        self.assertGreater(result["messages_processed"], 1_000)
        self.assertGreater(result["mean_message_latency_ms"], 0.0)

    def test_13_nasa_cmapss_benchmark_is_deterministic_and_preserves_credit(self):
        with patch.dict("os.environ", {"NASA_CMAPSS_FD001": ""}):
            results = run_nasa_cmapss_benchmark(use_download=False)
            self.assertEqual(results, run_nasa_cmapss_benchmark(use_download=False))

        self.assertEqual(
            results["metadata"]["dataset"],
            "synthetic FD001-shaped deterministic fallback",
        )
        self.assertEqual(results["metadata"]["source"], "SYNTHETIC_FD001_SHAPED")
        self.assertEqual(results["metadata"]["injected_noise_bursts"], 216)
        self.assertIn("Multivariate EWMA", results)
        self.assertEqual(
            results["metadata"]["confidence_labels"],
            "visible; shared confidence filter applied",
        )
        self.assertEqual(
            results["confidence_hidden"]["metadata"]["confidence_labels"],
            "hidden; no confidence filter applied",
        )
        self.assertGreater(results["metadata"]["injected_glitches"], 0)
        for scenario in (results, results["confidence_hidden"]):
            for name in ("Std EDQ", "LIF-SNN", "Multivariate EWMA",
                         "Proposed ACC (DCR + QRA + CP)"):
                self.assertGreater(scenario[name]["total_logical_synaptic_operations"], 0)
                for metric in ("precision_pct", "recall_pct", "f1_pct",
                               "glitch_false_positive_rate_pct"):
                    self.assertGreaterEqual(scenario[name][metric], 0.0)
                    self.assertLessEqual(scenario[name][metric], 100.0)
        self.assertEqual(
            results["Proposed ACC (DCR + QRA + CP)"]["provenance_conflict_quarantine"],
            "Yes",
        )

        credit = asyncio.run(simulate_quiescence(node_count=32, seed=7))
        self.assertEqual(credit["root_returned_credit"], 1.0)
        self.assertTrue(credit["quiescence_detected"])
        self.assertTrue(credit["queues_empty"])
        self.assertEqual(credit["deadlocks"], 0)
        self.assertEqual(credit["livelocks"], 0)

    def test_14_nasa_cmapss_reads_local_train_test_and_rul_files(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            sensors = [str(value) for value in (518.67, 642, 1580, 1400, 14.62, 21.61,
                554, 2388, 9060, 1.30, 47, 521, 2388, 8138, 8.42, 0.03, 392,
                2388, 100, 39, 23.5)]

            def write_cycles(filename, engine_ids, cycles):
                with (data_dir / filename).open("w", encoding="utf-8") as output:
                    for engine_id in engine_ids:
                        for cycle in range(1, cycles + 1):
                            output.write(
                                " ".join(map(str, (engine_id, cycle, 0, 0, 0, *sensors))) + "\n"
                            )

            write_cycles("train_FD001.txt", (1, 2), 35)
            write_cycles("test_FD001.txt", (1, 2), 5)
            (data_dir / "RUL_FD001.txt").write_text("40\n50\n", encoding="utf-8")
            results = run_nasa_cmapss_benchmark(data_dir=str(data_dir))

        self.assertEqual(results["metadata"]["source"], "REAL_CMAPSS_FD001")
        self.assertEqual(results["metadata"]["samples"], 80)

    def test_15_nasa_rejected_jump_updates_reference_and_recovers(self):
        rows = []
        scores = {}
        for cycle, value in enumerate((642.0, 742.0, 742.0), 1):
            sensors = [0.0] * 21
            sensors[1] = value
            rows.append({
                "engine_id": 1,
                "cycle": cycle,
                "sensors": sensors,
                "confidence": [1.0] * 21,
            })
            normalized = [None] * 21
            for index in (1, 2, 6, 3, 10, 11, 14, 19, 20):
                normalized[index] = 0.9
            scores[(1, cycle)] = (normalized, [0.9, 0.9, 0.0])

        candidates, _ = _acc_predictions(rows, scores)
        self.assertEqual(candidates, [True, False, True])
        self.assertEqual(_persistence_filter(rows, candidates), [False, False, True])

    def test_16_nasa_confidence_filter_is_shared_or_hidden(self):
        row = {
            "sensors": [10.0, 20.0],
            "confidence": [0.99, 0.25],
        }
        visible = _confidence_filtered_rows([row], confidence_visible=True)
        hidden = _confidence_filtered_rows([row], confidence_visible=False)
        self.assertEqual(visible[0]["sensors"], [10.0, None])
        self.assertEqual(hidden[0]["sensors"], [10.0, 20.0])
        self.assertNotIn("confidence", visible[0])
        self.assertNotIn("confidence", hidden[0])

if __name__ == "__main__":
    unittest.main(verbosity=2)
