"""Generate project fixtures from known edit lists and known proxy distortions."""

import argparse
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
import random
import struct
import subprocess
from tempfile import TemporaryDirectory

TICK_MS = 50
SAMPLES = 400
DURATION_BOUNDS = (175, 225)
SEAM_GAP = 15
ALIAS = 1000
RATE_DENOMINATOR = 4
RATE_NUMERATORS = (3, 4, 5)
SPEED_CHANGES = tuple(range(56, 137, 8))


@dataclass(frozen=True)
class Profile:
    seed: int
    lengths: tuple[int, int, int]
    stride: int
    shifts: tuple[int, int, int]
    gains: tuple[int, int, int]
    image_options: tuple[tuple[bool, int], ...]
    audio_windows: tuple[int, int, int]
    speeds: tuple[tuple[int, int, int], ...]
    audio_bursts: tuple[tuple[int, int], ...]
    reuse_source: bool


@dataclass
class Project:
    metadata: dict
    recordings: dict
    preview_video: list
    preview_audio: list
    cuts: tuple
    placements: tuple

    def expected_clips(self):
        return [
            {"source": name, "in_ms": start * TICK_MS, "out_ms": end * TICK_MS}
            for name, start, end in self.cuts
        ]


PROFILES = {
    "public-example": Profile(7193, (191, 207, 198), 5, (-3, 3, 2),
                              (2, 2, 2), ((True, 13), (False, -14), (True, -3)),
                              (1, 2, 4), ((3, 5, 80), (5, 3, 112), (4, 5, 64)),
                              ((30, 70), (103, 122)), True),
    "reused-sources": Profile(8421, (197, 207, 201), 6, (4, -3, -1),
                              (-2, -2, 2), ((False, -11), (True, 21), (False, 5)),
                              (4, 1, 2), ((5, 4, 88), (3, 4, 64), (4, 3, 120)),
                              ((43, 86), (103, 132)), True),
    "offset-and-dropouts": Profile(10283, (206, 188, 203), 7, (-2, 4, 1),
                                   (1, -1, -1), ((True, 17), (False, -14), (True, 0)),
                                   (2, 4, 1), ((4, 3, 104), (5, 3, 72), (3, 5, 128)),
                                   ((35, 68), (87, 135)), False),
}


