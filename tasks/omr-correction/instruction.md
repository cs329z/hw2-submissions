We're digitizing a small collection of printed sheet music, and the automatic transcriptions need proofreading before they go into our library.

Each folder `/app/scores/<name>/` (`waltz`, `barcarolle`) contains:

- `score.png`: a colour scan of one printed page with a single-staff piece. The page was not lying flat, so it is skewed and curls and darkens toward one edge.
- `homr_output.musicxml`: the transcription produced by the optical music recognition engine [homr](https://github.com/liebharc/homr). It is close, but it contains errors. Each `<note>` carries an `<!-- imgpos: x, y -->` comment, an approximate position in `score.png`.
- `homr_internals.json`: what homr's two internal stages saw while producing that transcription.
  - **Segmentation:** boxes for the blobs homr's segmentation network marked as noteheads, stems/rests, or clefs/key signatures/accidentals (one class; it does not say which accidental), plus homr's detected bar lines and staff lines.
  - **Decoder:** every symbol homr's transformer emitted for each system, in order, with its position and the decoder's top-3 choices and probabilities for rhythm, pitch and accidental.
  - This is homr's own evidence, so it shares homr's blind spots: blobs can be missed, split or merged, and homr is sometimes confidently wrong.

For every score, write the corrected transcription to `/app/scores/<name>/corrected.musicxml`. It must be a MusicXML `score-partwise` file with exactly one part and one `<measure>` per measure of the printed score, in order. A pickup (incomplete first measure) counts as its own measure.

Each score is graded on:

- **Clefs, key signatures and time signatures**, encoded in `<attributes>` as `<clef>` (`<sign>` + `<line>`), `<key><fifths>` and `<time>` (`<beats>` / `<beat-type>`). Write each where it takes effect: at the start, and again wherever the printed score changes it (each printed change is graded once). They stay in force until changed.
- **Measures**, compared as they would be printed. Each measure must have:
  - **Every note:** `<step>`, `<octave>`, its duration (`<duration>` relative to `<divisions>`), and `<alter>` giving the pitch that sounds after applying the key signature in force and any accidentals earlier in the same measure. A note is judged by the accidental this implies on the page under the key in force in your file, so a wrong key signature is only charged once, as a signature.
  - **Every rest:** its duration.

  Each notehead is one note, so tied notes are separate notes. Do not add chords, grace notes or extra voices; none of the melodies have any.
- **Other printed text** such as the title (not lyrics), in `<work><work-title>`, `<movement-title>`, `<credit><credit-words>` or a `<direction>`'s `<words>`. Case and punctuation are ignored.

Everything else is ignored, including lyrics (some scores have them printed; you do not need to transcribe them), key mode, beams, stems, `<type>`, slurs, ties, voices, layout and comments. Credit is partial: it counts the signatures and measures you correct and the text you add, and it deducts for anything homr had right and you broke.

Helper tools (run any with `--help`):

- `omr-detect` queries `homr_internals.json`: segmentation blobs by system, region or class, the decoder's choices and probabilities (`--decoder`, `--uncertain`), and staff lines (`--staves`).
- `omr-match` scores an image region against reference symbol templates (normalised cross-correlation) and ends with a verdict: a best match, or that the region is inconclusive or matches nothing well.
- `omr-notes` tabulates a MusicXML file measure by measure.
- `omr-view` renders image regions as text. `omr-view <score dir> --measure N` is the main way to read the music: it shows one of homr's measures straightened along the staff, with every row labelled by staff position and pitch (for the clef, before key signature and accidentals), and homr's reading of each symbol and its alternatives marked underneath. List several measures in one call (`--measure 3,4,5`): it shows as many as fit and tells you which are left for the next call.
- `omr-staff` measures staff lines in an image, and `omr-text` runs OCR on a region.
- `omr-check` adds up each measure of a MusicXML file against its time signature.

Your time is limited, so write a first `corrected.musicxml` for every score early (even just homr's file with the fixes you are sure of) and improve it as you go; only the files on disk when you stop are graded.

**Use the helper tools for all image work.** They are tuned for these scans and are the best way to read them: `omr-view` already straightens the staff, removes the scan grain and labels pitches, `omr-staff` already tracks the staff lines, and `omr-match` already searches positions and scales and tells you when its result is inconclusive. Writing your own image processing (thresholding, rendering, template matching, staff tracking) is slower and gives noisier answers than the tools, so keep your own scripts for reading and editing MusicXML. When a tool cannot settle a detail, decide from the picture and the music (beats per measure, the key, the rest of the score) rather than retrying with new crops. With two scores you should need on the order of 60 commands in total; work through the measures in order rather than revisiting them many times.

A workable order: run `omr-check` on homr's file and `omr-detect --decoder --uncertain 0.8` to see where homr's arithmetic or confidence is off, look through each score measure by measure with `omr-view --measure`, then zoom in only where something looks wrong. homr is often confidently wrong, so a measure that adds up and has no uncertain symbols can still be wrong; the triage only tells you where to look first. Batch your looks: one call that shows several measures or regions is much faster than many small ones. Output beyond 10,000 characters per command is cut off (only its start and end are shown), so `omr-view` stops before that limit and tells you what is left; looping over it in the shell does not get around the limit.

If you do need your own analysis, `import omrlib` (see `/opt/omr-tools/omrlib.py`) loads images the same cleaned way the tools see them.
