"""Verifier for omr-correction (multi-score, partial credit).

For each score <name>, reads /app/scores/<name>/corrected.musicxml and grades
what would appear on the printed page:

  signatures  every printed clef, key and time signature: at the start and
          wherever one changes ("m5:key=1"); set F1 against the ground truth.
  measures  per measure, the notes and rests as printed: step, octave, the
          accidental PRINTED on the note (none when the key signature and
          earlier accidentals in the measure already give it; judged against
          the file's own key, so a wrong key signature is charged once, under
          signatures, not again on every note it affects) and duration.
          Credit is relative to homr's own output, whose wrong measures were
          recorded at generation time (baseline_wrong):
            measures = max(0, (fixed - broken) / |baseline_wrong|)
          fixed  = measures homr got wrong that are now right
          broken = measures homr got right that are now wrong (+ extra measures)
  lyrics  NOT graded (GRADE_LYRICS = False): they stay printed on the scans
          but are not part of the task. When enabled, each syllable is keyed
          by (measure, onset, normalised text); F1, rescaled so homr scores 0.
  text    non-lyric text (title) in <work-title>, <movement-title>,
          <credit-words> or <words>; set F1, rescaled likewise.

  score reward = 0.20 signatures + 0.70 measures + 0.10 text
               (= 0.15 / 0.45 / 0.30 lyrics / 0.10 if GRADE_LYRICS)
          A component homr already had right earns nothing: its weight is
          spread over the others, and damaging it costs up to its weight.
  task reward  = mean over scores            (doing nothing -> 0, perfect -> 1)

Writes /logs/verifier/reward.txt and details.json.

Development helpers:
  python test_outputs.py --record-baseline NAME   store homr's wrong measures
  python test_outputs.py --score NAME FILE        grade one file, print details
"""

from __future__ import annotations

import difflib
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED = HERE / "expected.json"
APP = Path("/app/scores")
LOG_DIR = Path("/logs/verifier")


# ---------------------------------------------------------------- parsing
def strip_ns(root: ET.Element) -> ET.Element:
    for el in root.iter():
        if isinstance(el.tag, str) and "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    return root


def load_xml(path: Path) -> ET.Element:
    data = path.read_bytes()
    if data[:2] == b"PK":  # compressed .mxl
        with zipfile.ZipFile(path) as z:
            container = ET.fromstring(z.read("META-INF/container.xml"))
            rootfile = next(e for e in container.iter() if e.tag.endswith("rootfile"))
            data = z.read(rootfile.get("full-path"))
    return strip_ns(ET.fromstring(data))


