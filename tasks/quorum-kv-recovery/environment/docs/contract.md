# Observable service contract

The communication universe U has three or five distinct string node IDs.
The members argument lists U, not the current voters. Voting membership can change. Initially every key is absent. Nodes and clients are not Byzantine.
There is no shared cluster disk, reliable network, clock lease, or external
coordinator. All communication and persistence go through the interface below.

## Client operations

A request has exactly `request_id`, `op`, `key`, and the fields listed below.
Identifiers, keys and values are nonempty strings. JSON null means absence;
it is permitted as `cas.expected`, but stored values are strings.

| op | Additional fields | Successful business result |
| --- | --- | --- |
| get | none | `{"value": current_value_or_null}` |
| put | value | `{"old": previous_value_or_null}`; store value |
| cas | expected, value | `{"old": previous_value_or_null, "swapped": boolean}`; store value only if old equals expected |

Successful results must admit a single sequential execution consistent with
real-time precedence: an operation completed before another is invoked must
precede it. Overlapping operations may take either order. A successful reply
must reflect committed durable effects, never a speculative local write. Losing
a response does not prove the write failed. Pending operations may already have
taken effect; they may not create effects twice.

Every put/cas has a globally unique request_id. Retries of that write use the
same ID and identical arguments, possibly at another node, even after the
original result was received. Execute it at most once and return its original
business result on retries, including a failed CAS result. Preserve this across
leader changes and restart. Clients never reuse an ID for different arguments.
Each get invocation, including a retry, uses a fresh unique request_id. Reads
may go through the replicated log or any safe majority-based read mechanism.

Nodes may leave requests pending or emit a retry response during failures. Retry
does not promise that the write cannot commit. Minority partitions need not
complete operations. Once a majority remains up, connected, fairly ticked and
fairly delivered, continued retries must complete. Waiting for every member or
never replying is not a solution.

A call completes on its first delivered business response. Later duplicate
responses for that same call_id are ignored by the client. A different attempt
of a write has a new call_id and must still return the original logical write
result, including after later operations or configuration changes.

## Protocol component

Implement the standard-library function in `quorum/node.py`:

```python
step(node_id, members, durable, volatile, event)
# -> {"volatile": JSON_object, "effects": [effect, ...]}
```

`durable` is this node's last persisted JSON object (initially `{}`). `volatile`
is its previous returned in-memory object, initially `{}` and cleared on every
restart. Both are private to this node. Return all in-memory state in volatile;
module globals and files are not alternative protocol storage. The only state
available on restart is the last durable object.

Events:

- `{"type":"boot", "election_ticks":N, "heartbeat_ticks":H, "initial_voters":[...]}`: start/restart.
  The boot event also carries initial_voters, the same initial voting set on every
  boot. On a fresh disk initialize from it; preserve later persisted configurations
  on restart. N and H are positive integers, staggered across nodes. Keep the provided
  values in your state if using tick-based elections. They are logical time,
  not bounds on network delay or a license to serve lease reads.
- `{"type":"tick"}`: one logical timer step for this node.
- `{"type":"message", "source":ID, "body":JSON_object}`: delivered peer message.
  Bodies are opaque to the runtime; the protocol defines them.
- `{"type":"client", "call_id":ID, "request":REQUEST}`: one client attempt.
  call_id is unique per attempt and identifies where a reply goes. Retried
  writes retain request_id but receive a new call_id.

Effects, executed in the order you return them:

- `{"type":"persist", "state":JSON_object}` atomically replaces only this
  node's durable object. It completes synchronously. No partial/torn write.
- `{"type":"send", "target":MEMBER_ID, "body":JSON_object}` puts a message
  in the network queue. It may be delayed, duplicated, reordered or dropped.
- `{"type":"reply", "call_id":ID, "result":BUSINESS_RESULT}` queues a client
  business response. It too may be delayed or dropped.
- `{"type":"retry", "call_id":ID}` queues a non-business retry response.

The runtime can stop a node before any effect or between any two effects.
Unexecuted effects are discarded; emitted messages and replies may still arrive
after restart. The latest completed persist survives and volatile state is
lost. A handler is otherwise atomic with respect to its own incoming events.
This models protocol/storage ordering, not power loss, Byzantine faults or
arbitrary interpreter-instruction interruption. Message and disk objects are
JSON values, not shared Python references.

You may reply to a forwarded call if its call_id was carried in peer messages.
A handler cannot inspect other nodes' memory, disk, future events or the global
schedule. Do not access the filesystem, network, wall clock or subprocesses from
the protocol. The runtime supplies all protocol inputs. The verifier runs the
module in separate workers and maintains its own copies of the runtime.

## Evaluation boundaries

Safety is checked from actual client-observed invocation/response histories
and public results. It does not require a specific leader, message layout,
table, log representation, optimization or sequence of internal steps.
Liveness is checked only during stable, fair majority phases after injected
faults stop. The supplied client retries for up to 120 stable rounds. Each round
ticks every running node once, delivers a FIFO slice of up to 100 queued peer
messages, and delivers queued client responses. No new faults occur in these
completion phases. A handler must return within five seconds. These generous
bounds are also used for author-side correct implementations, before model
calibration. Fault phases may use different delivery orders, but the same
client safety requirements apply throughout.

Run `python -m quorum` for a small write/read/restart demo, or run the six public
unittests. The initial implementation is intentionally incorrect and some of
these checks fail until repaired.

Useful protocol background: [Raft paper, §5 and §8](https://raft.github.io/raft.pdf).
The task is a small fixed-membership service, not a full etcd implementation.


## Online voting reconfiguration

A management request has exactly request_id, op="reconfigure", and voters.
Voters is a list of 3 or 5 distinct IDs in U, in any order. A successful result
is {"voters": sorted_target_list}. This operation does not change KV values.
The target may equal the current voting set. Initial nonvoters can have empty
storage; removed nodes can rejoin with their previous disk.

All write and management IDs are globally unique. Retries keep the same ID and
arguments. Cache the original management result durably: retrying an older
completed change after later migrations must never reactivate the old set.
There is at most one new logical change outstanding: the next distinct change
is invoked only after the previous one's first business response is received.
Historical completed retries do not occupy this slot. KV operations may overlap
changes. Implementations may pause them during a transition but must eventually
finish them under the recovery conditions below.

A successful configuration response promises a durable transition. Thereafter
only a majority of that target set is needed for service, even if all other
endpoints stop. Do not require a majority of U. During a still-unanswered change,
recovery guarantees surviving majorities of BOTH the prior acknowledged set and
the requested target, mutually connected. This also covers a transition that
finished internally but lost its response. Retrying a historical acknowledged
change needs only the latest acknowledged configuration's majority.

Stable phases contain no new faults, fairly tick all surviving workers, deliver
peer messages by the documented FIFO rule, deliver client responses and continue
client retries across all surviving voters (possibly also other endpoints).
Safety applies throughout. Minority partitions may wait/retry.
The applicable quorum during a transition may involve old and new voter sets;
no particular internal protocol, number of stages or configuration schema is
required. Bootstrap data must not overwrite later durable configuration.
