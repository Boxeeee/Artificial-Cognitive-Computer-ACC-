# ACC C-01: DCR Context and Memory

**Version:** 0.1.0 | **Status:** APPROVED (2027-01-02) | **Depends on:** C-00 v0.3.0

Nothing here claims implementation.

## 1. Scope
C-01 defines what DCR remembers, how it changes and how conflicts arise. Decisions and actions belong to C-02, admission and communication to QRA, physical memory to PE.

Terms: **trusted** means receiver-assessed confidence at or above the configured minimum. **Dangerous** means a valid value at or above the alarm threshold of that property (high-side thresholds only in this version).

## 2. What is remembered
- C01-MEM-001 The event journal records every received event and its outcome. It is append-only.
- C01-MEM-002 Current state is derived per (entity, property) and references the event that produced it.
- C01-MEM-003 Current state can be rebuilt by replaying the journal in recorded order, giving the same result under the same configuration and assessed confidences.
- C01-MEM-004 Confidence assessed at receipt is stored with the record and reused on replay.

## 3. Context versions
- C01-CTX-001 A context has a stable Context ID and a version that increases on each approved content change.
- C01-CTX-002 Older versions stay readable. A save never overwrites them.
- C01-CTX-003 An update states the version it was based on. If that is no longer current, it is rejected.
- C01-CTX-004 Discarding a context marks it closed. Its ID and version numbers are never reused.
- C01-CTX-005 Suspend and resume keep pending events in order; none is lost or applied twice.

## 4. Conflict
A conflict candidate is a reading from a different source, within the time window, differing from the current value by more than the declared tolerance.

- C01-CNF-001 If either value is dangerous, any source may raise a conflict, and the alarm is raised.
- C01-CNF-002 If neither is dangerous, a conflict arises only when both sources are trusted.
- C01-CNF-003 A non-dangerous untrusted candidate is logged and does not replace or block a trusted current value.
- C01-CNF-004 A non-dangerous trusted reading replaces an untrusted current value without a conflict.
- C01-CNF-005 Conflicting events are all kept and linked. The current value is unavailable until resolved.
- C01-CNF-006 Resolution is explicit and records who, when, why and the chosen event.
- C01-CNF-007 Resolution never clears an alarm. Only a later trusted reading below threshold does (C00-EPI-005).

## 5. Acceptance tests

| Rules | Test |
|---|---|
| MEM-001, MEM-003, MEM-004 | replaying the journal gives identical state |
| CTX-002 | version 1 is readable after version 2 |
| CTX-003 | an update from a stale version is rejected |
| CTX-004 | a discarded ID cannot restart at version 1 |
| CNF-001 | an untrusted dangerous reading raises conflict and alarm |
| CNF-002, CNF-003 | an untrusted safe reading does not block a trusted value |
| CNF-004 | a trusted reading replaces an untrusted one |
| CNF-006, CNF-007 | resolution is recorded and the alarm remains |

## 6. Known limits and open decisions
- An untrusted source can still raise a false alarm with a dangerous value. This is deliberate (safety first); rate limiting belongs to C-03/C-11.
- Open: durable storage, retention limits, conflict timeout and escalation, low-side thresholds, relations between entities (planned for 0.2.0).