def time_map(length, speed):
    before, after, change = speed
    cursor = 0
    offsets = []
    for tick in range(length):
        offsets.append(cursor // RATE_DENOMINATOR)
        cursor += before if tick < change else after
    used = (cursor + RATE_DENOMINATOR - 1) // RATE_DENOMINATOR
    return offsets, used


def define(profile):
    rng = random.Random(profile.seed)
    names = [f"capture-{tag:04x}.mkv"
             for tag in rng.sample(range(1, 65536), 4 if profile.reuse_source else 5)]
    recordings = {
        name: ([rng.randrange(7) for _ in range(1830)],
               [rng.randrange(7) for _ in range(1830)])
        for name in names
    }

    # Randomize the relative locations of real ranges and competing ranges.
    slots = {name: rng.sample(range(24, 1530, 300), 6) for name in names}

    def reserve(name):
        return slots[name].pop() + rng.randrange(16)

    sources = (names[0], names[1], names[0] if profile.reuse_source else names[2])
    cuts = []
    for name, length, speed in zip(sources, profile.lengths, profile.speeds):
        start = reserve(name)
        _, consumed = time_map(length, speed)
        cuts.append((name, start, start + consumed))
    total = sum(profile.lengths)
    preview_video, preview_audio = [None] * total, [None] * total
    damage_rng = random.Random(profile.seed + 1357)
    timeline_start = 0
    placements = []
    for (name, start, end), length, speed, shift, gain, (flip, exposure), window in zip(
        cuts, profile.lengths, profile.speeds, profile.shifts,
        profile.gains, profile.image_options, profile.audio_windows,
    ):
        offsets, _ = time_map(length, speed)
        video, audio = recordings[name]
        pictures, sounds = video[start:end], audio[start:end]

        # The same short waveform motif occurs several times before the first dropout.
        sounds[:30] = sounds[:6] * 5
        audio[start:end] = sounds

        observed_pictures = [
            offset for offset in range(SEAM_GAP, length - SEAM_GAP)
            if (timeline_start + offset) % profile.stride == 0 and rng.random() >= 0.15
        ]
        observed_pictures.append(max(
            offset for offset in range(length - SEAM_GAP, length - 4)
            if (timeline_start + offset) % profile.stride == 0
        ))
        for offset in observed_pictures:
            mask_width = damage_rng.randint(2, 4)
            mask_height = damage_rng.randint(2, 3)
            mask_x = damage_rng.randrange(9 - mask_width)
            mask_y = damage_rng.randrange(7 - mask_height)
            preview_video[timeline_start + offset] = (
                pictures[offsets[offset]], flip, exposure, (mask_x, mask_y, mask_width, mask_height)
            )

        first, last = max(0, shift), min(length - 1, length - 1 + shift)
        observed_audio = [first, length - 10, last]
        observed_audio.extend(
            offset for offset in range(SEAM_GAP, length - SEAM_GAP)
            if first < offset < last
            and not any(left <= offset < right for left, right in profile.audio_bursts)
            and rng.random() >= 0.2
        )
        for offset in observed_audio:
            muted = damage_rng.randint(80, 225)
            mute_start = damage_rng.randrange(SAMPLES - muted + 1)
            preview_audio[timeline_start + offset] = (
                sounds[offsets[offset - shift]], gain, window, mute_start, muted
            )

        # Place exact single-stream matches both elsewhere in this recording and
        # in other recordings. A surviving cue near the end of the other stream
        # distinguishes each copy, while leaving the initial alignment ambiguous.
        earliest_cue = max(DURATION_BOUNDS[0] + 1, length - 22)
        picture_cues = [offset for offset in observed_pictures if offset >= earliest_cue]
        audio_cues = [offset - shift for offset in observed_audio
                      if earliest_cue <= offset < length - 4]
        assert picture_cues and audio_cues
        competing = [(name, start, speed)]
        for decoy, decoy_speed, change_picture, cues in (
            (name, speed, True, picture_cues),
            (name, speed, False, audio_cues),
            (names[-2], (4, 5, 88), True, picture_cues),
            (names[-1], (5, 4, 104), False, audio_cues),
        ):
            left = reserve(decoy)
            target_pictures, target_audio = recordings[decoy]
            decoy_offsets, decoy_consumed = time_map(length, decoy_speed)
            if decoy == name:
                target_pictures[left:left + decoy_consumed] = pictures
                target_audio[left:left + decoy_consumed] = sounds
            else:
                # The competing excerpts follow different playback clocks.
                # Both of these clocks visit each source tick at most once.
                # They can therefore imitate every preview tick before the
                # late discrepancy. Reflection and filtering also hide the
                # differences in their untransformed media.
                waveform_alias = (1 if window == 1 else 2) * ALIAS
                for original, imitation in zip(offsets, decoy_offsets):
                    target_pictures[left + imitation] = ALIAS + pictures[original]
                    target_audio[left + imitation] = waveform_alias + sounds[original]
            target = target_pictures if change_picture else target_audio
            for offset in sorted({decoy_offsets[cue] for cue in cues}):
                target[left + offset] += 100
            competing.append((decoy, left, decoy_speed))
        placements.append(tuple(competing))
        timeline_start += length

    low, high = DURATION_BOUNDS
    metadata = {
        "tick_ms": TICK_MS,
        "clip_count": len(cuts),
        "min_clip_ticks": low,
        "max_clip_ticks": high,
        "video_stride_ticks": profile.stride,
        "max_audio_shift_ticks": 4,
        "speed_numerators": list(RATE_NUMERATORS),
        "speed_denominator": RATE_DENOMINATOR,
        "speed_change_ticks": list(SPEED_CHANGES),
    }
    return Project(metadata, recordings, preview_video, preview_audio,
                   tuple(cuts), tuple(placements))


def reflect(pixels):
    return b"".join(pixels[i:i + 8][::-1] for i in range(0, len(pixels), 8))


@lru_cache(maxsize=None)
def thumbnail(symbol):
    alias, base = divmod(symbol, ALIAS)
    rng = random.Random(400_001 + base)
    picture = bytes(rng.randrange(35, 221) for _ in range(48))
    if alias:
        return bytes(pixel + 8 for pixel in reflect(picture))
    return picture


def proxy_picture(cue):
    if cue is None:
        return bytes(48)
    symbol, flip, exposure, (x, y, width, height) = cue
    picture = thumbnail(symbol)
    if flip:
        picture = reflect(picture)
    quantized = bytearray((value + exposure) // 16 * 16 + 8 for value in picture)
    for row in range(y, y + height):
        left = row * 8 + x
        quantized[left:left + width] = bytes(width)
    return bytes(quantized)


@lru_cache(maxsize=None)
def tone(symbol):
    alias, base = divmod(symbol, ALIAS)
    rng = random.Random(200_013 + base)
    samples = tuple(rng.randrange(-3200, 3201) for _ in range(SAMPLES))
    if alias == 1:
        return tuple(-sample for sample in samples)
    if alias == 2:
        return tuple(-sample + (320 if i % 2 == 0 else -320)
                     for i, sample in enumerate(samples))
    return samples


PCM_TICK = struct.Struct(f"<{SAMPLES}h")


def proxy_pcm(cue):
    if cue is None:
        return bytes(PCM_TICK.size)
    symbol, gain, window, mute_start, muted = cue
    samples = tone(symbol)
    pcm = []
    for i in range(0, SAMPLES, window):
        mean = sum(samples[i:i + window]) * gain // window
        level = min(4095, max(-4096, mean)) // 128 * 128 + 64
        pcm.extend([level] * window)
    pcm[mute_start:mute_start + muted] = [0] * muted
    return PCM_TICK.pack(*pcm)


def full_picture(symbol, texture_seed):
    values = thumbnail(symbol)
    rng = random.Random(texture_seed)
    frame = bytearray(32 * 24)
    for block_y in range(6):
        for block_x in range(8):
            base = values[block_y * 8 + block_x]
            deltas = [rng.randint(-20, 20) for _ in range(8)]
            offsets = deltas + [-delta for delta in deltas]
            rng.shuffle(offsets)
            for y in range(4):
                for x in range(4):
                    index = (block_y * 4 + y) * 32 + block_x * 4 + x
                    frame[index] = base + offsets[y * 4 + x]
    return frame


def encode(path, frames, audio, width, height, stride):
    with TemporaryDirectory(prefix="edit-synthetic-") as folder:
        work = Path(folder)
        (work / "video.gray").write_bytes(b"".join(frames))
        (work / "audio.pcm").write_bytes(audio)
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-y",
            "-f", "rawvideo", "-pixel_format", "gray", "-video_size", f"{width}x{height}",
            "-framerate", f"20/{stride}", "-i", str(work / "video.gray"),
            "-f", "s16le", "-ar", "8000", "-ac", "1", "-i", str(work / "audio.pcm"),
            "-c:v", "ffv1", "-threads", "1", "-pix_fmt", "gray", "-c:a", "pcm_s16le", str(path),
        ], check=True)


def render(project, directory):
    sources = directory / "recordings"
    sources.mkdir(parents=True, exist_ok=True)
    for i, (name, (video, audio)) in enumerate(project.recordings.items()):
        frames = [full_picture(symbol, (i + 100) * 10000 + j) for j, symbol in enumerate(video)]
        pcm = b"".join(PCM_TICK.pack(*tone(symbol)) for symbol in audio)
        encode(sources / name, frames, pcm, 32, 24, 1)
    stride = project.metadata["video_stride_ticks"]
    frames = [proxy_picture(cue) for cue in project.preview_video[::stride]]
    pcm = b"".join(proxy_pcm(cue) for cue in project.preview_audio)
    encode(directory / "preview.mkv", frames, pcm, 8, 6, stride)
    (directory / "video.json").write_text(json.dumps(project.metadata, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    render(define(PROFILES["public-example"]), args.directory)
