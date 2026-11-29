"""Single source of truth for the two scores (both original compositions).

For each score this writes, into an output directory:
  <name>.ly                 LilyPond source used to render the image
and, into the task:
  tests/expected.json       ground truth for every score (+ homr baselines, added by generate.sh)
  solution/reference/<name>.musicxml   the oracle's reference transcription

Note tuples: (pitch, quarter_length, marks, lyric)
  pitch   "rest" or step + accidental + octave, spelled as SOUNDING
          (key signature applied), e.g. "Ab4", "F#3", "Dn5" (n = natural, alter 0)
  marks   any of "(" ")" slur (creates a melisma), "\\(" "\\)" phrasing slur,
          "~" tie to the next note
  lyric   syllable under this note; a trailing "-" means the word continues;
          None = no syllable (melisma or tie continuation)
"""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent

R = "rest"
T3 = 1 / 3  # triplet eighth (in quarter notes)

SCORES = {
    "waltz": {
        "title": "Waltz in A-flat",
        "clef": "treble",
        "staff_size": 22,
        "line_width_mm": 120,
        "segments": [
            {"key": ("aes", "major", -4), "time": (3, 4), "measures": [
                [("Ab4", 1, "\\(", "Turn"), ("C5", 1, "", "a-"), ("Eb5", 1, "", "round")],
                [("Eb5", .75, "", "danc-"), ("Db5", .25, "", "ing"), ("C5", 1, "", "in"), ("Bb4", 1, "\\)", "the")],
                [("Ab4", .5, "\\(", "gold-"), ("Bb4", .5, "", "en"), ("C5", .5, "", "eve-"), ("Dn5", .5, "", "ning"), ("Eb5", .5, "", "of"), ("Dn5", .5, "", "the")],
                [("Eb5", 3, "~", "year")],
                [("Eb5", .5, "\\)", None), (R, .5, "", None), ("F5", 1, "\\(", "sing"), ("Eb5", 1, "", "now")],
                [("Db5", .25, "(", "oh"), ("C5", .25, "", None), ("Bb4", .25, "", None), ("Ab4", .25, ")", None), ("G4", 1, "", "the"), ("F4", 1, "\\)", "stars")],
                [("Eb4", .5, "\\(", "come"), ("Db4", .5, "", "out"), ("C4", 1, "", "to"), ("Eb4", 1, "", "play")],
                [("Ab4", 3, "\\)", "now")],
            ]},
        ],
    },
    "barcarolle": {
        "title": "Barcarolle",
        "clef": "bass",
        "staff_size": 22,
        "line_width_mm": 120,
        "partial": .5,
        "segments": [
            {"key": ("g", "minor", -2), "time": (6, 8), "measures": [
                [("D3", .5, "", None)],
                [("G3", 1.5, "(", None), ("Bb3", .5, "", None), ("A3", .5, "", None), ("G3", .5, ")", None)],
                [("F#3", 1, "(", None), ("G3", .5, "", None), ("A3", 1.5, ")", None)],
                [("Bb3", .5, "(", None), ("C4", .5, "", None), ("D4", .5, "", None), ("Eb4", 1, ")", None), (R, .5, "", None)],
                [("D4", 1.5, "", None), (R, 1.5, "", None)],
            ]},
            {"key": ("g", "major", 1), "time": (6, 8), "double_bar": True, "measures": [
                [("B3", .5, "(", None), ("C4", .5, "", None), ("D4", .5, "", None), ("G3", 1.5, ")", None)],
                [("E3", 1, "(", None), ("F#3", .5, "", None), ("G3", .5, "", None), ("A3", .5, "", None), ("B3", .5, ")", None)],
                [("C4", 1.5, "(", None), ("Fn3", .5, "", None), ("E3", .5, "", None), ("D3", .5, ")", None)],
                [("G3", 1.5, "", None), (R, 1, "", None)],
            ]},
        ],
    },
}

LY_DUR = {T3: "8", .25: "16", .5: "8", .75: "8.", 1: "4", 1.5: "4.", 2: "2", 3: "2."}
XML_TYPE = {T3: ("eighth", 0), .25: ("16th", 0), .5: ("eighth", 0), .75: ("eighth", 1), 1: ("quarter", 0),
            1.5: ("quarter", 1), 2: ("half", 0), 3: ("half", 1)}
