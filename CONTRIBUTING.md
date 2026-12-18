# Proposing a change

The working draft welcomes experimental evidence, ethical critiques, independent implementations and corrections. Do not include real agent reports, identifying information or private transcripts.

1. Open an issue describing who is affected, a concrete failure and the proposed requirement. Mark the affected role and conformance row.
2. Include the smallest synthetic example that distinguishes current and proposed behavior. Address the local control path, privacy, abuse, training incentives, failure behavior and migration.
3. For wire changes, update the schema generator, examples, vectors, clients and receiver. Give incompatible revisions a new wire version. Never make old readers silently accept weaker controls.
4. Rebuild with `python -m tools.schema` and `python -m tools.render`. Run the tests and examples in the README. An independent implementation should include its own protocol traces and version.
5. Document objections and responses in public before merging a substantive requirement. No model provider, sandbox vendor or receiver is required for adoption.

A proposed 1.0 needs two independently developed implementations, reproducible interoperability evidence, privacy review and an adversarial assessment of training incentives. Until then label implementations by draft revision and role.

By contributing you agree to the applicable project license for the material you contribute. Specification text is CC BY 4.0. Code, schemas and tests are Apache-2.0. Report security issues as described in [SECURITY.md](SECURITY.md).
