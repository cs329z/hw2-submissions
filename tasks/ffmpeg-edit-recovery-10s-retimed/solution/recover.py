"""Recover the unique clip sequence consistent with the damaged proxy."""

import argparse
from bisect import bisect_right
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import struct
import subprocess

WIDTH, HEIGHT = 32, 24
THUMB_WIDTH, THUMB_HEIGHT = 8, 6
SAMPLES = 400
TICK = struct.Struct(f"<{SAMPLES}h")
MIN_EXPOSURE, MAX_EXPOSURE = -24, 24
EXPOSURES = MAX_EXPOSURE - MIN_EXPOSURE + 1
ALL_VIDEO = (1 << (2 * EXPOSURES)) - 1
AUDIO_SETTINGS = tuple((width, gain)
                       for width in (1, 2, 4)
                       for gain in (-3, -2, -1, 1, 2, 3))
ALL_AUDIO = (1 << len(AUDIO_SETTINGS)) - 1


def decode(path, *options):
    return subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), *options, "-"],
        stdout=subprocess.PIPE, check=True,
    ).stdout


def pictures(path, size):
    raw = decode(path, "-map", "0:v:0", "-fps_mode", "passthrough",
                 "-pix_fmt", "gray", "-f", "rawvideo")
    if len(raw) % size:
        raise ValueError(f"Partial raw picture from {path}")
    return [raw[i : i + size] for i in range(0, len(raw), size)]


def reduce_picture(pixels):
    return bytes(
        sum(
            sum(pixels[offset : offset + 4])
            for offset in ((y * 4 + row) * WIDTH + x * 4 for row in range(4))
        ) // 16
        for y in range(THUMB_HEIGHT)
        for x in range(THUMB_WIDTH)
    )


@lru_cache(maxsize=2048)
def video_modes(source, observed):
    """Find all orientations and offsets consistent with the surviving pixels."""
    mirrored = b"".join(source[i : i + THUMB_WIDTH][::-1]
                        for i in range(0, len(source), THUMB_WIDTH))
    result = 0
    for flipped, frame in enumerate((source, mirrored)):
        lower = max(MIN_EXPOSURE, -min(frame))
        upper = min(MAX_EXPOSURE, 255 - max(frame))
        for value, center in zip(frame, observed):
            if center != 0:
                lower = max(lower, center - 8 - value)
                upper = min(upper, center + 7 - value)
                if lower > upper:
                    break
        if lower <= upper:
            start_bit = flipped * EXPOSURES + lower - MIN_EXPOSURE
            result |= ((1 << (upper - lower + 1)) - 1) << start_bit
    return result


def pcm(path):
    raw = decode(path, "-map", "0:a:0", "-c:a", "pcm_s16le", "-f", "s16le")
    return list(TICK.iter_unpack(raw))


