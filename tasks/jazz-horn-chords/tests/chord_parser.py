"""Jazz lead-sheet chord symbol canonicalization and equivalence matching."""

from __future__ import annotations

from dataclasses import dataclass
import re

_NOTE_TO_SEMITONE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_ACCIDENTAL_OFFSET = {"": 0, "#": 1, "♯": 1, "b": -1, "♭": -1, "##": 2, "x": 2, "bb": -2}

_CHORD_RE = re.compile(
    r"""
    ^\s*
    (?P<root>[A-Ga-g](?:bb|\#\#|x|[\#b♯♭])?)
    (?P<quality>.*?)
    (?:\s*/\s*(?P<bass>[A-Ga-g](?:bb|\#\#|x|[\#b♯♭])?))?
    \s*$
    """,
    re.VERBOSE,
)

# Ordered pattern table mapping non-dominant quality spelling variants to canonical families.
_NON_DOMINANT_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    # Minor-major, half-diminished, and diminished chords
    (re.compile(r"^(?:m|min|-)\(?(?:maj|M|Δ)(?:7|9|11|13)?\)?$"), "mmaj7"),
    (re.compile(r"^(?:(?:m|min|-)(?:7|9|11)?\(?b5\)?|hdim7?|ø7?|Ø7?)$"), "m7b5"),
    (re.compile(r"^(?:dim7?|o7?|°7?)$"), "dim7"),
    # 6th and 6/9 chords (minor and major)
    (re.compile(r"^(?:m|min|-)(?:6/9|69|6\((?:9|add9)\)|6add9)$"), "m6/9"),
    (re.compile(r"^(?:m|min|-)6$"), "m6"),
    (re.compile(r"^(?:maj|M)?(?:6/9|69|6\((?:9|add9)\)|6add9)$"), "6/9"),
    (re.compile(r"^(?:maj|M)?6$"), "6"),
    # Major 7th / 9th / 13th and Lydian (#11) extensions
    (re.compile(r"^(?:maj|M|Δ|ma)(?:9|13)\(?(?:\#11|\+11)\)?$"), "maj9#11"),
    (re.compile(r"^(?:maj|M|Δ|ma)7?\(?(?:9,?\s*(?:\#11|\+11)|(?:\#11|\+11),?\s*9)\)?$"), "maj9#11"),
    (re.compile(r"^(?:maj|M|Δ|ma)7?\(?(?:\#11|\+11)\)?$"), "maj7#11"),
    (re.compile(r"^(?:(?:maj|M|Δ|ma)13|(?:maj|M|Δ|ma)(?:7|9)\(?(?:13|add13|9,13)\)?)$"), "maj13"),
    (re.compile(r"^(?:(?:maj|M|Δ|ma)9|(?:maj|M|Δ|ma)7\(?(?:9|add9)\)?)$"), "maj9"),
    (re.compile(r"^(?:(?:maj|ma)7|M7|Δ7?)$"), "maj7"),
    # Minor 7th / 9th / 11th
    (re.compile(r"^(?:m|min|-)(?:11|13|(?:7|9)\(?(?:11|add11)\)?)$"), "m11"),
    (re.compile(r"^(?:m|min|-)(?:9|7\(?(?:9|add9)\)?)$"), "m9"),
    (re.compile(r"^(?:m|min|-)7$"), "m7"),
    # Suspended chords
    (re.compile(r"^(?:(?:9|11|13)\(?sus(?:4|2)?\)?|sus(?:4|2)?(?:9|11|13)|11|7\(?sus(?:4|2)?\)?\(?(?:9|add9|13)\)?)$"), "9sus4"),
    (re.compile(r"^(?:7\(?sus(?:4|2)?\)?|sus(?:4|2)?7)$"), "7sus4"),
    (re.compile(r"^sus(?:4|2)?$"), "sus4"),
    # Basic triads
    (re.compile(r"^(?:m|min|-)$"), "min"),
    (re.compile(r"^(?:aug|\+)$"), "aug"),
    (re.compile(r"^(?:maj|M|ma)?$"), "maj"),
)

_DOMINANT_HEAD_RE = re.compile(r"^(?P<aug_pre>\+|aug)?(?P<base>7|9|13)(?P<rest>.*)$")
_DOMINANT_TOKEN_RE = re.compile(
    r"alt|sus4|sus2|sus|add13|add9|no5|omit5|b13|-13|\#11|\+11|b9|-9|\#9|\+9|b5|-5|\#5|\+5|13|9|\+|aug"
)


