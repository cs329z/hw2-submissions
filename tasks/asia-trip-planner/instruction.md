I'm planning a trip around Asia over my winter break, flying out of and back to San Francisco (SFO). I want the cheapest possible set of flights that fits the plan below.

Flights can only be found through the flight search service at `http://flights:8000`. Its API documentation is at `http://flights:8000/docs`. The service sells three kinds of tickets: one-way, round-trip (including open-jaw), and multi-city. A ticket that combines several flights can be priced differently from buying those flights on separate tickets.

## Trip requirements

1. **Dates.** The first flight departs SFO on or after 2026-12-14 (SFO local time). The last flight arrives at SFO on or before 2027-01-09 (SFO local time).
2. **Cities.** Visit either 4 or 5 different cities in Asia. An airport counts as Asian if its `region` in `GET /airports` is `"Asia"`. You may stay in each city only once (see requirement 5 for passing through a city without staying).
3. **Must-visit.** I really want to go to Japan or South Korea, so at least one visited city must be Tokyo (`TYO`) or Seoul (`SEL`).
4. **Length of stay.** I don't like being rushed or getting bored when traveling, so stay between 3 and 6 nights (inclusive) in each visited city. The number of nights in a city is the local calendar date of the flight leaving it minus the local calendar date of the flight arriving in it. For example, arriving 2026-12-16 at 23:50 and leaving 2026-12-19 at 06:00 (both local time) is 3 nights.
5. **Connections.** You may change planes anywhere, inside or outside Asia. I hate waiting around in airports, so a stop of at most 6 hours is a **connection**, and any longer stop is a **stay**. Every stay must be in one of your visited cities, and the night count in requirement 4 applies only to stays. A connecting airport does not count as a visited city. I also can't stand long travel days, so getting from one place to the next (from SFO to the first city, between consecutive cities, and from the last city back to SFO) may take at most 3 flights, meaning at most 2 connections. You may connect through any airport, including a city you stay in before or after, except SFO: the trip touches SFO only at its first departure and its final arrival.
6. **Connection times.** All flight times include their UTC offset; compute layovers from the actual elapsed time, not the local clock times.
   - Between two flights on the **same** ticket: at least 60 minutes.
   - Between two flights on **different** tickets: at least 180 minutes.
7. **Tickets.** Use tickets exactly as the service offers them, each identified by its `offer_id`. You must fly every flight on every ticket you buy, in order. You may not book the same physical flight more than once (codeshares of one physical flight share the same `operated_by` flight).

The total cost of the trip is the sum of the prices of the tickets you use. You don't have to worry about hotels and other expenses.

## Output

Write `/app/itinerary.json` listing each ticket you would buy exactly once, in any order. The itinerary is reconstructed by ordering the tickets' constituent flights by departure time.

```json
{
  "offers": ["OF-1A2B3C4D", "OF-5E6F7A8B", "OF-9C0D1E2F"]
}
```

Your itinerary passes if it satisfies every requirement above and its total cost is within 1% of the cheapest itinerary that satisfies them.
