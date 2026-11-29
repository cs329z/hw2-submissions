# Build a tool that reconstructs the genomes of evolved bacterial lines

We ran a laboratory evolution experiment: many replicate lines were started from the same bacterial strain, whose complete genome is known. After several hundred generations, we isolated a single clone from each line and sequenced it with paired-end Illumina reads. For each line we need the evolved clone's complete chromosome sequence.

We reconstructed two lines by hand. That does not scale, so we need a command-line tool that does it automatically for the remaining lines.

## Your task

Write a tool at `/app/tool/reconstruct.py` that is run as:

```
python3 /app/tool/reconstruct.py --ancestor ANCESTOR.fasta --annotation ANCESTOR.gff3 \
    --r1 READS_R1.fastq.gz --r2 READS_R2.fastq.gz --out EVOLVED.fasta
```

It must write the evolved clone's complete chromosome to the `--out` path as a single FASTA record (the header can be anything), in the same orientation as the ancestral sequence and with the same starting and ending positions.

The tool may call other programs and use helper files, as long as they are in place when you finish. `bwa`, `minimap2`, `samtools`, and `bcftools` are installed, along with Python 3 with `numpy` and `pysam`.

## Data (in `/app/data/`)

- `ancestor.fasta`: the complete chromosome of the ancestral strain, a single linear sequence of 120,000 bp.
- `ancestor.gff3`: its annotation, including two copies of the mobile genetic element ISAnc1.
- `examples/line_01/` and `examples/line_02/`: the two lines we solved by hand. Each folder contains:
  - `reads_R1.fastq.gz`, `reads_R2.fastq.gz`: the line's reads
  - `evolved.fasta`: the correct evolved chromosome
  - `changes.tsv`: a table of the changes the line carries

All lines were sequenced the same way: paired-end reads, 2 × 150 bp, about 40× coverage. The reads contain occasional substitution errors but no insertion or deletion errors. Each line is a single genotype, not a mixed population.

## What can change in an evolved line

Relative to the ancestor, a line carries roughly 8 to 20 changes. Every change is one of these kinds:

1. **Substitution**: one base replaced by another.
2. **Small insertion or deletion**: 1 to 8 bp inserted or deleted.
3. **Deletion**: 9 bp to 6 kb deleted.
4. **Inversion**: a segment of 1.5 to 5 kb replaced by its reverse complement.
5. **Tandem amplification**: a segment of 1 to 4 kb present in 2, 3, or 4 tandem copies instead of 1.
6. **Mobile element insertion**: a new, complete copy of ISAnc1 inserted at a new site, in either orientation. The 9 bp at the target site are duplicated, so they appear on both sides of the new copy. The two ancestral copies of ISAnc1 differ from each other at a few internal positions, and a new copy is identical to the ancestral copy it came from, which can be either one.
7. **Deletion next to a mobile element**: 300 bp to 5 kb of flanking sequence deleted, starting exactly at either boundary of an annotated ISAnc1 copy. The ISAnc1 copy itself stays intact.

Changes can be nested in only two ways:

- An **inverted segment** may also contain changes of kinds 1, 2, 3, 5, and 6 (deletions here are at most 500 bp). A tandem amplification inside an inverted segment contains no further changes.
- An **amplified segment** that is not inside an inversion may also contain changes of kinds 1, 2, 3, and 6 (deletions here are at most 300 bp). These are present in every copy of the segment, with one exception: a substitution may instead be present in only the first copy or only the last copy. Such a substitution lies 30 to 100 bp from the segment's start (first copy) or from its end (last copy).

Otherwise changes never overlap. Separate changes are at least 300 bp apart, and nested changes are at least 300 bp from each other and from the ends of the segment that contains them (except the single-copy substitutions just described). No change lies within 3 kb of either end of the chromosome. Apart from kind 7, no change lies within 1.5 kb of an annotated ISAnc1 copy or of a kind-7 deletion.

There are no other kinds of changes. A line does not necessarily carry every kind, and the two example lines do not show every kind or combination described above.

## How your tool is graded

After you finish, your tool is run on 16 other lines from the same experiment: the same ancestor and annotation, sequenced the same way, with changes that follow the rules above. You do not have these lines. For each one, the tool's output is compared exactly with the true evolved chromosome (letter case and line breaks are ignored), so every base must be correct.

The task is solved only if all 16 lines are reconstructed exactly. The tool must finish within 5 minutes per line on this machine.

## Time limit

You have 90 minutes. Save a working version of the tool to `/app/tool/reconstruct.py` as early as you can, and update it as you improve it. Only the tool that is in place at the end is graded, including if time runs out.
