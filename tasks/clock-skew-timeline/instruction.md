# Put the incident logs on one clock

We had a checkout incident on 2026-11-20 and need an exact timeline for the
post-mortem. The logs from the four services involved are in `/app/logs`:

- `gateway.log` from the API gateway
- `orders.jsonl` from the orders service
- `payments.log` from the payments service
- `inventory.log` from the inventory service

Each machine wrote timestamps with its own clock, and the clocks disagree, so
the logs cannot be merged as they are. Write `/app/timeline.csv` that gives the
true time of every line in every one of the four files.

What we know about the clocks:

- The gateway's clock is GPS-synced, so its timestamps are the true time.
- Every other machine's clock is off by some amount and runs slightly fast or
  slow, at a constant rate. The only exception is when a machine's own log
  says its clock was adjusted.
- The services talk to each other over the network, and the request ids in the
  logs connect each send to its receive. A message always arrives after it was
  sent. Plenty of messages in each direction get through in under 0.2 ms, but
  typical delays are a few milliseconds, they are not the same in both
  directions, and some messages are delayed by hundreds of milliseconds.

Output format: a CSV file with the header `service,line,timestamp` and one row
for every line of every log file. `service` is `gateway`, `orders`,
`payments` or `inventory`. `line` is the 1-based line number in that service's
file. `timestamp` is the true time of that line as an ISO 8601 timestamp with
microseconds and a UTC offset, for example `2026-11-20T14:03:07.123456Z`.

Every timestamp must be within 1 millisecond of the true time. You can use
Python 3.12 with numpy and scipy.