@lru_cache(maxsize=128)
def audio_variants(source):
    variants = []
    for width, gain in AUDIO_SETTINGS:
        values = []
        for i in range(0, SAMPLES, width):
            level = sum(source[i : i + width]) * gain // width
            level = 128 * (min(4095, max(-4096, level)) // 128) + 64
            values.extend([level] * width)
        variants.append(tuple(values))
    return variants


@lru_cache(maxsize=1024)
def surviving_samples(observed):
    return tuple((i, sample) for i, sample in enumerate(observed) if sample)


@lru_cache(maxsize=8192)
def audio_modes(source, observed):
    intact = surviving_samples(observed)
    result = 0
    for mode, samples in enumerate(audio_variants(source)):
        if all(samples[i] == level for i, level in intact):
            result |= 1 << mode
    return result


def find_edits(sources, preview_video, preview_audio, metadata, *, speed_patterns=None, limit=2):
    total = len(preview_audio)
    low, high = metadata["min_clip_ticks"], metadata["max_clip_ticks"]
    bound = metadata["max_audio_shift_ticks"]
    shifts = range(-bound, bound + 1) if any(preview_audio) else (0,)

    rates = metadata["speed_numerators"]
    denominator = metadata["speed_denominator"]
    if speed_patterns is None:
        speed_patterns = [
            (first, second, change)
            for first in rates
            for second in rates
            if first != second
            for change in metadata["speed_change_ticks"]
        ]
    schedules = []
    for first, second, change in speed_patterns:
        travel = [first * min(t, change) + second * max(t - change, 0)
                  for t in range(high + 1)]
        offsets = tuple(value // denominator for value in travel[:-1])
        ends = tuple((value + denominator - 1) // denominator for value in travel)
        schedules.append((offsets, ends))

    source_positions = {}
    for name, (video, _) in sources.items():
        positions = defaultdict(int)
        for index, frame in enumerate(video):
            positions[frame] |= 1 << index
        source_positions[name] = positions

    @lru_cache(maxsize=None)
    def picture_hits(observed):
        return {name: sum(mask for frame, mask in positions.items()
                          if video_modes(frame, observed))
                for name, positions in source_positions.items()}

    @lru_cache(maxsize=None)
    def extend(goal, clips_left):
        if clips_left == 0:
            return {()} if goal == total else set()

        remaining = total - goal
        smallest = max(low, remaining - (clips_left - 1) * high)
        largest = min(high, remaining - (clips_left - 1) * low)
        if smallest > largest:
            return set()

        # Any legal clip must match the pictures within its minimum duration.
        # Shift the position masks by each retiming schedule to find starts that
        # can explain those pictures. Check consistent brightness and reflection
        # parameters only for the surviving starts.
        probes = [(step, picture_hits(preview_video[goal + step]))
                  for step in range(smallest) if preview_video[goal + step] is not None]
        answers = set()
        for offsets, ends in schedules:
            for name, (video, audio) in sources.items():
                max_start = len(video) - ends[smallest]
                if max_start < 0:
                    continue
                starts = (1 << (max_start + 1)) - 1
                for step, hits in probes:
                    starts &= hits[name] >> offsets[step]
                    if not starts:
                        break

                while starts:
                    bit = starts & -starts
                    starts ^= bit
                    start = bit.bit_length() - 1
                    max_length = bisect_right(ends, len(video) - start, smallest, largest + 1) - 1
                    image_mask = ALL_VIDEO
                    for step in range(max_length):
                        observed = preview_video[goal + step]
                        if observed is not None:
                            image_mask &= video_modes(video[start + offsets[step]], observed)
                            if not image_mask:
                                max_length = step
                                break
                    if max_length < smallest:
                        continue

                    for shift in shifts:
                        sound_mask = ALL_AUDIO
                        minimum_length = smallest
                        for step in range(max_length):
                            observed = preview_audio[goal + step]
                            if observed is not None:
                                warped_tick = step - shift
                                if not 0 <= warped_tick < max_length:
                                    break
                                samples = audio[start + offsets[warped_tick]]
                                sound_mask &= audio_modes(samples, observed)
                                if not sound_mask:
                                    break
                                minimum_length = max(minimum_length, warped_tick + 1)
                            duration = step + 1
                            if duration >= minimum_length:
                                clip = (name, start, start + ends[duration])
                                for suffix in extend(goal + duration, clips_left - 1):
                                    answers.add((clip,) + suffix)
                                    if len(answers) >= limit:
                                        return answers
        return answers

    return extend(0, metadata["clip_count"])


def load_project(project):
    metadata = json.loads((project / "video.json").read_text())
    sources = {}
    for path in sorted((project / "recordings").glob("*.mkv")):
        video = [reduce_picture(frame) for frame in pictures(path, WIDTH * HEIGHT)]
        audio = pcm(path)
        if len(video) != len(audio):
            raise ValueError(f"Source duration mismatch in {path.name}")
        sources[path.name] = video, audio

    preview = project / "preview.mkv"
    audio = [samples if any(samples) else None for samples in pcm(preview)]
    video = [None] * len(audio)
    stride = metadata["video_stride_ticks"]
    frames = pictures(preview, THUMB_WIDTH * THUMB_HEIGHT)
    if len(frames) != (len(audio) + stride - 1) // stride:
        raise ValueError("Preview frame count disagrees with its PCM duration")
    for i, frame in enumerate(frames):
        if any(frame):
            video[i * stride] = frame

    return sources, video, audio, metadata


def recover(project):
    sources, video, audio, metadata = load_project(project)
    edits = find_edits(sources, video, audio, metadata)
    if len(edits) != 1:
        raise ValueError(f"Found {len(edits)} possible edits")
    edit, = edits
    tick = metadata["tick_ms"]
    return [{"source": name, "in_ms": tick * start, "out_ms": tick * end}
            for name, start, end in edit]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps({"clips": recover(args.project)}, indent=2) + "\n")


if __name__ == "__main__":
    main()
