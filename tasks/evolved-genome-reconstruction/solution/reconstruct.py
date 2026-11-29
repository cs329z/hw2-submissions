#!/usr/bin/env python3
"""Reference tool: reconstruct an evolved clone's chromosome from its reads.

    python3 reconstruct.py --ancestor A.fasta --annotation A.gff3 \
        --r1 R1.fastq.gz --r2 R2.fastq.gz --out evolved.fasta

Method
1. Map the reads to the ancestor (bwa mem) and call small variants (bcftools).
2. Collect soft-clipped reads into breakpoint clusters. The clipped part of a
   read continues somewhere else in the ancestor, which defines a junction:
     - further right on the same strand  -> large deletion
     - back to the left on the same strand -> tandem amplification; the copy
       number is the read depth of the segment relative to the genome median
     - on the opposite strand             -> inversion
     - inside a mobile element            -> new element insertion; the copy it
       came from is the old copy whose uniquely mapped reads have mates next to
       the insertion site
   Breakpoints are normalised so that junctions with microhomology, which the
   aligner can place at several equivalent positions, are recognised as one.
3. Turn everything into edits of the ancestor. Changes nested in an inverted or
   amplified segment are applied to the segment before it is reverse-complemented
   or repeated. Apply the edits and write the chromosome.
"""

from __future__ import annotations

import argparse
import subprocess
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pysam

K = 20  # bases of clipped sequence used to locate where a read continues
MIN_CLIP = 20
MIN_READS = 4
COMP = str.maketrans("ACGT", "TGCA")


def revcomp(seq: str) -> str:
    return seq.translate(COMP)[::-1]


def run(cmd: str) -> None:
    subprocess.run(cmd, shell=True, check=True, executable="/bin/bash")


def load_fasta(path: str) -> tuple[str, str]:
    name, chunks = "", []
    for line in Path(path).read_text().splitlines():
        if line.startswith(">"):
            name = line[1:].split()[0]
        else:
            chunks.append(line.strip())
    return name, "".join(chunks).upper()


def mobile_elements(path: str) -> list[tuple[int, int, str]]:
    """Annotated mobile genetic elements: (start, end, strand), 0-based half-open."""
    spans = []
    for line in Path(path).read_text().splitlines():
        cols = line.split("\t")
        if len(cols) > 6 and cols[2] == "mobile_genetic_element":
            spans.append((int(cols[3]) - 1, int(cols[4]), cols[6]))
    return spans


def find_all(ref: str, probe: str) -> list[int]:
    hits, i = [], ref.find(probe)
    while i >= 0:
        hits.append(i)
        i = ref.find(probe, i + 1)
    return hits


def primary(read) -> bool:
    return not (read.is_unmapped or read.is_secondary or read.is_supplementary)


# --------------------------------------------------------------------------- breakpoints


def consensus(seqs: list[str], from_left: bool) -> str:
    """Majority base per position, with sequences anchored at one end."""
    seqs = seqs if from_left else [s[::-1] for s in seqs]
    out = []
    for i in range(max(len(s) for s in seqs)):
        column = [s[i] for s in seqs if len(s) > i]
        if len(column) < 2:
            break
        out.append(Counter(column).most_common(1)[0][0])
    out = "".join(out)
    return out if from_left else out[::-1]


TRIM_WINDOW = 30  # aligned bases next to a clip that must be free of differences


def clean_boundary(read, ref: str, side: str) -> tuple[int, int]:
    """The reference and query position where a clipped read's trustworthy
    alignment begins (side='left') or ends (side='right', exclusive).

    The aligner sometimes extends an alignment past the true breakpoint when the
    next bases happen to match, paying for a mismatch or a small gap. Any
    mismatch or gap within TRIM_WINDOW aligned bases of the clip is therefore
    treated as part of the clip.
    """
    seq = read.query_sequence
    qs, qe = read.query_alignment_start, read.query_alignment_end
    core = [(q, r) for q, r in read.get_aligned_pairs() if q is None or qs <= q < qe]
    if side == "right":
        core = core[::-1]
    consumed, last_event = 0, -1
    for i, (q, r) in enumerate(core):
        if q is not None:
            consumed += 1
        if consumed > TRIM_WINDOW:
            break
        if q is None or r is None or seq[q] != ref[r]:
            last_event = i
    q, r = next((q, r) for q, r in core[last_event + 1 :] if q is not None and r is not None)
    return (r, q) if side == "left" else (r + 1, q + 1)


