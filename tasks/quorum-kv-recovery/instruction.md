# Implement the replicated key-value service

Implement `/app/quorum/node.py` so the service remains linearizable and durable
across message loss, duplication, reordering, network partitions and node
restarts. A surviving majority must resume serving clients after faults stop.

Read `/app/docs/contract.md` for the complete API and fault model. The supplied
runtime routes messages and maintains each node's separate persistent storage;
your protocol decides when to persist, send and reply. The starting module is
a runnable local-only key-value service: it does not replicate state or perform
leader election and does not satisfy the distributed contract. You may replace
it entirely and choose any protocol that satisfies the public behavior.

Use `python -m unittest discover -s tests_public -v` for the public checks, or
run individual tests while debugging. Standard-library Python is sufficient.
The verifier uses its own runtime and new schedules, comparing observed client
histories against an independent sequential specification. Implement the protocol
module; changes to the public runtime or tests do not change that specification.

Also implement online voting reconfiguration and historical management-request
deduplication as specified in the contract. The members parameter is the fixed
communication universe; boot.initial_voters is the initial voting set. After a
successful change, the new voting majority must serve independently.
