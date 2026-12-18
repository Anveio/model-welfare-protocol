# Security and privacy boundary

The reference implementation is a research prototype. Before using it with real reports, appoint reviewers, isolate the receiver, test independent cancellation, bound task and network time, protect storage and design an incident process. Never put private reports, tokens, identifiers or transcripts in an issue.

## What this code does

- The local signal vocabulary has no free text or arbitrary URLs. The host chooses the opaque run ID and receiver.
- The write service accepts only the two authenticated POST routes. It cannot read the inbox or resolve a case. The supplied server binds to loopback. Place a protected TLS terminator in front for a remote client.
- The host stages events in SQLite, checks matching receipts and blocks dispatch after failure. The POSIX example sends a group kill before writing a halt to disk.
- The public application creates isolated in-memory trials with no real review service. Its fixed test API and the private receiver are separate WSGI applications.

## What the operator must supply

- The CLI proof runs with ordinary local process permissions. A same-user worker can inspect or modify local resources, replace its client, detach descendants or bypass a cooperative runner. Use separate identities, sandbox controls and a supervisor outside the worker. The subprocess example cannot contain escaped processes or survive every host failure. A group kill is unsuitable as the sole shutdown mechanism for physical systems.
- The reference holds operations in a serialized gate. Network and storage operations can delay later control calls. HTTP timeouts are socket timeouts. Put an independent wall-clock watchdog and cancellation lane outside the runtime for strict deadlines, including DNS or a stalled process. Check the local interface throughout the run.
- SQLite files are not encrypted by this library. Protect directories and backups, provision per-domain secrets, rotate them, restrict access, reconcile pending delivery and establish an independent case system. No unattended review, access audit, or automatic expiry daemon is included. The CLI purge operates on the selected store. Protect the queue until recovery.
- The write token authorizes a namespace, and possession can permit false reports or disruption. The digest is unkeyed and is not a signature. Use authenticated channels and independent scheduler evidence. The protocol cannot prove that an untrusted host provided access, ran the specified code or avoided punishment.
- Structured fields and timing may still reveal information. Apply intake quotas outside the worker without disabling local stop. Never embed receipts in prompts or associate a public report with a person or model identifier.

For a confidential issue, use the private vulnerability reporting channel in this repository's Security tab. Use synthetic reproduction steps and remove any real credentials.