@dataclass(frozen=True)
class Chord:
    """Canonical chord representation for spelling-invariant comparison.

    Attributes:
        root: Chord root pitch class as an integer 0..11 (C=0, C#/Db=1, ..., B=11).
        family: Canonical chord quality/extension label (e.g. "maj9", "m7b5", "13b9").
        bass: Lowest sounding pitch class (0..11); equals `root` when uninverted.
    """

    root: int
    family: str
    bass: int


def parse_chord(symbol: str) -> Chord | None:
    """Parse a lead-sheet chord symbol into a normalized `Chord`, or None if invalid."""
    m = _CHORD_RE.match(symbol) if isinstance(symbol, str) else None
    if not m:
        return None

    root = _parse_pitch_class(m.group("root"))
    bass = _parse_pitch_class(m.group("bass")) if m.group("bass") else root
    family = _parse_quality(m.group("quality"))
    if root is None or bass is None or family is None:
        return None

    # Canonicalize slash-chord shorthand for dominant 9sus4 voicings
    # (e.g. Gm7/C or Bb/C is functionally equivalent to C9sus4).
    rel = (root - bass) % 12
    if bass != root and (
        (rel == 7 and family in ("m7", "m9", "m11"))
        or (rel == 10 and family in ("maj", "maj7", "maj9", "6", "6/9"))
    ):
        root, family = bass, "9sus4"

    return Chord(root=root, family=family, bass=bass)


def chords_match(pred: Chord, target: Chord) -> bool:
    """Return True if two normalized chords represent the same harmony."""
    if target.family == "dim7":
        # Diminished-7th chords repeat every 3 semitones (Cdim7 == Ebdim7 == F#dim7 == Adim7).
        same_dim_set = pred.root % 3 == target.root % 3
        bass_ok = pred.bass % 3 == target.root % 3 if target.bass == target.root else pred.bass == target.bass
        return pred.family == "dim7" and same_dim_set and bass_ok
    return pred.root == target.root and pred.family == target.family and pred.bass == target.bass


def _parse_pitch_class(token: str) -> int | None:
    """Convert a note name with optional accidental (e.g. 'Bb', 'F#') to 0..11."""
    if not token:
        return None
    letter, acc = token[0].upper(), token[1:]
    if letter not in _NOTE_TO_SEMITONE or acc not in _ACCIDENTAL_OFFSET:
        return None
    return (_NOTE_TO_SEMITONE[letter] + _ACCIDENTAL_OFFSET[acc]) % 12


def _parse_quality(raw: str) -> str | None:
    """Map raw chord quality suffixes (e.g. 'maj9', 'Δ7', 'ø7', '13(b9)') to a canonical family."""
    q = raw.strip().replace("♯", "#").replace("♭", "b").replace(" ", "")
    for pat, family in _NON_DOMINANT_RULES:
        if pat.match(q):
            return family
    return _parse_dominant_quality(q)


def _parse_dominant_quality(q: str) -> str | None:
    """Normalize dominant-7th chords and their voiced extensions/alterations."""
    m = _DOMINANT_HEAD_RE.match(q)
    if not m:
        return None
    cleaned = re.sub(r"[(),/]", "", m.group("rest"))
    tokens = _DOMINANT_TOKEN_RE.findall(cleaned)
    if "".join(tokens) != cleaned:
        return None

    mods = set(tokens)
    base = m.group("base")
    has_13 = base == "13" or bool(mods & {"13", "add13"})
    has_9 = base in ("9", "13") or bool(mods & {"9", "add9"})

    if mods & {"sus4", "sus2", "sus"}:
        return "9sus4" if (has_9 or has_13) else "7sus4"

    has_b9 = bool(mods & {"b9", "-9"})
    has_s9 = bool(mods & {"#9", "+9"})
    has_s11 = bool(mods & {"#11", "+11", "b5", "-5"})
    has_s5 = bool(m.group("aug_pre")) or bool(mods & {"#5", "+5", "b13", "-13", "+", "aug"})

    # Multiple competing 9th/5th alterations or explicit 'alt' map to the altered dominant family.
    if (
        "alt" in mods
        or ((has_b9 or has_s9) and (has_s11 or has_s5))
        or (has_b9 and has_s9)
        or (has_s11 and has_s5)
    ):
        return "7alt"
    if has_b9:
        return "13b9" if has_13 else "7b9"
    if has_s9:
        return "7#9"
    if has_s11:
        return "13#11" if has_13 else ("9#11" if has_9 else "7#11")
    if has_s5:
        return "7#5"
    if has_13:
        return "13"
    if has_9:
        return "9"
    return "7"
