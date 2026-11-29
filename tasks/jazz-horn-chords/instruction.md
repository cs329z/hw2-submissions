A 12-measure jazz horn-section score (`chart_01.jpg`, 4/4 time, with transposing horn parts labeled on the left margin and no printed chord symbols) is located in `/app/scores/` in an environment with headless Audiveris (`audiveris -batch -export`) installed. Write the concert-pitch rhythm-section chord progression at half-measure resolution (beats 1 and 3 of measures 1 through 12) to `/app/chords.json` so an accompanying jazz pianist can comp without clashing with the horns.

Format `/app/chords.json` as a JSON object mapping `"chart_01"` to an ordered list of 24 objects `{"measure": <1-12>, "beat": <1 or 3>, "chord": "<symbol>"}` (repeating the symbol on beat 3 when one harmony spans the full measure).

Follow standard jazz lead-sheet conventions:
- Reflect the functional chord quality and all harmonically voiced extensions (`9`, `11`, `13`, `6/9`), suspensions, and alterations (`b9`, `#9`, `#11` / `b5`, `#5` / `b13`, `alt`) present in the horn arrangement while ignoring brief melodic passing or enclosure notes (for example, distinguish `Cmaj9` vs. `Cmaj7` or `G13` vs. `G9` vs. `G7` according to which chord tensions are voiced).
- Standard jazz spelling variants and either root-position symbols or `/bass` inversions matching the lowest sounding horn note (such as `Dm7b5` or `Dm7b5/Ab`) are accepted.
