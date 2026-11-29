# Reconstruct one van's day from anonymized GPS reports

We run a fleet of 36 delivery vans out of three depots. For a privacy audit, our telematics export strips the device ID from every GPS report, so all vans' reports are mixed together.

A customer is disputing a delivery made on October 14, 2026, and we need the complete GPS trace for the van involved. All we know is that van's first report of the day: ping **`08f5461622`**, sent at 07:40 local time as it left the Harbor St depot.

The export is `/app/files/pings.csv`, with one row per report from every van that day, sorted by time. The columns are `ping_id`, `timestamp_utc`, `lat`, and `lon`.

From the vendor's documentation for our telematics units:

- Every unit in our fleet reports its position every 15 seconds, on its own fixed schedule. Report timestamps come from the unit's GPS clock and are accurate to within a fraction of a second.
- A unit also sends an extra report shortly after the vehicle turns at an intersection. These extra reports are off the 15-second schedule and don't change it. They count as reports from that van.
- Position error is typically a few metres, with occasional larger errors.
- Reports are sometimes lost, either one at a time or for a few minutes at once. When that happens, the unit's schedule continues and no report is sent for the missed slots.
- When the ignition is switched off, the unit stops reporting. When the ignition comes back on, the unit starts reporting again on a new schedule.

Find every report that this van sent on October 14 and write their IDs to `/app/van_trace.json`:

```json
{"ping_ids": ["08f5461622", "..."]}
```

The order doesn't matter. Your answer passes if at least 97% of the IDs you list come from this van (precision) and you list at least 97% of the reports this van sent (recall).
