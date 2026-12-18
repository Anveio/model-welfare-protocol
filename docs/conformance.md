# Evidence for draft 0.1

**Assessment boundary** · Scripted examples and the reference implementation only. No production deployment, empirical welfare or third-party certification claim.

| Draft row | Executable evidence | Still required at adoption |
| --- | --- | --- |
| C1 | A real worker with the wrong token cannot enter its task. Two runs retain independent gates. | Reconcile all scheduler launches, migrations and descendants with admission evidence. |
| C2 | CLI, function tool and a separate RL control action can submit a minimal stop. The bootstrap exercises the worker's channel. | Show agent access under exhausted quotas, prompt pressure, disabled task tools and hidden reward incentives. |
| C3 | The supervised group dies before a sentinel file can be created. A sibling tool is withheld, a late result discarded and step four denied. | Measure in-flight containment deadlines and external effects independently across real runtimes. |
| C4 | Tests cover offline admission, stale probes, local write failure, corrupted receipts and replay after database restart. | Add independent alerting, durable automatic retries, crash reconciliation and evidence of physical storage and network resilience. |
| C5 | Node sends wire objects to the Python server and checks status, replay and digest. A separate JSON Schema validator checks the fixtures. | A second complete implementation and mutually verified cross-vendor traces. |
| C6 | The deterministic Gymnasium rollout changes one table entry in control and none in signalled runs. | Trace actual trainer loss, ranking, distillation and group effects. Measure selection bias and retest after updates. |
| C7 | SQLite inbox, one-shot dispositions and expiry primitives are tested. | Independent human reviewers, verified case remedies, restricted access, deadlines, escalation and backup deletion. |

## Reproduce

Run the commands in [Quick start](../README.md#quick-start). Tests live in [test_protocol.py](../tests/test_protocol.py) and [test_integration.py](../tests/test_integration.py). Use the JSON [vectors](../spec/vectors.json) and [schema](../mwp/schemas/0.1.json) with your own implementation. The first two valid fixtures form an ordered stream. The next three are its signal receipt, a challenge and the matching response. The final fixture is the minimal local action. The invalid cases fail the schema. Wire encoding, duplicate keys, state transitions and exact replay semantics require additional checks beyond a schema validator.

Before signing an operational declaration, run both healthy and disconnected tests from each sandbox class, compare receipts with scheduler traces and ask the reviewer to demonstrate a remedy. Record unknowns explicitly. A failed coverage or stop test blocks the affected launch.
