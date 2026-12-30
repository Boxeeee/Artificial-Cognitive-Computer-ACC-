Artificial Cognitive Computer (ACC)

A Proposed Event-Driven, Context-Aware Cognitive Computing Architecture

Original Author: BOX
Contact: Boxeee@proton.me
Version: 1.5
Publication DOI: https://doi.org/10.5281/zenodo.25765793

---

1. Overview

Artificial Cognitive Computer (ACC) is a proposed cognitive computing architecture that explores an alternative approach to information representation, cognitive processing, and event-driven computation.

ACC aims to establish a structured architecture for representing knowledge, processing contextual information, discovering relationships, reasoning, learning, and supporting decision-making.

2. Core Architecture

ACC consists of four main dimensions:

- DCR — Dynamic Cognitive Representation: A structured model for representing entities, properties, relations, states, events, and contexts.
- CP — Cognitive Processing: A set of cognitive functions covering retrieval, reasoning, inference, evaluation, learning, planning, and decision support.
- QRA — Quiescent Reactive Architecture: An event-driven operating model designed around selective activation of relevant processing units.
- PE — Physical Execution: A proposed physical implementation direction for future hardware research and development.

3. Research Direction

ACC explores a cognitive computing model in which information representation, processing, and system activity are organized around context and relevant events.

The architecture is a research proposal. It is not yet a completed processor or experimentally validated hardware implementation. Its performance and energy-efficiency characteristics require further implementation and testing.

4. Documentation

The technical whitepaper and architectural diagrams are available in this repository.

The official archived publication is available through Zenodo:

https://doi.org/10.5281/zenodo.25765793

5. Open Use and Attribution

ACC is published to make the proposed architecture accessible to researchers, developers, institutions, and companies worldwide.

The published documentation and architectural diagrams are licensed under Creative Commons Attribution 4.0 International (CC BY 4.0).

Commercial and non-commercial use, redistribution, and adaptation of these licensed materials are permitted under the license terms.

Suggested attribution:

BOX — Artificial Cognitive Computer (ACC), Version 1.1.

Original publication:
https://doi.org/10.5281/zenodo.25754206

License:
https://creativecommons.org/licenses/by/4.0/

Modifications should be clearly indicated.

This documentation license does not automatically determine the licensing of future software, hardware implementations, patents, or trademarks.

6. Author and Contact

Original Author: BOX
Email: Boxeee@proton.me

---

Artificial Cognitive Computer (ACC) — An open research and architectural proposal.

Official Publication & Repository

- GitHub Repository: https://github.com/Boxeeee/Artificial-Cognitive-Computer-ACC-
- Zenodo Publication: https://zenodo.org/records/25765793
- Permanent DOI: https://doi.org/10.5281/zenodo.25765793

The official publication is archived on Zenodo and assigned a permanent Digital Object Identifier (DOI) for academic citation and long-term reference.

GitHub hosts the project's repository, documentation, and development materials.

### Software Proof of Concept (PoC V0.1)
You can run the 10,000-node network simulation (`acc_poc_simulation.py`) using Python:
`python acc_poc_simulation.py`

You can also run the industrial motor conflict-resolution example (`motor_example.py`):
`python motor_example.py`

To run the full 4-regime stress and benchmark suite (Sparse, Noisy, Bursty, and Adversarial/Late-arriving workloads) and generate `benchmark_results.json`:
`python benchmark_suite.py`

Run automated unit tests (`test_acc.py`):
`python -m unittest test_acc.py`

### Evidence study

The data is synthetic. Cluster growing is a known technique, not a new invention.

Run `evidence_study.py` to reproduce the study:
`python evidence_study.py`

```text

=== Single snapshot ===
Method             Prec  Recall     F1   std   Ops  params
Local threshold   0.449   1.000  0.619 0.035   100  (55,)
Neighbour rule    0.555   0.730  0.623 0.098   174  (50, 1)
Two-path rule     0.616   1.000  0.759 0.060   146  (72, 50, 1)
ACC cluster       0.668   1.000  0.798 0.057   146  (72, 50, 3)
F1 of ACC cluster minus Two-path rule, same cases (mean, 95% interval):
  grid   square  +0.041  [+0.032, +0.050]
  grid   line    +0.045  [+0.036, +0.055]
  grid   L       +0.051  [+0.042, +0.061]
  grid   random  +0.056  [+0.044, +0.067]
  sparse square  +0.031  [+0.024, +0.039]
  sparse line    +0.030  [+0.023, +0.037]
  sparse L       +0.036  [+0.028, +0.044]
  sparse random  +0.020  [+0.013, +0.027]

=== Five snapshots, 2-of-3 persistence filter ===
Method             Prec  Recall     F1   std   Ops  params
Local threshold   0.698   1.000  0.819 0.056   500  (55,)
Neighbour rule    0.839   0.712  0.761 0.092   867  (50, 1)
Two-path rule     0.888   1.000  0.938 0.047   727  (72, 50, 1)
ACC cluster       0.921   1.000  0.957 0.041   727  (72, 50, 3)
F1 of ACC cluster minus Two-path rule, same cases (mean, 95% interval):
  grid   square  +0.021  [+0.015, +0.028]
  grid   line    +0.027  [+0.021, +0.034]
  grid   L       +0.024  [+0.017, +0.031]
  grid   random  +0.020  [+0.014, +0.026]
  sparse square  +0.012  [+0.007, +0.018]
  sparse line    +0.016  [+0.010, +0.021]
  sparse L       +0.016  [+0.011, +0.022]
  sparse random  +0.012  [+0.008, +0.017]

=== Stress test (F1) ===
Condition              Two-path     ACC
as tuned                  0.759   0.798
warm glitches x2          0.663   0.730
warm glitches x4          0.487   0.545
weaker faults 48-64       0.718   0.744
faults of 2 nodes         0.709   0.666

```

### Benchmark scope and limitations

Run `benchmark_suite.py` to generate `benchmark_results.json` and print the measurements produced by the current simulation. It compares ACC's event processing with a standard event-driven queue; it does not use a ground-truth fault dataset and does not measure fault-detection recall. These operation counts are software-model metrics, not hardware performance or energy measurements.

`pe_energy_estimator.py` is an assumption-based analytical model, not a calibrated measurement. Its constants are illustrative and have not been independently validated. See `ACC_Whitepaper_V2_0_Results.md` for the current script outputs and their limitations.

## Evidence study: neighbor cluster detection

Run `python evidence_study.py`. All data is synthetic. Methods are tuned on seeds 1000-1009 and tested on seeds 3000-3099. Single snapshot:

| Method | Precision | Recall | F1 | Ops |
| :--- | ---: | ---: | ---: | ---: |
| Local threshold | 0.449 | 1.000 | 0.619 | 100 |
| Neighbour rule | 0.555 | 0.730 | 0.623 | 174 |
| Two-path rule | 0.616 | 1.000 | 0.759 | 146 |
| ACC cluster | 0.668 | 1.000 | 0.798 | 146 |

Stress test with frozen parameters (F1):

| Condition | Two-path | ACC cluster |
| :--- | ---: | ---: |
| As tuned | 0.759 | 0.798 |
| Warm glitches x2 | 0.663 | 0.730 |
| Warm glitches x4 | 0.487 | 0.545 |
| Weaker faults 48-64 | 0.718 | 0.744 |
| Faults of 2 nodes | 0.709 | 0.666 |

Limitations: ACC does worse on faults of only 2 nodes. Growing a cluster of neighboring nodes is a known technique, not a new invention. Results on real sensor data are not yet available.
