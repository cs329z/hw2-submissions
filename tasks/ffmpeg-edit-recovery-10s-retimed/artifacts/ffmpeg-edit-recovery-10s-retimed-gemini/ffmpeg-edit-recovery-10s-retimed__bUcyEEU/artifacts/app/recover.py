"""Recover the edit decision list for a project directory."""

import argparse
import json
import os
import struct
import subprocess
from pathlib import Path


def check_match_interval(prev_f, src_f, min_off, max_off):
    """Check if preview frame matches source frame for some brightness offset in [min_off, max_off]."""
    for p, u in zip(prev_f, src_f):
        if p == 0:
            continue
        b = (p - 8) // 16
        lo = 16 * b - u
        hi = 16 * b + 15 - u
        if lo > min_off:
            min_off = lo
        if hi < max_off:
            max_off = hi
        if min_off > max_off:
            return None
    return (min_off, max_off)


def recover(project):
    project = Path(project)
    video_json = json.loads((project / "video.json").read_text())

    tick_ms = video_json["tick_ms"]
    min_clip_ticks = video_json["min_clip_ticks"]
    max_clip_ticks = video_json["max_clip_ticks"]
    stride = video_json["video_stride_ticks"]
    max_audio_shift = video_json.get("max_audio_shift_ticks", 4)
    speed_nums = video_json["speed_numerators"]
    q = video_json["speed_denominator"]
    speed_change_ticks = video_json["speed_change_ticks"]

    # 1. Inspect sample rate and decode preview
    preview_path = str(project / "preview.mkv")
    sr_str = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=sample_rate",
        "-of", "default=noprint_wrappers=1:nokey=1",
        preview_path
    ]).decode().strip()
    sr = int(sr_str)
    samples_per_tick = (sr * tick_ms) // 1000

    prev_a_raw = subprocess.check_output([
        "ffmpeg", "-loglevel", "error", "-i", preview_path,
        "-f", "s16le", "-ac", "1", "-ar", str(sr), "-"
    ])
    prev_audio = struct.unpack(f"<{len(prev_a_raw)//2}h", prev_a_raw)
    t_total = len(prev_audio) // samples_per_tick

    prev_v_raw = subprocess.check_output([
        "ffmpeg", "-loglevel", "error", "-i", preview_path,
        "-f", "rawvideo", "-pix_fmt", "gray", "-"
    ])
    prev_frames = [prev_v_raw[i * 48 : (i + 1) * 48] for i in range(len(prev_v_raw) // 48)]

    # 2. Decode source recordings
    sources = {}
    recordings_dir = project / "recordings"
    rec_paths = sorted(recordings_dir.glob("*.mkv"))

    for rp in rec_paths:
        name = rp.name
        # Video resolution
        wh_str = subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height",
            "-of", "csv=s=x:p=0",
            str(rp)
        ]).decode().strip()
        width, height = map(int, wh_str.split("x"))
        frame_size = width * height

        v_raw = subprocess.check_output([
            "ffmpeg", "-loglevel", "error", "-i", str(rp),
            "-f", "rawvideo", "-pix_fmt", "gray", "-"
        ])
        num_frames = len(v_raw) // frame_size
        thumbs = []
        thumbs_flip = []
        for k in range(num_frames):
            f = v_raw[k * frame_size : (k + 1) * frame_size]
            th = bytearray(48)
            th_f = bytearray(48)
            for r in range(6):
                r_off = r * 4 * width
                for c in range(8):
                    c_off = c * 4
                    s_val = 0
                    for dr in range(4):
                        row = r_off + dr * width + c_off
                        s_val += f[row] + f[row + 1] + f[row + 2] + f[row + 3]
                    val = s_val // 16
                    th[r * 8 + c] = val
                    th_f[r * 8 + (7 - c)] = val
            thumbs.append(bytes(th))
            thumbs_flip.append(bytes(th_f))

        a_raw = subprocess.check_output([
            "ffmpeg", "-loglevel", "error", "-i", str(rp),
            "-f", "s16le", "-ac", "1", "-ar", str(sr), "-"
        ])
        src_aud = struct.unpack(f"<{len(a_raw)//2}h", a_raw)

        sources[name] = {
            "thumbs": thumbs,
            "thumbs_flip": thumbs_flip,
            "audio": src_aud,
            "num_frames": num_frames
        }

    # All unique speed curves
    speed_curves = []
    for a in speed_nums:
        for b in speed_nums:
            if a == b:
                speed_curves.append((a, b, speed_change_ticks[0]))
            else:
                for c in speed_change_ticks:
                    speed_curves.append((a, b, c))

    def find_audio_params(source_name, s, a, b, c, t_start, t_end, max_dur):
        src_a = sources[source_name]["audio"]
        s_pts = samples_per_tick
        best_params = []

        total_nz = 0
        for tick in range(t_start, t_end):
            p_base = tick * s_pts
            for i in range(s_pts):
                if prev_audio[p_base + i] != 0:
                    total_nz += 1
        if total_nz == 0:
            return [(0, 1, 1, 0)]

        for d in range(-max_audio_shift, max_audio_shift + 1):
            for g in (1, 2, 4):
                for m in (-3, -2, -1, 1, 2, 3):
                    mismatch = False
                    matches = 0
                    for tick in range(t_start, t_end):
                        t = tick - t_start
                        src_t = t - d
                        p_base = tick * s_pts
                        has_nz = any(prev_audio[p_base + i] != 0 for i in range(s_pts))
                        if not has_nz:
                            continue
                        if src_t < 0 or src_t >= max_dur:
                            mismatch = True
                            break
                        travel = a * min(src_t, c) + b * max(0, src_t - c)
                        src_tick = s + travel // q
                        s_base = src_tick * s_pts
                        if s_base + s_pts > len(src_a):
                            mismatch = True
                            break

                        for grp in range(s_pts // g):
                            p_off = p_base + grp * g
                            s_off = s_base + grp * g
                            if not any(prev_audio[p_off + i] != 0 for i in range(g)):
                                continue
                            tot = sum(src_a[s_off : s_off + g])
                            val = (tot * m) // g
                            clamped = max(-4096, min(4095, val))
                            quant = 128 * (clamped // 128) + 64
                            for i in range(g):
                                val_p = prev_audio[p_off + i]
                                if val_p != 0:
                                    if val_p != quant:
                                        mismatch = True
                                        break
                                    matches += 1
                            if mismatch:
                                break
                        if mismatch:
                            break
                    if not mismatch and matches >= 10:
                        best_params.append((d, g, m, matches))
        return best_params

    def find_candidates(t_start, min_dur, max_dur):
        t_guaranteed_end = min(t_total, t_start + min_dur)
        test_frames = []
        for k in range(len(prev_frames)):
            t_k = k * stride
            if t_start <= t_k < t_guaranteed_end:
                if not all(x == 0 for x in prev_frames[k]):
                    test_frames.append((k, t_k))

        min_c = min(speed_change_ticks)
        early_frames = [tf for tf in test_frames if tf[1] - t_start < min_c]

        candidates = []
        if len(early_frames) >= 2:
            early_cands = []
            for name, src_data in sources.items():
                for flipped, th_list in ((False, src_data["thumbs"]), (True, src_data["thumbs_flip"])):
                    n_frames = len(th_list)
                    for a in speed_nums:
                        for s in range(n_frames):
                            min_off, max_off = -24, 24
                            valid = True
                            for k, t_k in early_frames:
                                t = t_k - t_start
                                src_k = s + (a * t) // q
                                if src_k >= n_frames:
                                    valid = False
                                    break
                                res = check_match_interval(prev_frames[k], th_list[src_k], min_off, max_off)
                                if res is None:
                                    valid = False
                                    break
                                min_off, max_off = res
                            if valid:
                                early_cands.append((name, flipped, a, s, (min_off, max_off)))
            for name, flipped, a, s, (min_off, max_off) in early_cands:
                th_list = sources[name]["thumbs_flip"] if flipped else sources[name]["thumbs"]
                n_frames = len(th_list)
                for b in speed_nums:
                    c_list = speed_change_ticks if b != a else [speed_change_ticks[0]]
                    for c in c_list:
                        cur_min, cur_max = min_off, max_off
                        valid = True
                        for k, t_k in test_frames:
                            t = t_k - t_start
                            travel = a * min(t, c) + b * max(0, t - c)
                            src_k = s + travel // q
                            if src_k >= n_frames:
                                valid = False
                                break
                            res = check_match_interval(prev_frames[k], th_list[src_k], cur_min, cur_max)
                            if res is None:
                                valid = False
                                break
                            cur_min, cur_max = res
                        if valid:
                            candidates.append((name, s, a, b, c, flipped, (cur_min, cur_max)))
        else:
            filter_frames = test_frames[:3]
            for a, b, c in speed_curves:
                for name, src_data in sources.items():
                    for flipped, th_list in ((False, src_data["thumbs"]), (True, src_data["thumbs_flip"])):
                        n_frames = len(th_list)
                        for s in range(n_frames):
                            min_off, max_off = -24, 24
                            valid = True
                            for k, t_k in filter_frames:
                                t = t_k - t_start
                                travel = a * min(t, c) + b * max(0, t - c)
                                src_k = s + travel // q
                                if src_k >= n_frames:
                                    valid = False
                                    break
                                res = check_match_interval(prev_frames[k], th_list[src_k], min_off, max_off)
                                if res is None:
                                    valid = False
                                    break
                                min_off, max_off = res
                            if valid:
                                for k, t_k in test_frames[3:]:
                                    t = t_k - t_start
                                    travel = a * min(t, c) + b * max(0, t - c)
                                    src_k = s + travel // q
                                    if src_k >= n_frames:
                                        valid = False
                                        break
                                    res = check_match_interval(prev_frames[k], th_list[src_k], min_off, max_off)
                                    if res is None:
                                        valid = False
                                        break
                                    min_off, max_off = res
                                if valid:
                                    candidates.append((name, s, a, b, c, flipped, (min_off, max_off)))

        verified = []
        for name, s, a, b, c, flipped, (min_off, max_off) in candidates:
            aud_params = find_audio_params(name, s, a, b, c, t_start, t_guaranteed_end, max_dur)
            for d, g, m, _ in aud_params:
                verified.append({
                    "name": name, "s": s, "a": a, "b": b, "c": c,
                    "flipped": flipped, "offset_range": (min_off, max_off),
                    "d": d, "g": g, "m": m
                })
        return verified

    def check_clip_at_t(cand, t_start, tick):
        t = tick - t_start
        had_data = False

        if tick % stride == 0:
            k = tick // stride
            if k < len(prev_frames) and not all(x == 0 for x in prev_frames[k]):
                had_data = True
                travel = cand["a"] * min(t, cand["c"]) + cand["b"] * max(0, t - cand["c"])
                src_k = cand["s"] + travel // q
                th_list = sources[cand["name"]]["thumbs_flip"] if cand["flipped"] else sources[cand["name"]]["thumbs"]
                if src_k >= len(th_list):
                    return (False, True)
                min_off, max_off = cand["offset_range"]
                res = check_match_interval(prev_frames[k], th_list[src_k], min_off, max_off)
                if res is None:
                    return (False, True)

        s_pts = samples_per_tick
        p_base = tick * s_pts
        if any(prev_audio[p_base + i] != 0 for i in range(s_pts)):
            had_data = True
            src_t = t - cand["d"]
            if src_t < 0:
                return (False, True)
            travel = cand["a"] * min(src_t, cand["c"]) + cand["b"] * max(0, src_t - cand["c"])
            src_tick = cand["s"] + travel // q
            s_base = src_tick * s_pts
            src_a = sources[cand["name"]]["audio"]
            if s_base + s_pts > len(src_a):
                return (False, True)
            g = cand["g"]
            m = cand["m"]
            for grp in range(s_pts // g):
                p_off = p_base + grp * g
                s_off = s_base + grp * g
                if not any(prev_audio[p_off + i] != 0 for i in range(g)):
                    continue
                tot = sum(src_a[s_off : s_off + g])
                val = (tot * m) // g
                clamped = max(-4096, min(4095, val))
                quant = 128 * (clamped // 128) + 64
                for i in range(g):
                    val_p = prev_audio[p_off + i]
                    if val_p != 0 and val_p != quant:
                        return (False, True)

        return (True, had_data)

    cands_0 = find_candidates(0, min_clip_ticks, max_clip_ticks)
    for c0 in cands_0:
        last_match_tick = min_clip_ticks - 1
        first_mismatch_tick = max_clip_ticks + 1
        for tick in range(min_clip_ticks, max_clip_ticks + 1):
            ok, had_data = check_clip_at_t(c0, 0, tick)
            if not ok:
                first_mismatch_tick = tick
                break
            if had_data:
                last_match_tick = tick

        allowed_l0 = list(range(
            max(min_clip_ticks, last_match_tick + 1),
            min(max_clip_ticks, first_mismatch_tick) + 1
        ))

        for l0 in allowed_l0:
            t1 = l0
            cands_1 = find_candidates(t1, min_clip_ticks, max_clip_ticks)
            for c1 in cands_1:
                last_match_tick_1 = t1 + min_clip_ticks - 1
                first_mismatch_tick_1 = t1 + max_clip_ticks + 1
                for tick in range(t1 + min_clip_ticks, min(t_total, t1 + max_clip_ticks + 1)):
                    ok, had_data = check_clip_at_t(c1, t1, tick)
                    if not ok:
                        first_mismatch_tick_1 = tick
                        break
                    if had_data:
                        last_match_tick_1 = tick

                allowed_t2 = []
                for t2 in range(
                    max(t1 + min_clip_ticks, last_match_tick_1 + 1),
                    min(t1 + max_clip_ticks, first_mismatch_tick_1) + 1
                ):
                    l2 = t_total - t2
                    if min_clip_ticks <= l2 <= max_clip_ticks:
                        allowed_t2.append(t2)

                for t2 in allowed_t2:
                    l1 = t2 - t1
                    l2 = t_total - t2
                    cands_2 = find_candidates(t2, min_clip_ticks, max_clip_ticks)
                    for c2 in cands_2:
                        valid_c2 = True
                        for tick in range(t2 + min_clip_ticks, t_total):
                            ok, had_data = check_clip_at_t(c2, t2, tick)
                            if not ok:
                                valid_c2 = False
                                break
                        if valid_c2:
                            res = [
                                (c0, 0, l0),
                                (c1, t1, l1),
                                (c2, t2, l2)
                            ]
                            clips_out = []
                            for cand, t_s, l in res:
                                tr = cand["a"] * min(l, cand["c"]) + cand["b"] * max(0, l - cand["c"])
                                src_end = cand["s"] + (tr + q - 1) // q
                                in_ms = cand["s"] * tick_ms
                                out_ms = src_end * tick_ms
                                clips_out.append({
                                    "source": cand["name"],
                                    "in_ms": in_ms,
                                    "out_ms": out_ms
                                })
                            return clips_out

    raise RuntimeError("Failed to recover clips")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps({"clips": recover(args.project)}, indent=2) + "\n")


if __name__ == "__main__":
    main()