def clip_clusters(aln, ref: str) -> list[tuple[str, int, str, int]]:
    """Clusters of soft clips: (side, breakpoint, consensus clipped sequence, reads)."""
    clips: dict[tuple[str, int], list[str]] = defaultdict(list)
    for read in aln.fetch():
        if not primary(read) or read.query_alignment_length < TRIM_WINDOW + MIN_CLIP:
            continue
        ops, seq = read.cigartuples, read.query_sequence
        if ops[-1][0] == 4 and ops[-1][1] >= MIN_CLIP:
            end, qend = clean_boundary(read, ref, "right")
            clips[("right", end)].append(seq[qend:])
        if ops[0][0] == 4 and ops[0][1] >= MIN_CLIP:
            start, qstart = clean_boundary(read, ref, "left")
            clips[("left", start)].append(seq[:qstart])
    return [
        (side, pos, consensus(seqs, from_left=(side == "right")), len(seqs))
        for (side, pos), seqs in clips.items()
        if len(seqs) >= MIN_READS
    ]


class Elements:
    """Annotated mobile elements and their shared ("canonical") coordinates."""

    def __init__(self, ref: str, spans: list[tuple[int, int, str]]) -> None:
        self.ref, self.spans = ref, spans

    def at(self, p: int, pad: int = 0):
        return next((e for e in self.spans if e[0] - pad <= p < e[1] + pad), None)

    def canonical_seq(self, e) -> str:
        seq = self.ref[e[0] : e[1]]
        return seq if e[2] == "+" else revcomp(seq)

    def canonical(self, e, ref_pos: int, ref_forward: bool) -> tuple[int, str]:
        """Canonical offset of a reference position inside copy e, and whether a
        walk in the given reference direction runs forward ('+') in the element."""
        if e[2] == "+":
            return ref_pos - e[0], "+" if ref_forward else "-"
        return e[1] - 1 - ref_pos, "-" if ref_forward else "+"


def locate(ref: str, els: Elements, probe: str, entering: bool):
    """Where a clipped sequence lies in the ancestor.

    entering=True: `probe` is the first K bases after a breakpoint; return where
    its first base is. entering=False: `probe` is the last K bases before a
    breakpoint; return where its last base is. The result is
    ('unique', position, forward?) or ('element', canonical offset, orientation).
    """
    hits = [(h, True) for h in find_all(ref, probe)] + [(h, False) for h in find_all(ref, revcomp(probe))]
    places = []
    for h, forward in hits:
        # reference position of the probe's first (entering) or last (leaving) base
        if forward:
            p = h if entering else h + K - 1
        else:
            p = h + K - 1 if entering else h
        places.append((p, forward))
    if len(places) == 1:
        p, forward = places[0]
        if not els.at(p):
            return ("unique", p, forward)
    if places and all(els.at(p) for p, _ in places):
        canon = {els.canonical(els.at(p), p, forward) for p, forward in places}
        if len(canon) == 1:
            offset, orient = canon.pop()
            return ("element", offset, orient)
    return None


