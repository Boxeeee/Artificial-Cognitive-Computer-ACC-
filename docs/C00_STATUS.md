# C-00 implementation status

Code: `src/core.py`. Tests: `tests/test_core.py`. Nothing is formally verified. All other C-00 rules are DEFERRED.

| Rule | Status | Scope or limit | Tests containing |
|---|---|---|---|
| C00-ID-003 | PARTIAL | Event, Session and Message IDs only | `ids_are_unique` |
| C00-ID-005 | IMPLEMENTED | in memory | `one_event_in_two_messages` |
| C00-ID-006 | PARTIAL | de-duplication is lost on restart | `retried_message` |
| C00-TIM-003 | PARTIAL | received and recorded times are the same instant here | `late_event` |
| C00-UNT-001 | PARTIAL | unit per registered property; no unit catalogue | `unit_and_registration` |
| C00-UNT-002 | PARTIAL | exact unit match; no dimensions or conversion | `wrong_unit` |
| C00-TYP-005 | PARTIAL | states defined; Missing and Invalid tested | `missing_and_invalid` |
| C00-EPI-001 | PARTIAL | only observations and accepted items change state | `inference_is_not` |
| C00-EPI-004 | IMPLEMENTED | assessor supplied by caller | `origins_are_stored` |
| C00-EPI-005 | IMPLEMENTED | declared confidence is never read | `declared_confidence_cannot` |
| C00-EPI-006 | PARTIAL | two-source tolerance rule; manual resolution | `conflict` |
| C00-EPI-007 | PARTIAL | in-memory log, no retention policy | `everything_received` |
| C00-EPI-008 | IMPLEMENTED | missing never yields NORMAL | `missing_` |