ALTER = {"": 0, "#": 1, "b": -1, "n": 0}
LY_ACC = {"": "", "#": "is", "b": "es", "n": ""}
DIVISIONS = 12  # divisible by 3 (triplets) and 4 (16ths)


def parse(p: str) -> tuple[str, int, int, str]:
    step, acc, octave = p[0], p[1:-1], int(p[-1])
    return step, ALTER[acc], octave, acc


def ly_pitch(p: str) -> str:
    step, _, octave, acc = parse(p)
    marks = octave - 3
    return step.lower() + LY_ACC[acc] + ("'" * marks if marks > 0 else "," * -marks)


def measures_of(score: dict) -> list[tuple[dict, list]]:
    return [(seg, m) for seg in score["segments"] for m in seg["measures"]]


def check(name: str, score: dict) -> None:
    ms = measures_of(score)
    for i, (seg, m) in enumerate(ms):
        beats = Fraction(seg["time"][0] * 4, seg["time"][1])
        got = sum(Fraction(d).limit_denominator(16) for _, d, _, _ in m)
        if i == 0 and "partial" in score:
            assert got == Fraction(score["partial"]), (name, i, got)
        elif i == len(ms) - 1 and "partial" in score:
            assert got == beats - Fraction(score["partial"]), (name, i, got)
        else:
            assert got == beats, (name, i, got)


# Symbol classes for the colour-tagged render (red channel); green/blue carry
# a per-symbol counter so every symbol is one exact colour (see detections.py).
TAGS = {
    "notehead_filled": 10, "notehead_hollow": 20, "notehead_whole": 25,
    "accidental_sharp": 30, "accidental_flat": 35, "accidental_natural": 40,
    "key_flat": 50, "key_sharp": 55, "key_natural": 60, "timesig": 70,
    "clef_G": 80, "clef_F": 85,
    "rest_half": 105, "rest_quarter": 90, "rest_eighth": 95, "rest_16th": 100, "rest_whole": 110,
    "flag_8th": 120, "flag_16th": 125, "dot": 130, "stem": 140, "beam": 145, "ledger": 150,
    "barline_single": 160, "barline_double": 165, "barline_final": 170,
    "tuplet_number": 180, "slur": 190, "phrasing_slur": 195, "tie": 200,
    "lyric": 210, "lyric_hyphen": 215, "lyric_extender": 220,
    "title": 230, "bar_number": 235, "staff": 245,
}

TAG_LAYOUT = r"""
#(define tag-counter 0)
#(define (tag-colour code)
   (set! tag-counter (+ tag-counter 1))
   (rgb-color (/ code 255) (/ (quotient tag-counter 256) 255) (/ (remainder tag-counter 256) 255)))
#(define (tag code) (lambda (grob) (tag-colour code)))
#(define (by-log alist) (lambda (grob) (tag-colour (or (assv-ref alist (ly:grob-property grob 'duration-log)) 1))))
#(define (acc-tag grob)
   (let ((a (ly:grob-property grob 'alteration)))
     (tag-colour (cond ((> a 0) TAG_accidental_sharp) ((< a 0) TAG_accidental_flat) (else TAG_accidental_natural)))))
#(define (key-tag grob)
   (let ((al (ly:grob-property grob 'alteration-alist)))
     (tag-colour (if (and (pair? al) (< (cdar al) 0)) TAG_key_flat TAG_key_sharp))))
#(define (clef-tag grob)
   (tag-colour (if (string-prefix? "clefs.F" (ly:grob-property grob 'glyph-name)) TAG_clef_F TAG_clef_G)))
#(define (flag-tag grob)
   (tag-colour (if (string-suffix? "4" (ly:grob-property grob 'glyph-name)) TAG_flag_16th TAG_flag_8th)))
#(define (bar-tag grob)
   (let ((g (ly:grob-property grob 'glyph-name)))
     (tag-colour (cond ((equal? g "||") TAG_barline_double) ((equal? g "|.") TAG_barline_final) (else TAG_barline_single)))))
\layout {
  \context { \Score
    \override NoteHead.color = #(by-log `((0 . ,TAG_notehead_whole) (1 . ,TAG_notehead_hollow) (2 . ,TAG_notehead_filled) (3 . ,TAG_notehead_filled) (4 . ,TAG_notehead_filled)))
    \override Rest.color = #(by-log `((0 . ,TAG_rest_whole) (1 . ,TAG_rest_half) (2 . ,TAG_rest_quarter) (3 . ,TAG_rest_eighth) (4 . ,TAG_rest_16th)))
    \override Accidental.color = #acc-tag
    \override AccidentalCautionary.color = #acc-tag
    \override KeySignature.color = #key-tag
    \override KeyCancellation.color = #(tag TAG_key_natural)
    \override TimeSignature.color = #(tag TAG_timesig)
    \override Clef.color = #clef-tag
    \override Flag.color = #flag-tag
    \override Dots.color = #(tag TAG_dot)
    \override Stem.color = #(tag TAG_stem)
    \override Beam.color = #(tag TAG_beam)
    \override LedgerLineSpanner.color = #(tag TAG_ledger)
    \override BarLine.color = #bar-tag
    \override TupletNumber.color = #(tag TAG_tuplet_number)
    \override Slur.color = #(tag TAG_slur)
    \override PhrasingSlur.color = #(tag TAG_phrasing_slur)
    \override Tie.color = #(tag TAG_tie)
    \override LyricText.color = #(tag TAG_lyric)
    \override LyricHyphen.color = #(tag TAG_lyric_hyphen)
    \override LyricExtender.color = #(tag TAG_lyric_extender)
    \override BarNumber.color = #(tag TAG_bar_number)
    \override StaffSymbol.color = #(tag TAG_staff)
  }
}
"""


