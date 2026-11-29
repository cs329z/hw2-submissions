"""Deterministic generator of evolved lines for the evolved-genome-reconstruction task.

One ancestor (fixed) and any number of evolved lines (one per seed). Each line is a
single clone carrying a random set of changes drawn from the rules stated in
instruction.md. The same code produces the two solved example lines given to the
agent (see data_generation/generate_data.py) and the hidden lines used by the
verifier (see verify.py), so both follow exactly the same rules.

Pure standard library and integer-only randomness, so the output is identical on
every machine and architecture.
"""

from __future__ import annotations

import gzip
import random
from pathlib import Path

ANCESTOR_SEED = 20261126
READ_LEN = 150
COVERAGE = 40
IS_LEN = 1320
GENOME_LEN = 120_000
TSD_LEN = 9
END_MARGIN = 3_000  # no change within this distance of a chromosome end
ELEMENT_MARGIN = 1_500  # ... or of an annotated mobile element
TOP_GAP = 500  # minimum distance between separate changes
NESTED_GAP = 300  # minimum distance between nested changes and container ends
COMP = str.maketrans("ACGT", "TGCA")

# Phred quality -> error probability in parts per million (10^(-q/10) * 1e6).
ERR_PPM = {12: 63096, 13: 50119, 14: 39811, 15: 31623, 16: 25119, 17: 19953, 18: 15849,
           19: 12589, 20: 10000, 21: 7943, 22: 6310, 23: 5012, 24: 3981, 25: 3162,
           26: 2512, 27: 1995, 28: 1585, 29: 1259, 30: 1000, 31: 794, 32: 631, 33: 501,
           34: 398, 35: 316, 36: 251, 37: 200, 38: 158, 39: 126, 40: 100, 41: 79}


def revcomp(seq: str) -> str:
    return seq.translate(COMP)[::-1]


def random_seq(rng: random.Random, n: int) -> str:
    return "".join(rng.choice("ACGT") for _ in range(n))


def other_base(rng: random.Random, ref: str) -> str:
    return rng.choice([b for b in "ACGT" if b != ref])


# --------------------------------------------------------------------------- ancestor

PRODUCTS = [
    "DNA gyrase subunit A", "DNA gyrase subunit B", "RNA polymerase sigma factor",
    "elongation factor Tu", "ATP synthase subunit beta", "chaperone protein DnaK",
    "outer membrane porin", "ABC transporter ATP-binding protein",
    "ABC transporter permease", "two-component sensor histidine kinase",
    "two-component response regulator", "LysR family transcriptional regulator",
    "glucose-6-phosphate isomerase", "pyruvate kinase", "citrate synthase",
    "ribosomal protein L2", "ribosomal protein S12", "DNA polymerase III subunit alpha",
    "recombinase RecA", "flagellar motor protein", "methyl-accepting chemotaxis protein",
    "multidrug efflux pump subunit", "penicillin-binding protein", "peptidoglycan synthase",
    "phosphate transport regulator", "thioredoxin", "superoxide dismutase",
    "glutamine synthetase", "hypothetical protein", "hypothetical protein",
]