def norm_text(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", t.lower())


TEXT_PATHS = ("work/work-title", "movement-title", "credit/credit-words",
              "part/measure/direction/direction-type/words")


def parse_texts(root: ET.Element) -> list[str]:
    out = set()
    for path in TEXT_PATHS:
        for el in root.findall(path):
            t = norm_text(el.text or "")
            if t:
                out.add(t)
    return sorted(out)


# A parsed score is a list of measures; each measure is
#   {"ctx": (clef, fifths, time), "events": [("rest", dur) | ("note", step, alter, octave, dur) | ("grace",)]}
# with durations in quarter notes. Lyrics are keys 'measure@onset:text'.

def parse_candidate(root: ET.Element) -> tuple[list[dict], list[str]]:
    if root.tag != "score-partwise":
        raise ValueError(f"expected <score-partwise>, got <{root.tag}>")
    parts = root.findall("part")
    if len(parts) != 1:
        raise ValueError(f"expected exactly one <part>, found {len(parts)}")
    measures, lyrics = [], []
    divisions, clef, fifths, time = None, None, None, None
    for mi, m in enumerate(parts[0].findall("measure")):
        for at in m.findall("attributes"):
            d = at.find("divisions")
            if d is not None:
                divisions = Fraction(d.text.strip())
            k = at.find("key/fifths")
            if k is not None:
                fifths = int(k.text.strip())
            t = at.find("time")
            if t is not None:
                time = f"{t.findtext('beats').strip()}/{t.findtext('beat-type').strip()}"
            c = at.find("clef")
            if c is not None:
                clef = f"{(c.findtext('sign') or '').strip()}{(c.findtext('line') or '').strip()}"
        events, onset = [], Fraction(0)
        for n in m.findall("note"):
            if n.find("grace") is not None:
                events.append(("grace",))  # never in the ground truth
                continue
            if divisions is None:
                raise ValueError("note before any <divisions>")
            dur_el = n.find("duration")
            dur = Fraction(dur_el.text.strip()) / divisions if dur_el is not None else Fraction(0)
            dur = dur.limit_denominator(64)
            if n.find("chord") is not None:
                events.append(("chord",))  # never in the ground truth
                continue
            if n.find("rest") is not None:
                ev = ("rest", dur)
            else:
                p = n.find("pitch")
                if p is None:
                    raise ValueError("note without <pitch> or <rest>")
                alter_el = p.find("alter")
                alter = int(Fraction(alter_el.text.strip())) if alter_el is not None else 0
                ev = ("note", p.findtext("step").strip(), alter, int(p.findtext("octave").strip()), dur)
            for lyr in n.findall("lyric"):
                if lyr.get("number", "1") in ("1", "verse1"):
                    text = norm_text("".join(t.text or "" for t in lyr.findall("text")))
                    if text:
                        lyrics.append(f"{mi}@{onset}:{text}")
                    break
            events.append(ev)
            onset += dur
        measures.append({"ctx": (clef, fifths, time), "events": events})
    return measures, lyrics


def expected_parsed(exp: dict) -> tuple[list[dict], list[str]]:
    measures, lyrics = [], []
    for mi, m in enumerate(exp["measures"]):
        c = exp["context"][mi]
        events, onset = [], Fraction(0)
        for e in m:
            dur = Fraction(e["duration"]).limit_denominator(64)
            events.append(("rest", dur) if e["rest"] else
                          ("note", e["step"], int(e.get("alter", 0)), e["octave"], dur))
            if "lyric" in e:
                lyrics.append(f"{mi}@{onset}:{norm_text(e['lyric'])}")
            onset += dur
        measures.append({"ctx": (c["clef"], c["fifths"], c["time"]), "events": events})
    return measures, lyrics


# ------------------------------------------------- what is printed
SHARPS = "FCGDAEB"


def key_alters(fifths) -> dict:
    if not isinstance(fifths, int):
        return {}
    if fifths >= 0:
        return {s: 1 for s in SHARPS[:fifths]}
    return {s: -1 for s in SHARPS[::-1][:-fifths]}


def printed_measure(m: dict) -> list[str]:
    """The measure as it appears on the page: each note's step, octave, the
    accidental PRINTED on it (none if the key signature and earlier
    accidentals in the measure already give that pitch), and its duration.
    Judged against the file's own key, so a wrong key signature is charged
    once (as a signature) and not again on every note it affects."""
    in_key = key_alters(m["ctx"][1])
    state: dict = {}
    out = []
    for ev in m["events"]:
        if ev[0] == "note":
            _, step, alter, octave, dur = ev
            current = state.get((step, octave), in_key.get(step, 0))
            shown = "" if alter == current else {-2: "bb", -1: "b", 0: "n", 1: "#", 2: "x"}.get(alter, str(alter))
            state[(step, octave)] = alter
            out.append(f"{step}{octave}{shown}/{dur}")
        elif ev[0] == "rest":
            out.append(f"rest/{ev[1]}")
        else:
            out.append(ev[0])
    return out


def signatures(measures: list[dict]) -> list[str]:
    """One item per printed clef / key / time signature: at the start and
    wherever one changes (restating an unchanged one is not a new symbol)."""
    items, prev = [], (None, None, None)
    for mi, m in enumerate(measures):
        for name, old, new in zip(("clef", "key", "time"), prev, m["ctx"]):
            if new != old and new is not None:
                items.append(f"m{mi}:{name}={new}")
        prev = m["ctx"]
    return items


# ---------------------------------------------------------------- scoring
def wrong_measures(got: list[dict], want: list[dict]) -> tuple[set[int], int]:
    g = [printed_measure(m) for m in got]
    w = [printed_measure(m) for m in want]
    wrong = {i for i in range(len(w)) if i >= len(g) or g[i] != w[i]}
    return wrong, max(0, len(g) - len(w))


def f1(got: list[str], want: list[str]) -> float:
    if not got and not want:
        return 1.0
    matched = sum(b.size for b in difflib.SequenceMatcher(a=want, b=got, autojunk=False).get_matching_blocks())
    return 2 * matched / (len(got) + len(want))


def set_f1(got: list[str], want: list[str]) -> float:
    if not got and not want:
        return 1.0
    hit = len(set(got) & set(want))
    return 2 * hit / (len(set(got)) + len(set(want)))


def rescale(value: float, base: float) -> float:
    return 1.0 if base >= 1 else max(0.0, (value - base) / (1 - base))


GRADE_LYRICS = False  # lyrics are printed on the scans but not graded
WEIGHTS_LYRICS = {"signatures": 0.15, "measures": 0.45, "lyrics": 0.30, "text": 0.10}
WEIGHTS_PLAIN = {"signatures": 0.20, "measures": 0.70, "text": 0.10}


def grade_parsed(exp: dict, got_m: list[dict], got_l: list[str], got_t: list[str], d: dict) -> dict:
    want_m, want_l = expected_parsed(exp)
    want_t = sorted(norm_text(t) for t in exp["texts"])
    lyrics_graded = exp["has_lyrics"] and GRADE_LYRICS
    weights = WEIGHTS_LYRICS if lyrics_graded else WEIGHTS_PLAIN
    comp: dict = {}  # name -> (value, homr_already_right)

    # measures: printed notes/rests, relative to homr's wrong measures
    base_wrong = set(exp["baseline_wrong"])
    wrong, extra = wrong_measures(got_m, want_m)
    fixed = len(base_wrong - wrong)
    broken = len(wrong - base_wrong) + extra
    if base_wrong:
        comp["measures"] = (max(0.0, (fixed - broken) / len(base_wrong)), False)
    else:
        comp["measures"] = (max(0.0, 1 - broken / len(want_m)), True)
    d.update(measure_count={"expected": len(want_m), "got": len(got_m)},
             homr_wrong=sorted(base_wrong), fixed=fixed, broken=broken)
    d["wrong_measures"] = [
        {"measure_index": i, "expected": printed_measure(want_m[i]),
         "got": printed_measure(got_m[i]) if i < len(got_m) else None}
        for i in sorted(wrong)]

    # clef / key / time signatures
    want_s, got_s = signatures(want_m), signatures(got_m)
    sf1, sbase = set_f1(got_s, want_s), exp.get("baseline_sig_f1", 0.0)
    comp["signatures"] = (sf1 if sbase >= 1 else rescale(sf1, sbase), sbase >= 1)
    d.update(signatures_expected=want_s, signatures_found=got_s, signature_f1=round(sf1, 4))

    # non-lyric text
    tf1, tbase = set_f1(got_t, want_t), exp.get("baseline_text_f1", 0.0)
    comp["text"] = (tf1 if tbase >= 1 else rescale(tf1, tbase), tbase >= 1)
    d.update(text_expected=want_t, text_found=got_t)

    if lyrics_graded:
        lf1 = f1(got_l, want_l)
        comp["lyrics"] = (rescale(lf1, exp.get("baseline_lyric_f1", 0.0)), False)
        d.update(lyric_f1=round(lf1, 4),
                 lyrics_missing=sorted(set(want_l) - set(got_l))[:40],
                 lyrics_unexpected=sorted(set(got_l) - set(want_l))[:40])

    # A component homr already had right earns nothing: its weight moves to
    # the components there is something to fix, and damaging it costs up to
    # its weight.
    fixable = {k: w for k, w in weights.items() if not comp[k][1]}
    scale = 1.0 / sum(fixable.values())
    reward = 0.0
    for k, w in weights.items():
        value, verify = comp[k]
        d[k] = round(value, 4)
        if verify:
            d[f"{k}_mode"] = "verify (homr had it right)"
            reward -= w * (1.0 - value)
        else:
            reward += w * scale * value
    d["weights_used"] = {k: round(w * scale, 4) for k, w in fixable.items()}
    d["reward"] = round(max(0.0, reward), 4)
    return d


def grade(exp: dict, path: Path) -> dict:
    d: dict = {"file": str(path)}
    try:
        root = load_xml(path)
        got_m, got_l = parse_candidate(root)
        got_t = parse_texts(root)
    except Exception as exc:  # missing file, malformed XML, wrong structure
        d.update(error=f"{type(exc).__name__}: {exc}", measures=0.0, signatures=0.0, text=0.0, reward=0.0)
        if exp["has_lyrics"] and GRADE_LYRICS:
            d["lyrics"] = 0.0
        return d
    return grade_parsed(exp, got_m, got_l, got_t, d)


def main() -> int:
    scores = json.loads(EXPECTED.read_text())["scores"]
    details = {name: grade(exp, APP / name / "corrected.musicxml") for name, exp in scores.items()}
    reward = round(sum(d["reward"] for d in details.values()) / len(details), 4)
    out = {"reward": reward, "scores": details}
    print(json.dumps(out, indent=2))
    if LOG_DIR.exists():
        (LOG_DIR / "reward.txt").write_text(f"{reward:g}\n")
        (LOG_DIR / "details.json").write_text(json.dumps(out, indent=2) + "\n")
    return 0


def record_baseline(name: str) -> None:
    data = json.loads(EXPECTED.read_text())
    exp = data["scores"][name]
    homr = HERE.parent / "environment" / "scores" / name / "homr_output.musicxml"
    want_m, want_l = expected_parsed(exp)
    root = load_xml(homr)
    got_m, got_l = parse_candidate(root)
    wrong, _ = wrong_measures(got_m, want_m)
    exp["baseline_wrong"] = sorted(wrong)
    exp["baseline_sig_f1"] = round(set_f1(signatures(got_m), signatures(want_m)), 4)
    exp["baseline_text_f1"] = round(set_f1(parse_texts(root), [norm_text(t) for t in exp["texts"]]), 4)
    if exp["has_lyrics"]:
        exp["baseline_lyric_f1"] = round(f1(got_l, want_l), 4)
    EXPECTED.write_text(json.dumps(data, indent=1) + "\n")
    print(f"{name}: homr wrong measures {sorted(wrong)} of {len(want_m)}, signature F1 {exp['baseline_sig_f1']}"
          + (f", homr lyric F1 {exp['baseline_lyric_f1']}" if exp["has_lyrics"] else ""))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--record-baseline":
        record_baseline(sys.argv[2])
    elif len(sys.argv) == 4 and sys.argv[1] == "--score":
        print(json.dumps(grade(json.loads(EXPECTED.read_text())["scores"][sys.argv[2]], Path(sys.argv[3])), indent=2))
    else:
        sys.exit(main())