def find_junctions(ref: str, els: Elements, clusters):
    """Classify every breakpoint cluster into junctions.

    same:      (x, y) the genome reads ref[..x) and then ref[y..)
    inversion: (a, b) the segment ref[a:b) is reverse-complemented
    entry:     (x, offset, orient) ref[..x) is followed by an element copy, starting
               at canonical `offset` and running in direction `orient`
    exit:      (y, offset, orient) an element copy ending at canonical `offset` is
               followed by ref[y..)
    """
    same, inversions = Counter(), Counter()
    entries, exits = {}, {}
    for side, pos, clipped, n in clusters:
        if len(clipped) < K:
            continue
        # Reads from a new element copy that were mapped inside an old copy are
        # clipped at the old copy's boundary; they describe the same insertion
        # from the other side and are handled through the flank-anchored reads.
        if els.at(pos, pad=15):
            continue
        if side == "right":
            where = locate(ref, els, clipped[:K], entering=True)
            if where is None:
                continue
            kind, p, o = where
            if kind == "element":
                entries[pos] = (p, o, n)
            elif o:  # forward: continues at ref[p..)
                same[normalise_same(ref, pos, p)] += n
            else:  # continues on the reverse strand, walking left from p
                inversions[normalise_inversion(ref, pos, p + 1)] += n
        else:
            where = locate(ref, els, clipped[-K:], entering=False)
            if where is None:
                continue
            kind, p, o = where
            if kind == "element":
                exits[pos] = (p, o, n)
            elif o:  # forward: ref[..p] precedes ref[pos..)
                same[normalise_same(ref, p + 1, pos)] += n
            else:  # preceded by the reverse strand, which ends at p
                inversions[normalise_inversion(ref, p, pos)] += n
    return same, inversions, entries, exits


def normalise_same(ref: str, x: int, y: int) -> tuple[int, int]:
    """Shift a same-strand junction left as far as microhomology allows."""
    while x > 0 and y > 0 and ref[x - 1] == ref[y - 1]:
        x, y = x - 1, y - 1
    return x, y


def normalise_inversion(ref: str, a: int, b: int) -> tuple[int, int]:
    """Widen an inversion interval as far as palindromic microhomology allows."""
    a, b = min(a, b), max(a, b)
    while a > 0 and b < len(ref) and ref[a - 1] == ref[b].translate(COMP):
        a, b = a - 1, b + 1
    return a, b


def cigar_deletions(aln, ref: str) -> Counter:
    """Deletions of 9 bp or more that the aligner wrote into the CIGAR, as
    left-normalised junctions (x, y) supported by at least MIN_READS reads."""
    seen: Counter = Counter()
    for read in aln.fetch():
        if not primary(read):
            continue
        pos = read.reference_start
        for op, n in read.cigartuples:
            if op == 2 and n >= 9:
                seen[normalise_same(ref, pos, pos + n)] += 1
            if op in (0, 2, 3, 7, 8):
                pos += n
    return Counter({k: n for k, n in seen.items() if n >= MIN_READS})


# --------------------------------------------------------------------------- small variants


def small_variants(ref_path: Path, bam: Path, work: Path) -> list[tuple[int, int, str]]:
    """Haploid SNP/indel calls as edits (start, end, replacement), 0-based."""
    vcf = work / "calls.vcf"
    run(
        f"bcftools mpileup -f {ref_path} -d 100000 {bam} 2>/dev/null"
        f" | bcftools call -mv --ploidy 1 2>/dev/null"
        f" | bcftools norm -f {ref_path} -o {vcf} 2>/dev/null"
    )
    edits = []
    for line in vcf.read_text().splitlines():
        if line.startswith("#"):
            continue
        cols = line.split("\t")
        pos, ref, alt, qual = int(cols[1]) - 1, cols[3], cols[4], float(cols[5])
        if qual >= 50 and "," not in alt:
            edits.append((pos, pos + len(ref), alt))
    return edits


# --------------------------------------------------------------------------- main