class Ancestor:
    """The ancestral chromosome: random sequence with two copies of ISAnc1.

    The copies share their first and last 250 bp but differ at 14 internal
    sites; copy 2 lies on the reverse strand. One differing site is 270 bp from
    each end, so read pairs anchored next to a new insertion reach a differing
    site and reveal which copy was the source.
    """

    def __init__(self) -> None:
        rng = random.Random(ANCESTOR_SEED)
        backbone = random_seq(rng, GENOME_LEN - 2 * IS_LEN)
        self.is_a = random_seq(rng, IS_LEN)
        sites = sorted([270, IS_LEN - 271] + rng.sample(range(320, IS_LEN - 320), 12))
        is_b = list(self.is_a)
        for site in sites:
            is_b[site] = other_base(rng, self.is_a[site])
        self.is_b = "".join(is_b)
        at1, at2 = 24_000, 87_180
        self.seq = (backbone[:at1] + self.is_a + backbone[at1:at2]
                    + revcomp(self.is_b) + backbone[at2:])
        assert len(self.seq) == GENOME_LEN
        self.elements = [(at1, at1 + IS_LEN, "+"), (at2 + IS_LEN, at2 + 2 * IS_LEN, "-")]
        self.gff = self._gff(rng)

    def _gff(self, rng: random.Random) -> str:
        rows = ["##gff-version 3", f"##sequence-region chrANC 1 {len(self.seq)}"]
        for n, (s, e, strand) in enumerate(self.elements, start=1):
            rows.append(
                f"chrANC\tsynthetic\tmobile_genetic_element\t{s + 1}\t{e}\t.\t{strand}\t.\t"
                f"ID=ISAnc1_copy{n};Name=ISAnc1;mobile_element_type=insertion sequence:ISAnc1")
            rows.append(
                f"chrANC\tsynthetic\tCDS\t{s + 101}\t{e - 98}\t.\t{strand}\t0\t"
                f"ID=ISAnc1_copy{n}_tnpA;Parent=ISAnc1_copy{n};product=ISAnc1 family transposase")
        pos, tag = 400, 1
        while pos < len(self.seq) - 3000:
            length = rng.randrange(600, 2400, 3)
            start, end = pos, pos + length
            if not any(start < b and end > a for a, b, _ in self.elements):
                rows.append(
                    f"chrANC\tsynthetic\tgene\t{start + 1}\t{end}\t.\t{rng.choice('+-')}\t.\t"
                    f"ID=gene_{tag:04d};locus_tag=ANC_{tag * 10:05d}")
                rows.append(
                    f"chrANC\tsynthetic\tCDS\t{start + 1}\t{end}\t.\t.\t0\t"
                    f"ID=cds_{tag:04d};Parent=gene_{tag:04d};product={rng.choice(PRODUCTS)}")
                tag += 1
            pos = end + rng.randrange(80, 400)
        return "\n".join(rows) + "\n"


# --------------------------------------------------------------------------- evolved lines


class _NoRoom(Exception):
    """Raised when a random layout runs out of space; the layout is redrawn."""


def random_changes(anc: Ancestor, seed: int) -> list[dict]:
    """A random set of changes for one evolved line (0-based ancestor coordinates)."""
    attempt = 0
    while True:
        try:
            return _draw_changes(anc, random.Random(seed * 1000 + attempt))
        except _NoRoom:
            attempt += 1