def lilypond(score: dict, tagged: bool = False) -> str:
    notes, lyrics = [], []
    for si, seg in enumerate(score["segments"]):
        tonic, mode, _ = seg["key"]
        if si == 0:
            notes.append(f"\\clef {score['clef']} \\key {tonic} \\{mode} \\time {seg['time'][0]}/{seg['time'][1]}")
            if "partial" in score:
                notes.append(f"\\partial {LY_DUR[score['partial']]}")
        else:
            if seg.get("double_bar"):
                notes.append('\\bar "||"')
            notes.append(f"\\key {tonic} \\{mode}")
        for m in seg["measures"]:
            for p, d, marks, lyr in m:
                pitch = "r" if p == R else ly_pitch(p) + ("!" if "!" in marks else "")
                # LilyPond wants slur/phrasing/tie marks after the duration
                tok = pitch + LY_DUR[d] + marks.replace("t{", "").replace("t}", "").replace("!", "")
                if "t{" in marks:
                    tok = "\\tuplet 3/2 { " + tok
                if "t}" in marks:
                    tok += " }"
                notes.append(tok)
                if lyr is not None:
                    lyrics.append(lyr[:-1] + " --" if lyr.endswith("-") else lyr)
                    if "(" in marks and "\\(" not in marks:
                        lyrics[-1] += " __"
            notes.append("|")
    notes.pop()  # no bar check after the final (possibly shortened) measure
    lyr_block = ""
    if lyrics:
        lyr_block = "\n  \\addlyrics { " + " ".join(lyrics) + " }"
    title = f'"{score["title"]}"'
    tag_block = ""
    if tagged:
        defs = "\n".join(f"#(define TAG_{k} {v})" for k, v in TAGS.items())
        tag_block = defs + "\n" + TAG_LAYOUT.replace("\\\\", "\\")
        # counter 0x08FF: far above any real counter, so it cannot collide
        title = f'\\markup \\with-color #(rgb-color {TAGS["title"]}/255 8/255 255/255) {title}'
    return f"""\\version "2.24.0"
{tag_block}
\\header {{ title = {title} tagline = ##f }}
#(set-global-staff-size {score['staff_size']})
\\paper {{ indent = 0 line-width = {score['line_width_mm']}\\mm }}
\\score {{
  <<
  \\new Voice = "m" {{ {" ".join(notes)} \\bar "|." }}{lyr_block}
  >>
  \\layout {{ }}
}}
"""


def expected(score: dict) -> dict:
    out = []
    for seg, m in measures_of(score):
        events = []
        for p, d, _, lyr in m:
            e = {"rest": True, "duration": d} if p == R else dict(
                zip(("step", "alter", "octave"), parse(p)[:3]), rest=False, duration=d)
            if lyr is not None:
                e["lyric"] = lyr.rstrip("-")
            events.append(e)
        out.append(events)
    clef = "G2" if score["clef"] == "treble" else "F4"
    context = [{"clef": clef, "fifths": seg["key"][2], "time": f"{seg['time'][0]}/{seg['time'][1]}"}
               for seg, _ in measures_of(score)]
    return {"measures": out, "context": context, "texts": [score["title"]],
            "has_lyrics": any("lyric" in e for m in out for e in m)}