def reconstruct(ancestor: str, annotation: str, r1: str, r2: str, out: str, verbose: bool = True) -> None:
    def log(msg: str) -> None:
        if verbose:
            print(msg)

    work = Path(tempfile.mkdtemp(prefix="reconstruct_"))
    name, ref = load_fasta(ancestor)
    ref_path = work / "ancestor.fasta"
    ref_path.write_text(f">{name}\n{ref}\n")
    els = Elements(ref, mobile_elements(annotation))

    bam = work / "aln.bam"
    run(f"bwa index {ref_path} 2>/dev/null")
    run(f"bwa mem -t 2 {ref_path} {r1} {r2} 2>/dev/null | samtools sort -o {bam} - 2>/dev/null")
    run(f"samtools index {bam}")
    aln = pysam.AlignmentFile(str(bam))
    contig = aln.references[0]

    depth = np.zeros(len(ref))
    for line in subprocess.run(["samtools", "depth", "-a", str(bam)],
                               capture_output=True, text=True, check=True).stdout.splitlines():
        _, pos, d = line.split("\t")
        depth[int(pos) - 1] = int(d)
    median_depth = float(np.median(depth))

    clusters = clip_clusters(aln, ref)
    same, inversions, entries, exits = find_junctions(ref, els, clusters)
    for junction, n in cigar_deletions(aln, ref).items():
        same[junction] += n  # mid-size deletions the aligner wrote into the CIGAR
    breakpoints = [pos for _, pos, _, _ in clusters]

    def low_depth(lo: int, hi: int) -> bool:
        return hi - lo < 10 or float(np.median(depth[lo + 5 : hi - 5])) < 0.15 * median_depth

    edits: list[tuple[int, int, str]] = []  # plain edits of the ancestor
    containers: list[tuple[int, int, str, int]] = []  # (start, end, kind, copies)
    for (x, y), n in sorted(same.items()):
        if y > x:
            edits.append((x, y, ""))
            log(f"deletion {x + 1:,}-{y:,} ({n} reads)")
        elif y < x:
            # median, so that a deletion nested in the segment does not bias the copy number
            copies = max(2, round(float(np.median(depth[y:x])) / median_depth))
            containers.append((y, x, "amplification", copies))
            log(f"tandem amplification {y + 1:,}-{x:,} x{copies} ({n} reads)")
    for (a, b), n in sorted(inversions.items()):
        containers.append((a, b, "inversion", 1))
        log(f"inversion {a + 1:,}-{b:,} ({n} reads)")

    paired_exits = set()
    for x, (c_in, orient, n) in sorted(entries.items()):
        partners = [y for y, (_, o, _) in exits.items() if abs(y - x) <= 40 and o == orient]
        if not partners:
            continue
        y = min(partners, key=lambda p: abs(p - x))
        paired_exits.add(y)
        entries[x] = None
        c_out = exits[y][0]
        votes = Counter()  # which old copy do the mates of the flanking reads map to uniquely?
        for e in els.spans:
            for read in aln.fetch(contig, e[0], e[1]):
                if primary(read) and not read.mate_is_unmapped and read.mapping_quality >= 20 \
                        and min(x, y) - 800 <= read.next_reference_start <= max(x, y) + 800:
                    votes[e] += 1
        source = votes.most_common(1)[0][0] if votes else els.spans[0]
        canon = els.canonical_seq(source)
        inserted = canon[c_in : c_out + 1] if orient == "+" else revcomp(canon[c_out : c_in + 1])
        lo, hi = min(x, y), max(x, y)
        # the genome reads ref[..x) + inserted + ref[y..); with y < x the bases
        # ref[y:x) appear on both sides (the target site duplication)
        replacement = ref[lo:hi] + inserted + ref[lo:hi] if y < x else inserted
        edits.append((lo, hi, replacement))
        log(f"element insertion at {lo + 1:,} ({orient}, {len(inserted)} bp, source copy at "
            f"{source[0] + 1:,}, votes {sorted(votes.values(), reverse=True)})")

    # A junction into or out of an element with no partner: a deletion that runs
    # from the boundary of an old element copy into its flank.
    for x, entry in sorted(entries.items()):
        if entry is None:
            continue
        for e in els.spans:
            if (e[2] == "+") != (entry[1] == "+"):
                continue  # the read would run backwards through this copy
            ref_pos = e[0] + entry[0] if e[2] == "+" else e[1] - 1 - entry[0]
            if 0 <= ref_pos - e[0] <= 15 and e[0] - 6500 <= x < e[0] and low_depth(x, e[0]):
                edits.append((x, ref_pos, ""))
                log(f"deletion next to the element at {e[0] + 1:,}: {x + 1:,}-{ref_pos:,}")
    for y, (c_out, orient, n) in sorted(exits.items()):
        if y in paired_exits:
            continue
        for e in els.spans:
            if (e[2] == "+") != (orient == "+"):
                continue
            ref_pos = e[0] + c_out if e[2] == "+" else e[1] - 1 - c_out
            if 0 <= e[1] - 1 - ref_pos <= 15 and e[1] < y <= e[1] + 6500 and low_depth(e[1], y):
                edits.append((ref_pos + 1, y, ""))
                log(f"deletion next to the element at {e[0] + 1:,}: {ref_pos + 2:,}-{y:,}")

    # A substitution in only the first or last copy of an amplified segment is
    # seen in about 1/copies of the reads, 30-100 bp inside that end.
    single_copy: dict[tuple[int, int], list[tuple[int, str, str]]] = defaultdict(list)
    for s, e, kind, copies in containers:
        if kind != "amplification":
            continue
        for lo, hi, which in ((s + 20, s + 115, "first"), (e - 115, e - 20, "last")):
            counts = np.array(aln.count_coverage(contig, lo, hi, quality_threshold=13))
            total = counts.sum(axis=0)
            for i in range(hi - lo):
                for b, base in enumerate("ACGT"):
                    if base != ref[lo + i] and counts[b][i] >= 5 and 0.12 <= counts[b][i] / total[i] <= 0.75:
                        single_copy[(s, e)].append((lo + i, base, which))
                        log(f"substitution at {lo + i + 1:,} in the {which} copy only "
                            f"({counts[b][i]} of {total[i]} reads)")
    single_sites = {pos for sites in single_copy.values() for pos, _, _ in sites}

    for start, end, alt in small_variants(ref_path, bam, work):
        if any(abs(start - b) <= 10 or abs(end - b) <= 10 for b in breakpoints):
            continue  # alignment artefact next to a breakpoint
        if start in single_sites and end - start == 1:
            continue  # handled as a single-copy substitution
        if any(start < y and end > x for x, y, r in edits if r == ""):
            continue  # the same deletion, already found from the alignments
        edits.append((start, end, alt))
        log(f"small variant at {start + 1:,}: {ref[start:end] or '-'} > {alt or '-'}")

    # Changes nested in a container are in ancestor coordinates: apply them to
    # the segment first, then reverse-complement it or repeat it. Inner
    # containers are processed first so they become edits of the outer one.
    for s, e, kind, copies in sorted(containers, key=lambda c: c[1] - c[0]):
        inner = [ed for ed in edits if s <= ed[0] and ed[1] <= e]
        edits = [ed for ed in edits if not (s <= ed[0] and ed[1] <= e)]
        segment = ref[s:e]
        for a, b, replacement in sorted(inner, reverse=True):
            segment = segment[: a - s] + replacement + segment[b - s :]
        if kind == "inversion":
            edits.append((s, e, revcomp(segment)))
            continue
        parts = [segment] * copies
        for pos, base, which in single_copy.get((s, e), []):
            if which == "first":
                i = pos - s
                parts[0] = parts[0][:i] + base + parts[0][i + 1 :]
            else:
                i = len(segment) - (e - pos)
                parts[-1] = parts[-1][:i] + base + parts[-1][i + 1 :]
        edits.append((s, e, "".join(parts)))

    genome, last_start = ref, len(ref) + 1
    for start, end, replacement in sorted(edits, reverse=True):
        if end > last_start:
            log(f"skipping overlapping edit at {start + 1:,}")
            continue
        genome = genome[:start] + replacement + genome[end:]
        last_start = start
    lines = [genome[i : i + 80] for i in range(0, len(genome), 80)]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(">evolved_clone\n" + "\n".join(lines) + "\n")
    log(f"wrote {out} ({len(genome):,} bp)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--ancestor", required=True)
    parser.add_argument("--annotation", required=True)
    parser.add_argument("--r1", required=True)
    parser.add_argument("--r2", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    reconstruct(args.ancestor, args.annotation, args.r1, args.r2, args.out)


if __name__ == "__main__":
    main()
