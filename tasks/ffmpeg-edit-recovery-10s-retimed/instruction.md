# Recover the edit list for three clips

I lost the edit list for a video made from three clips. I still have the
original recordings and a damaged preview of the finished video. A clip may
change playback speed. Recover the source filename and exact start and end
times for each clip, in playback order.

## Project files

- `recordings/*.mkv` contains the original recordings from which the clips
  were taken.
- `preview.mkv` contains the three clips edited together, with degraded
  picture and sound.
- `video.json` contains the timing and sampling settings for the project.

Use the recordings and preview to infer each clip's source, cut points, and
actual speed settings.

## Submission

Save your complete solution in **`/app/recover.py`** before submitting. The
verifier runs this file on other projects with the same file layout and rules.
Your script must take a project directory and an output JSON path as
arguments, then recover that project's three clips from the supplied files.

To test the solution, run your script on the public project in `/app/example`.

```sh
python3 /app/recover.py /app/example recovered.json
```

Write a JSON object with a `clips` array containing three entries in playback order.
Each entry has the form `{"source": "capture-0a10.mkv", "in_ms": 350, "out_ms": 9950}`.
Use source basenames and integer millisecond positions, with inclusive starts
and exclusive ends. The verifier checks all names and positions exactly.

## Timing

In each source recording, audio and video start together at tick 0.
Use the full audio duration, including silence, to find the length of the
preview.

The preview plays three clips back to back. Each clip comes from one
continuous range in a source recording. A recording can be used more than
once and may contain repeated footage. Each clip lasts between
`min_clip_ticks` and `max_clip_ticks` on the **preview** timeline, including
both limits.

Each clip can play at a constant speed or change speed once. It plays at
speed `a/q` before tick `c` and at `b/q` from tick `c` onward. Both numerators
come from `speed_numerators`, and `q = speed_denominator`. Choose `c` from
`speed_change_ticks`, measured from the start of the clip. If `a = b`, speed
is constant and the choice of `c` has no effect.

Let `t` be the number of ticks since the clip started playing, `s` the
start tick in the source, and `L` the clip's duration in preview ticks.
Use this mapping to find the corresponding source tick and the exclusive
end of the source range. The division operator `//` rounds down.

```text
travel(t) = a * min(t, c) + b * max(0, t - c)
source_tick(t) = s + travel(t) // q
source_end = s + (travel(L) + q - 1) // q
```

Before applying the changes below, take both the frame and all audio samples
from `source_tick(t)`. Together, the two streams determine a unique edit
list.

## Preview transformations

### Video

When decoding, extract the exact stored video frames in their original presentation
order, without resampling, duplicating, or dropping frames. Do not enforce a constant
frame rate. Number the decoded frames from zero.
Source frame `k` is at source tick `k`. Preview frame `k` is at tick
`k * video_stride_ticks` on the assembled timeline.
The sampling interval can differ between projects.

1. Turn each selected source frame into an 8×6 thumbnail. Each pixel is the
   mean of a 4×4 block, rounded down.
2. Optionally flip the thumbnail left to right, then add an integer
   brightness offset from −24 to 24 to every pixel. The flip and offset
   stay the same throughout a clip.
3. Each resulting pixel value `v` is in `[0, 255]`. Replace it with
   `16 * (v // 16) + 8`. In the preview, a zero pixel or an all-black frame
   indicates missing data.

### Audio

After retiming, each clip uses a fixed group size `g` (1, 2, or 4 samples)
and a fixed gain `m` (±1, ±2, or ±3).

1. Split each tick into groups of `g` samples, beginning with the first
   sample of that tick.
2. Multiply each group's sum by `m`, divide by `g`, and round down. Clamp
   the result to `[-4096, 4095]` and call it `v`. Replace every sample in
   the group with `128 * (v // 128) + 64`.
3. Shift the audio within the clip by up to `max_audio_shift_ticks` whole
   ticks in either direction. A positive shift delays it. Discard samples
   that move outside the clip and fill any gaps with zeros. Some other
   samples and whole ticks are also erased to zero.