def reference_musicxml(score: dict) -> bytes:
    root = ET.Element("score-partwise", version="4.0")
    work = ET.SubElement(root, "work")
    ET.SubElement(work, "work-title").text = score["title"]
    pl = ET.SubElement(root, "part-list")
    sp = ET.SubElement(pl, "score-part", id="P1")
    ET.SubElement(sp, "part-name").text = "Voice"
    part = ET.SubElement(root, "part", id="P1")
    num = 0 if "partial" in score else 1
    prev_lyr_open = False
    for si, seg in enumerate(score["segments"]):
        for mi, m in enumerate(seg["measures"]):
            meas = ET.SubElement(part, "measure", number=str(num))
            if num == 0:
                meas.set("implicit", "yes")
            num += 1
            if mi == 0:
                at = ET.SubElement(meas, "attributes")
                if si == 0:
                    ET.SubElement(at, "divisions").text = str(DIVISIONS)
                k = ET.SubElement(at, "key")
                ET.SubElement(k, "fifths").text = str(seg["key"][2])
                if si == 0:
                    t = ET.SubElement(at, "time")
                    ET.SubElement(t, "beats").text = str(seg["time"][0])
                    ET.SubElement(t, "beat-type").text = str(seg["time"][1])
                    c = ET.SubElement(at, "clef")
                    ET.SubElement(c, "sign").text = "G" if score["clef"] == "treble" else "F"
                    ET.SubElement(c, "line").text = "2" if score["clef"] == "treble" else "4"
            for p, d, marks, lyr in m:
                n = ET.SubElement(meas, "note")
                if p == R:
                    ET.SubElement(n, "rest")
                else:
                    step, alter, octave, _ = parse(p)
                    pe = ET.SubElement(n, "pitch")
                    ET.SubElement(pe, "step").text = step
                    if alter:
                        ET.SubElement(pe, "alter").text = str(alter)
                    ET.SubElement(pe, "octave").text = str(octave)
                ET.SubElement(n, "duration").text = str(round(d * DIVISIONS))
                typ, dots = XML_TYPE[d]
                ET.SubElement(n, "type").text = typ
                for _ in range(dots):
                    ET.SubElement(n, "dot")
                if d == T3:
                    tm = ET.SubElement(n, "time-modification")
                    ET.SubElement(tm, "actual-notes").text = "3"
                    ET.SubElement(tm, "normal-notes").text = "2"
                if lyr is not None:
                    cont = lyr.endswith("-")
                    syl = ("middle" if cont else "end") if prev_lyr_open else ("begin" if cont else "single")
                    prev_lyr_open = cont
                    le = ET.SubElement(n, "lyric", number="1")
                    ET.SubElement(le, "syllabic").text = syl
                    ET.SubElement(le, "text").text = lyr.rstrip("-")
            if si < len(score["segments"]) - 1 and mi == len(seg["measures"]) - 1 and score["segments"][si + 1].get("double_bar"):
                bl = ET.SubElement(meas, "barline", location="right")
                ET.SubElement(bl, "bar-style").text = "light-light"
    ET.indent(root)
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root)


def main() -> None:
    ly_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "build"
    write_task = "--no-task" not in sys.argv
    ly_dir.mkdir(parents=True, exist_ok=True)
    exp = {}
    for name, score in SCORES.items():
        check(name, score)
        (ly_dir / f"{name}.ly").write_text(lilypond(score))
        (ly_dir / f"{name}_tagged.ly").write_text(lilypond(score, tagged=True))
        exp[name] = expected(score)
        if write_task:
            ref = TASK / "solution" / "reference"
            ref.mkdir(parents=True, exist_ok=True)
            (ref / f"{name}.musicxml").write_bytes(reference_musicxml(score))
    if write_task:
        path = TASK / "tests" / "expected.json"
        old = json.loads(path.read_text()) if path.exists() else {}
        for name in exp:  # keep homr baselines that generate.sh recorded
            if name in old.get("scores", {}) and "baseline_wrong" in old["scores"][name]:
                exp[name]["baseline_wrong"] = old["scores"][name]["baseline_wrong"]
        path.write_text(json.dumps({"scores": exp}, indent=1) + "\n")


if __name__ == "__main__":
    main()