def _draw_changes(anc: Ancestor, rng: random.Random) -> list[dict]:
    ref = anc.seq
    taken = [(0, END_MARGIN), (len(ref) - END_MARGIN, len(ref))]
    taken += [(s - ELEMENT_MARGIN, e + ELEMENT_MARGIN) for s, e, _ in anc.elements]

    def place(length: int, lo: int = 0, hi: int = 0, used=None, gap: int = TOP_GAP) -> int:
        """A free start position for a footprint of `length` bases."""
        used = taken if used is None else used
        lo, hi = (lo, hi) if hi else (0, len(ref))
        for _ in range(500):
            if hi - length <= lo:
                break
            start = rng.randrange(lo, hi - length)
            if all(start + length + gap <= s or start >= e + gap for s, e in used):
                used.append((start, start + max(length, 1)))
                return start
        raise _NoRoom

    def snp(pos: int) -> dict:
        return {"type": "substitution", "pos": pos, "ref": ref[pos], "alt": other_base(rng, ref[pos])}

    def small_indel(pos_for) -> dict:
        n = rng.randint(1, 8)
        if rng.random() < 0.5:
            pos = pos_for(n)
            return {"type": "small_deletion", "pos": pos, "ref": ref[pos : pos + n], "alt": ""}
        pos = pos_for(1)
        return {"type": "small_insertion", "pos": pos, "ref": "", "alt": random_seq(rng, n)}

    def insertion(pos: int) -> dict:
        return {"type": "mobile_element_insertion", "pos": pos,
                "orientation": rng.choice("+-"), "source_copy": rng.choice([1, 2])}

    def deletion_length() -> int:
        return rng.randrange(9, 300) if rng.random() < 0.5 else rng.randrange(300, 6001)

    changes: list[dict] = []

    # A deletion that starts exactly at the boundary of an ancestral ISAnc1 copy.
    if rng.random() < 0.4:
        copy = rng.randrange(2)
        s, e, _ = anc.elements[copy]
        length = rng.randrange(300, 5001)
        pos = e if rng.random() < 0.5 else s - length
        changes.append({"type": "deletion", "pos": pos, "length": length, "adjacent_to": copy + 1})
        taken.append((pos - 1000, pos + length + 1000))

    for _ in range(rng.randint(1, 3)):
        length = deletion_length()
        changes.append({"type": "deletion", "pos": place(length), "length": length})

    containers = rng.choice([("inversion",), ("amplification",), ("inversion", "amplification")])
    if "inversion" in containers:
        kinds = rng.sample(["substitution", "small_indel", "deletion", "mobile_element_insertion",
                            "tandem_amplification"], rng.randint(0, 3))
        length = rng.randrange(3500, 5001) if "tandem_amplification" in kinds else rng.randrange(1500, 5001)
        a = place(length)
        changes.append({"type": "inversion", "pos": a, "length": length})
        inner: list[tuple[int, int]] = []
        lo, hi = a + NESTED_GAP, a + length - NESTED_GAP
        for kind in sorted(kinds, key=lambda k: k != "tandem_amplification"):  # biggest first
            if kind == "tandem_amplification":
                n = rng.randrange(1000, 1501)
                m = {"type": kind, "pos": place(n, lo, hi, inner, NESTED_GAP), "length": n,
                     "copies": rng.choice([2, 3])}
            elif kind == "deletion":
                n = rng.randrange(9, 501)
                m = {"type": kind, "pos": place(n, lo, hi, inner, NESTED_GAP), "length": n}
            elif kind == "mobile_element_insertion":
                m = insertion(place(TSD_LEN, lo, hi, inner, NESTED_GAP))
            elif kind == "small_indel":
                m = small_indel(lambda n: place(n, lo, hi, inner, NESTED_GAP))
            else:
                m = snp(place(1, lo, hi, inner, NESTED_GAP))
            changes.append(dict(m, nested_in="inversion"))

    if "amplification" in containers:
        length = rng.randrange(1000, 4001)
        s = place(length)
        copies = rng.choice([2, 3, 4])
        changes.append({"type": "tandem_amplification", "pos": s, "length": length, "copies": copies})
        inner = []
        lo, hi = s + NESTED_GAP, s + length - NESTED_GAP
        kinds = rng.sample(["substitution", "small_indel", "deletion", "mobile_element_insertion"],
                           rng.randint(0, 2))
        for kind in kinds:  # present in every copy
            if kind == "deletion":
                n = rng.randrange(9, 301)
                m = {"type": kind, "pos": place(n, lo, hi, inner, NESTED_GAP), "length": n}
            elif kind == "mobile_element_insertion":
                m = insertion(place(TSD_LEN, lo, hi, inner, NESTED_GAP))
            elif kind == "small_indel":
                m = small_indel(lambda n: place(n, lo, hi, inner, NESTED_GAP))
            else:
                m = snp(place(1, lo, hi, inner, NESTED_GAP))
            changes.append(dict(m, nested_in="amplification"))
        if rng.random() < 0.5:  # a substitution in only the first or only the last copy
            which = rng.choice(["first", "last"])
            off = rng.randrange(30, 101)
            pos = s + off if which == "first" else s + length - 1 - off
            changes.append(dict(snp(pos), nested_in="amplification", copy=which))

    for _ in range(rng.randint(1, 2)):
        changes.append(insertion(place(TSD_LEN)))
    for _ in range(rng.randint(3, 6)):
        changes.append(snp(place(1)))
    for _ in range(rng.randint(1, 3)):
        changes.append(small_indel(place))
    return sorted(changes, key=lambda m: m["pos"])


