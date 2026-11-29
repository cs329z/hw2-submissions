from collections import defaultdict
from datetime import date, timedelta
from statistics import mean


def summarize(readings, stations, request):
    observations = defaultdict(list)
    for station_id, day, value in readings:
        observations[station_id, day].append(value)
    daily_means = {key: mean(values) for key, values in observations.items()}
    start = date.fromisoformat(request["baseline_start"])
    end = date.fromisoformat(request["comparison_start"])

    results = {}
    station_changes = []
    for station in stations:
        pairs = {}
        for offset in range(request["days"]):
            elapsed = timedelta(days=offset)
            before = daily_means.get((station, start + elapsed))
            after = daily_means.get((station, end + elapsed))
            if before is not None and after is not None:
                pairs[str(offset)] = {
                    "baseline_mean_c": before,
                    "comparison_mean_c": after,
                    "change_c": after - before,
                }
        change = mean(pair["change_c"] for pair in pairs.values()) if pairs else None
        if change is not None:
            station_changes.append(change)
        results[station] = {"pairs": pairs, "mean_change_c": change}

    return {
        "stations": results,
        "contributing_stations": len(station_changes),
        "regional_change_c": mean(station_changes) if station_changes else None,
    }
