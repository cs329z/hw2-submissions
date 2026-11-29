# Design regression tests for a notebook merge

Two teammates merged notebooks for a campus search experiment. One fork introduced
passage-level retrieval, and the other evaluated document-level `Recall@3`. The
merged workflow also carries a saved checkpoint across notebook restarts. Its smoke
test passes, but plausible changes to ranking, relevance filtering, and cache reuse
could silently change the results.

Your job is to add a small regression suite. Use the local feedback runner to see
which practice implementations your checks detect, then revise your fixtures.
Exercise the workflow guarantees both on the initial run and after a restart
with a changed corpus.
The original notebook forks and their one-passage snapshots are included for
context. Submit only the declarative suite at `/app/suite.json`.

## Run the local feedback loop

From `/app`:

```sh
cp starter_suite.json suite.json
python practice_scorecard.py suite.json
```

The runner first checks the suite against a correct implementation. It then shows
which practice bugs failed an assertion and which survived. The practice cases
include truncating the passage list too early, scoring a document using only its
first passage, using stale content on restart, and counting retired queries.
A survivor means the suite needs an input or assertion that distinguishes it from
correct behavior. The restart practice scorecard shows which of the same bugs
are caught by restart assertions. Use it to identify behavior your suite
should exercise again after a restart. This breakdown is diagnostic.

The same command reports two supplemental restart diagnostics. One faulty
workflow ignores passages appended to a continuing document. The other keeps
an earlier accepted annotation after it becomes draft. These diagnostics
provide practice feedback only. A surviving diagnostic points to a restart
behavior to exercise in your suite.

A perfect practice score means your tests caught every bug shown by the scorecard. Other mistakes can still violate the guarantees below. Before submitting, review those guarantees once more, especially after a restart. For each one, ask: “Could the notebook break this rule and still pass my example?” If so, change the input or the expected result you check so the mistake would be visible.

The verifier awards `1.0` when the suite accepts both correct implementations and
detects every practice and held-out buggy implementation. A suite detects a bug
when at least one of its assertions fails for that implementation. The held-out
implementations exercise the contract below.

## Suite format

The top-level object is `{"cases": [...]}` with one to three cases. Use
`starter_suite.json` as a complete example. Each case contains these fields.

| Field | Contents |
| --- | --- |
| `name` | A unique nonempty name. |
| `archive` | Zero to eight distinct passage strings already encoded before the initial run. |
| `initial` | The first input snapshot. |
| `restart` | An optional second snapshot. It runs after a restart with the first run's saved checkpoint. |
| `checks` | An object keyed by the phases to check, `initial` and, if supplied, `restart`. At least one phase must contain an assertion. |

Each snapshot contains exactly these three fields.

| Field | Contents |
| --- | --- |
| `documents` | One to five objects with `doc_id` and `passages`. Document IDs are unique and each document has one to three passage strings. |
| `queries` | One or two objects with `query_id` and `text`. Query IDs are unique. |
| `annotations` | Zero to twelve objects with `query_id`, `doc_id`, and `status`. Status is `accepted` or `draft`. Duplicate or inactive IDs are allowed here. |

Use only the specified keys. All names, IDs, and texts are nonempty strings of at
most 100 characters. Passage identity is exact string equality. The same text can
appear multiple times or belong to multiple documents.

## What the workflow guarantees

Each phase's checks can specify any subset of the following observable fields.

| Field | Expected value |
| --- | --- |
| `rankings` | An object mapping every current query ID to its ordered top three distinct document IDs, or fewer if the snapshot has fewer than three documents. A document's score is the highest cosine similarity across all its passages. Break exact score ties by ascending document ID. You can use `provided.encode_query` and `provided.cosine_similarity` to calculate expected scores. |
| `qrels` | A lexicographically sorted list of unique `[query_id, doc_id]` pairs from accepted annotations whose query and document IDs both exist in the current snapshot. |
| `recall_at_3` | The mean of per-query recall over queries with at least one relevance pair in `qrels`. For each query, divide the number of relevant documents in its ranking by the total number of relevant documents. Use zero when no queries have relevance pairs. Numeric comparisons allow an absolute error of `1e-8`. |
| `placements` | A lexicographically sorted list with one `[doc_id, passage_text]` pair per distinct placement in the saved checkpoint. Shared text still has an independent placement in every document that contains it. |
| `encoded_texts` | The lexicographically sorted list of actual passage encoder calls, including duplicates if an implementation encodes a passage twice. The correct workflow encodes each distinct current text once when no cached vector exists for it. |

The archive remains available in both phases. On restart the workflow can also
reuse any exact text in the preceding run's saved checkpoint, even when its
document placement changes. Each phase's saved placements reflect its current
snapshot.
