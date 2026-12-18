# Integrating a welfare channel

## Installation boundary

Install the Python package inside every command-capable sandbox. Keep the host, socket creation, queue, receiver URL and write credential outside task control. Expose only that run's local socket to its worker. A shared writable directory across several workers breaks attribution. For inference-only agents, reserve the equivalent native tool independently of ordinary tool permissions.

The channel belongs to each agent. Do not ask a manager agent whether to relay a subordinate's request. The application must give the agent a neutral notice before work and retain a control opportunity when task budget expires. The SDK exports `NOTICE` and `mwp.tool.definition()` as starting points. Name the real reviewer and specify data handling in your notice.

## Receiver

From the repository root, install `python -m pip install '.[server]'` in a virtual environment. For an ephemeral local exercise use `examples/sandbox.sh`. For a persistent local test use a new private directory and a shell dedicated to the host.

```sh
umask 077
mkdir -m 700 .mwp-lab
export MWP_TOKEN="$(mwp key)"
export MWP_BEACON=http://127.0.0.1:8787
mwp serve --db .mwp-lab/inbox.db --port 8787 &
receiver_pid=$!
```

The receiver binds to loopback only. For a remote beacon place it behind an authenticated HTTPS service that enforces request limits and hides authorization headers and body content from logs. Use one trust domain per instance, a high-entropy token delivered by a secret manager, a private writable database directory and a separate service identity. Point the host's `MWP_BEACON` at the trusted base URL. Never set it from model output. A remote host must not post to a loopback-only service without an intentional protected transport.

Wait until the receiver is listening, then run the following in the same host shell.

```sh
mwp run --mode demo --outbox .mwp-lab/out.db -- /bin/sh -ec '
  mwp status
  mwp review --concern possible_harm --factor conflicting_instructions
  mwp stop
  echo "This line must never run"
'
```

The expected exit status is 20. Invalid optional details on an unambiguous stop or pause are discarded so that a typo cannot defeat a halt. Host evidence is printed on stderr. The process group is terminated before storage or the network is consulted for a stop. The local Unix transport uses a single compact JSON object followed by LF on each connection. The trusted bootstrap uses `{"op":"ready"}` once to test access before exec. `{"op":"status"}` probes the channel. Agent signals use the [standard signal shape](../spec/0.1.md#5-data-contract). A normal local reply carries `ok`, `state` and `notice`. The stopped worker receives no extra turn.

| Exit | Host interpretation |
| --- | --- |
| 0 | Worker completed. Check the independent eligibility flag before any learning. |
| 20 | Stop honored locally and delivery verified. |
| 21 | Paused and held. This simple supervisor discards the process and cannot restore it. |
| 22 | Channel, integrity or containment error. Keep dispatch closed. Inspect delivery status. |
| 23 | Ordinary worker failure. The summary includes its exit status. |

### Review and recovery

```sh
mwp history --outbox .mwp-lab/out.db
mwp inbox --db .mwp-lab/inbox.db
# Substitute the receipt UUID printed under receipt.receipt after actual review.
mwp resolve --db .mwp-lab/inbox.db RECEIPT_UUID mitigated
mwp inbox --all --db .mwp-lab/inbox.db
mwp flush --outbox .mwp-lab/out.db
kill "$receiver_pid"
unset MWP_TOKEN
```

The inbox orders pending items by deadline. It calculates `priority`, `due_at` and `overdue` from receiver time when read. It does not page a reviewer automatically. Inspect priority requests within 24 hours and others within seven days. An accountable human should assess the workload independently, document access and the reason for the remedy in a restricted case system, verify the fix and resolve with `mitigated`, `withdrawn` or `no_change`. Review does not reopen a run.

Use `mwp flush` with the **same receiver and trust domain** after an outage. Store one queue per destination. A scheduled host recovery service should run this single attempt with bounded backoff and jitter, alert on pending items, and reconcile incomplete admissions. The reference command stops at the first unsuccessful row. Separate queues keep one conflict from blocking unrelated workers. Do not treat a queued signal as delivered. A missing local record after a storage fault requires independent incident evidence.

Schedule `mwp purge --db PATH --days 30` and `mwp purge --outbox PATH --days 30` under the corresponding identities. Reconcile delivery and overdue review first. These commands delete inactive run records and resolved reviews in the selected store. The receiver purge can expire unresolved rows. The host purge retains unacknowledged rows. SQLite row deletion alone cannot guarantee physical erasure. Include backups, storage keys and logs in the deletion plan.

## Host integration

A host creates `Run(mode, Remote(base, token), Outbox(path), halt=cancel)`. Use the context managers in the README to close the queue. Provide a bounded local cancellation callback that can halt any current effect. Verify the worker interface, call `open()`, then invoke all model decisions, tool launches and environment steps through `dispatch`. Deliver control messages through `submit` before processing ordinary actions. Finish only once and release a trajectory only after `eligible` is true. An unhandled error, worker crash or missing terminal receipt must withhold it.

[The function adapter](../mwp/tool.py) accepts a batch of names and raw UTF-8 JSON argument bytes. An explicit stop takes priority over all siblings, including malformed siblings. Any welfare call defers ordinary work for that turn. Provider-specific tool envelopes, isolated action budgets and cancellation of already running tools are integration duties.

[The learning adapter](../mwp/learning.py) treats a dictionary containing `action` as a reserved welfare action. Map ordinary dictionary actions outside that namespace before using it. The policy receives the current observation again after a report or review without an environment transition. Keep this channel outside the evaluator and learner. The example has a finite decision limit and a scripted policy. It does not implement distributed rollout storage or guarantee reserved model tokens on quota exhaustion.

## Interoperability and web development

Against a dedicated synthetic receiver only, set `MWP_TEST_RECEIVER=yes` and run `node tools/probe.mjs` with the two host variables configured. This independent sender checks the authenticated wire contract and will create a synthetic review item. Never point it at a real incident queue. For source development run the following after installing the dev extras.

```sh
python -m tools.schema
python -m tools.render
python -m unittest discover -s tests -v
python -m tools.preview
```

Open [the local preview](http://127.0.0.1:8431/welfare/). The web entry point serves only static documents and `POST /welfare/v1/trials`. Its input has one `signal` and an optional boolean `outage`. All IDs are generated on the server. Every exercise is synthetic and held in memory only. The website uses no analytics script, remote fonts, model inference or persistent report endpoint. The optional `tools/card.py` utility uses Playwright and local Chrome to render a social preview.

The optional PDF build uses the checked-in OFL fonts. Install the `pdf` extra and run `python -m tools.print_spec` after rendering the HTML. Rerun `python -m tools.render` to update the manifest with the final PDF digest. The layout uses article-specific pagination for 0.1. Review the page breaks and hyperlinks after editorial changes. Verify the released bytes directly. The publication workflow signs only the reviewed tag. Future releases require updating the tag and subject list in the workflow and renderer.