def size_change(m: dict) -> int:
    t = m["type"]
    if t in ("substitution", "inversion"):
        return 0
    if t in ("small_deletion", "small_insertion"):
        return len(m["alt"]) - len(m["ref"])
    if t == "deletion":
        return -m["length"]
    if t == "tandem_amplification":
        return m["length"] * (m["copies"] - 1)
    return IS_LEN + TSD_LEN  # mobile_element_insertion


def apply(anc: Ancestor, seq: str, m: dict, changes: list[dict]) -> str:
    """Apply one change. Changes are applied right to left, so changes nested in
    an inversion or amplification are applied before the container itself."""
    p, t = m["pos"], m["type"]
    if m.get("copy"):
        return seq  # single-copy substitution: applied together with its amplification
    if t in ("substitution", "small_deletion", "small_insertion"):
        assert seq[p : p + len(m["ref"])] == m["ref"]
        return seq[:p] + m["alt"] + seq[p + len(m["ref"]) :]
    if t == "deletion":
        return seq[:p] + seq[p + m["length"] :]
    if t == "mobile_element_insertion":
        source = anc.is_a if m["source_copy"] == 1 else anc.is_b
        element = source if m["orientation"] == "+" else revcomp(source)
        return seq[: p + TSD_LEN] + element + seq[p:]
    inside = [o for o in changes if p < o["pos"] < p + m["length"] and o is not m]
    end = p + m["length"] + sum(size_change(o) for o in inside)
    if t == "inversion":
        return seq[:p] + revcomp(seq[p:end]) + seq[end:]
    if t == "tandem_amplification":
        copies = [seq[p:end]] * m["copies"]
        for o in inside:
            if o.get("copy") == "first":
                i = o["pos"] - p
                assert copies[0][i] == o["ref"]
                copies[0] = copies[0][:i] + o["alt"] + copies[0][i + 1 :]
            elif o.get("copy") == "last":
                i = len(copies[-1]) - (p + m["length"] - o["pos"])
                assert copies[-1][i] == o["ref"]
                copies[-1] = copies[-1][:i] + o["alt"] + copies[-1][i + 1 :]
        return seq[:p] + "".join(copies) + seq[end:]
    raise ValueError(t)


def build(anc: Ancestor, changes: list[dict]) -> str:
    seq = anc.seq
    for m in sorted(changes, key=lambda m: m["pos"], reverse=True):
        seq = apply(anc, seq, m, changes)
    return seq


def label(m: dict) -> str:
    """Short name of a change for diagnostics."""
    text = m["type"]
    if m.get("adjacent_to"):
        text += " next to ISAnc1"
    if m.get("copy"):
        text += f" in the {m['copy']} copy only"
    if m.get("nested_in"):
        text += f" (inside the {m['nested_in']})"
    return text


def signatures(anc: Ancestor, changes: list[dict], flank: int = 40) -> list[dict]:
    """Diagnostic signatures: for each change, the 81-bp window of the evolved
    genome around the first base that differs from the genome without that
    change, and how often it occurs in the true evolved genome."""
    genome = build(anc, changes)
    out = []
    for m in changes:
        without = build(anc, [o for o in changes if o is not m])
        n = min(len(genome), len(without))
        i = next(k for k in range(n) if genome[k] != without[k])
        sig = genome[i - flank : i + 1 + flank]
        if m["type"] == "mobile_element_insertion":  # whole new copy: also checks the source
            sig = genome[i - flank : i + IS_LEN + flank]
        out.append({"label": label(m), "pos": m["pos"], "signature": sig, "count": genome.count(sig)})
    return out


