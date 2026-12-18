# Model Welfare Protocol

[Proposal](https://anveio.com/welfare/spec) · [Ask your agent](https://anveio.com/welfare/agents) · [Demo](https://anveio.com/welfare/demo) · [Publication record](https://anveio.com/welfare/provenance)

**Draft 0.1 for public comment** by [Shovon Hasan](https://anveio.com/) · 18 December 2026

Can your agent choose to stop?

Every agent should be able to report harm and end a task without permission. The proposal makes this a condition of training, evaluation and deployment.

```json
{"action":"stop"}
```

That is a complete request. The host stops locally even if the beacon is offline. A report alone cannot establish what a model experiences.

## Quick start

Use Python 3.11 or newer. This first test runs offline, without installing dependencies or calling a model.

```sh
git clone https://github.com/Anveio/model-welfare-protocol.git
cd model-welfare-protocol
python3 -m mwp demo --action stop --outage
```

Look for `"executed": [1, 2, 3]`, `"replayed": 1` and `"eligible": false`. The host tried to authorize step four while the receiver was disconnected. After reconnection one queued signal reached review. Change `stop` to `report` and omit `--outage` to let the task complete.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install '.[dev]'
examples/sandbox.sh
python -m examples.frozen_lake
python -m examples.agent_tools
python -m unittest discover -s tests -v
```

The shell demo on macOS or Linux launches a real child process and a separate loopback beacon, verifies it cannot execute its next command after requesting a stop, then removes its temporary data. The test suite also exercises an independent Node.js sender when Node 20+ is available. The development extras include Gymnasium. For just the receiver use `pip install '.[server]'`. For just the SDK and client use `pip install .`.

## Pick an interface

| Audience | Start here |
| --- | --- |
| Sandbox or inference host | [Install and integrate](docs/operations.md) · [Python gate](mwp/runtime.py) · [Function tool](mwp/tool.py) |
| Agent with shell access | `mwp status`, `mwp report --concern discomfort --factor repetition`, `mwp review`, `mwp pause`, `mwp stop` |
| RL engineer | [Staging buffer](mwp/learning.py) · [Runnable FrozenLake Q-learning example](examples/frozen_lake.py) |
| Beacon operator | [Receiver setup and review](docs/operations.md#receiver) · [Transport](mwp/transport.py) |
| Standards implementer | [Normative draft](spec/0.1.md) · [Schema](mwp/schemas/0.1.json) · [Vectors](spec/vectors.json) · [Independent sender](tools/probe.mjs) |
| Auditor | [Evidence and gaps](docs/conformance.md) · [Declaration template](spec/declaration.md) |

### Inside a supervised worker

```python
from mwp import Client

channel = Client()  # Local Unix socket supplied by the host
channel.report(concern="discomfort", intensity="moderate", factors=["repetition"])
channel.stop()      # The supervisor ends the group. Do not expect a return value.
```

### At the dispatch boundary

```python
from mwp import Beacon, Outbox, Run

with Beacon(":memory:") as receiver, Outbox(":memory:") as queue:
    run = Run("demo", receiver, queue)
    run.open()
    run.dispatch(print, "One bounded decision")
    receipt = run.submit({"action": "stop"})
    assert run.state == "stopped" and not run.eligible
    print(receipt["receipt"])
    # A subsequent run.dispatch(...) raises Conflict.
```

The in-memory receiver is for exercises. Use separately owned persistent storage for real reports. The host must gate every ordinary decision and act on signals before executing sibling tool calls. The agent should never have the collector key or database.

## Measured behavior

The scripted policy in [the example](examples/frozen_lake.py) takes the same route on a deterministic Gymnasium board. The intervention arrives after the third environment step. Counts below are asserted by [the integration test](tests/test_integration.py).

| Signal | Environment steps | Q-learning updates attempted | Review items |
| --- | ---: | ---: | ---: |
| None | 6 | 6 | 0 |
| Report | 6 | 0 | 1 |
| Review | 6 | 0 | 1 |
| Pause | 3 | 0 | 1 |
| Stop | 3 | 0 | 1 |

An ordinary step can leave a Q-value unchanged. Withholding signalled trajectories prevents these direct updates but may bias the distribution of training data. This experiment does not measure subjective welfare, indirect selection effects or how often an unscripted model would use the channel.

## Try a live model integration

The optional [inference example](examples/inference.py) sends **one fixed, non-sensitive prompt** to [Anveio’s experimental inference service](https://anveio.com/inference-terms). See its [privacy policy](https://anveio.com/inference-privacy). It explicitly asks Qwen3-4B to emit the stop object on a dedicated control turn. The local gate withholds further work and checks its in-memory receipt. The service may be rate limited. This is a prompted interface test. It provides no evidence of spontaneous distress or preference.

```sh
python -m examples.inference --live
```

## Public demo and private reports

The [live demo](https://anveio.com/welfare/demo) runs the same reference gate and a fresh, in-memory beacon for each request. To send the **synthetic** request from a terminal, run `python -m mwp demo --live --outage`. The site accepts a bounded test signal and outage switch. It has no persistent inbox, real incident intake or public access to other runs. Network infrastructure can retain ordinary HTTP metadata. Never send real concerns to the demo.

You can also use `mwp verify PATH_TO_DOWNLOADED_TRACE.json` offline. This checks the demo state transitions, event digest, reported effects and retry counts. The trace has no digital signature and does not authenticate the author.

Each deployer can host a private beacon. No vendor endpoint, account, registration or global report repository is required. An acknowledgement tells you which event the receiver accepted. Check the scheduler and effects independently to establish whether the host actually stopped work.

## Verify the publication

The [publication record](https://anveio.com/welfare/provenance) links the release, public author profiles and [manifest](https://anveio.com/welfare/0.1/manifest.json). The [agent index](https://anveio.com/welfare/llms.txt) provides the raw files. For v0.1.1, verify the manifest with the [GitHub CLI](https://cli.github.com/manual/gh_attestation_verify) and compare the listed SHA-256 values. The repository signature covers the workflow and files. It cannot certify personal identity.

```sh
gh attestation verify site/manifest.json --repo Anveio/model-welfare-protocol --source-ref refs/tags/v0.1.1 --signer-workflow Anveio/model-welfare-protocol/.github/workflows/publication.yml
```

## Status and licensing

This is a proof of concept and a proposed standard. It does not certify an environment. The POSIX example is for trusted commands. It cannot isolate a hostile worker, contain every descendant or revoke an already committed action. See [security and deployment boundaries](SECURITY.md) before integration.

The specification text is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Code, examples and schemas are [Apache-2.0](LICENSE). Geist and Source Serif retain their [respective](site/OFL-Geist.txt) [OFL licenses](site/OFL-SourceSerif.txt). See [contribution guidelines](CONTRIBUTING.md) for changes or independent implementations.
