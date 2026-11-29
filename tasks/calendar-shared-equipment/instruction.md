# Reconcile the office's daily room and equipment ledger

Recover the behavior of a legacy scheduler from the independent daily ledgers and closing reports in /app/history.json. Write a Python standard-library program at /app/availability.py. It reads one ledger from stdin and prints one JSON closing report. Develop and test your implementation at that path so the verifier can run your latest saved version.

Each day starts with two empty rooms (A and B), one shared video kit, and an empty waiting list. Replay operations in the order given. Each book, join, or move specifies an ID, a reference-clock start, duration, target room, and a Boolean kit requirement. A move requests the entire new reservation. A join also specifies a personal conflict flag. A conflict update sets a waiting requester's flag to the new value. A cancel names an ID. An unsuccessful operation leaves state unchanged.

Attendees have a role (required or optional), a signed offset (local minus reference time in minutes), local working windows [start,end], and local events [start,end,status]. Windows may overlap or touch. Status is busy, tentative, travel, or free. Each office has its own grid and pre/post buffers for blocking events. A confirmed booking blocks its room like a busy event. Infer the equipment timing, waiting-list and promotion policies from the archive. Hidden days use the same offices, policies, and operations in new combinations. There are no overnight intervals.

Report exactly three fields: confirmed (active IDs sorted lexicographically), waiting (pending IDs in queue order), and slots (each active ID mapped to [start,end] in reference-clock minutes).