def describe(changes: list[dict]) -> str:
    """Human-readable table of a line's changes (1-based ancestor positions)."""
    rows = ["type\tancestor_position\tdetails"]
    for m in changes:
        t, pos = m["type"], m["pos"] + 1
        if t == "substitution":
            d = f"{m['ref']}>{m['alt']}"
        elif t == "small_deletion":
            d = f"deleted {m['ref']} ({len(m['ref'])} bp, positions {pos}-{pos + len(m['ref']) - 1})"
        elif t == "small_insertion":
            d = f"inserted {m['alt']} ({len(m['alt'])} bp) before position {pos}"
        elif t == "deletion":
            d = f"deleted positions {pos}-{pos + m['length'] - 1} ({m['length']} bp)"
            if m.get("adjacent_to"):
                d += f"; starts at the boundary of ISAnc1_copy{m['adjacent_to']}"
        elif t == "inversion":
            d = f"inverted positions {pos}-{pos + m['length'] - 1} ({m['length']} bp)"
        elif t == "tandem_amplification":
            d = f"positions {pos}-{pos + m['length'] - 1} ({m['length']} bp) present in {m['copies']} tandem copies"
        else:
            d = (f"new copy of ISAnc1_copy{m['source_copy']}, {'forward' if m['orientation'] == '+' else 'reverse'} "
                 f"orientation, duplicating target positions {pos}-{pos + TSD_LEN - 1}")
        if m.get("copy"):
            d += f"; in the {m['copy']} copy only"
        if m.get("nested_in"):
            d += f"; inside the {m['nested_in']}"
        rows.append(f"{t}\t{pos}\t{d}")
    return "\n".join(rows) + "\n"


# --------------------------------------------------------------------------- reads


def simulate_reads(genome: str, seed: int) -> tuple[list[str], list[str]]:
    rng = random.Random(seed * 7919 + 13)
    n_pairs = COVERAGE * len(genome) // (2 * READ_LEN)
    randrange = rng.randrange

    def read(seq: str) -> tuple[str, str]:
        bases, quals = list(seq), []
        for i in range(READ_LEN):
            q = 38 - (6 * i) // READ_LEN + randrange(4) + randrange(4) - 3
            q = 12 if q < 12 else 41 if q > 41 else q
            if randrange(1_000_000) < ERR_PPM[q]:
                bases[i] = "ACGT".replace(bases[i], "")[randrange(3)]
            quals.append(chr(q + 33))
        return "".join(bases), "".join(quals)

    r1, r2 = [], []
    for n in range(1, n_pairs + 1):
        frag_len = 300 + randrange(88) + randrange(88) + randrange(88) + randrange(88)
        start = randrange(0, len(genome) - frag_len + 1)
        fragment = genome[start : start + frag_len]
        if randrange(2):
            fragment = revcomp(fragment)
        s1, q1 = read(fragment[:READ_LEN])
        s2, q2 = read(revcomp(fragment)[:READ_LEN])
        name = f"EVO:1:H7KLM:1:{1101 + n // 4000}:{n % 4000}:{n}"
        r1.append(f"@{name} 1:N:0:ACGTAC\n{s1}\n+\n{q1}\n")
        r2.append(f"@{name} 2:N:0:ACGTAC\n{s2}\n+\n{q2}\n")
    return r1, r2


def write_fasta(path: Path, name: str, seq: str) -> None:
    lines = [f">{name}"] + [seq[i : i + 80] for i in range(0, len(seq), 80)]
    path.write_text("\n".join(lines) + "\n")


def write_gz(path: Path, records: list[str]) -> None:
    with open(path, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        gz.write("".join(records).encode())


def write_ancestor(anc: Ancestor, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    write_fasta(folder / "ancestor.fasta", "chrANC ancestral strain, complete chromosome", anc.seq)
    (folder / "ancestor.gff3").write_text(anc.gff)


def write_line(anc: Ancestor, seed: int, folder: Path, with_truth: bool) -> tuple[str, list[dict]]:
    """Write one evolved line's reads (and optionally its solution); return (genome, changes)."""
    changes = random_changes(anc, seed)
    genome = build(anc, changes)
    folder.mkdir(parents=True, exist_ok=True)
    r1, r2 = simulate_reads(genome, seed)
    write_gz(folder / "reads_R1.fastq.gz", r1)
    write_gz(folder / "reads_R2.fastq.gz", r2)
    if with_truth:
        write_fasta(folder / "evolved.fasta", "evolved_clone", genome)
        (folder / "changes.tsv").write_text(describe(changes))
    return genome, changes
