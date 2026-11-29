"""Small retrieval workflows for testing the notebook merge contract."""

from collections import defaultdict
from statistics import mean

from provided import cosine_similarity, encode_document, encode_query


def snapshot_placements(snapshot):
    return sorted({
        (document["doc_id"], text)
        for document in snapshot["documents"]
        for text in document["passages"]
    })


def _document_rankings(snapshot, placements, vectors):
    by_document = defaultdict(list)
    for doc_id, text in placements:
        by_document[doc_id].append(vectors[text])

    output = {}
    for query in snapshot["queries"]:
        vector = encode_query(query["text"])
        scores = sorted(
            (-max(cosine_similarity(vector, passage) for passage in passages), doc_id)
            for doc_id, passages in by_document.items()
        )
        output[query["query_id"]] = [doc_id for _, doc_id in scores[:3]]
    return output


def rank_documents(snapshot, placements):
    """Rank the documents represented by the supplied document/passage pairs."""
    vectors = {text: encode_query(text) for text in {text for _, text in placements}}
    return _document_rankings(snapshot, placements, vectors)


def recall_at_3(rankings, qrels):
    relevant = defaultdict(set)
    for query_id, doc_id in qrels:
        relevant[query_id].add(doc_id)
    values = [
        len(documents.intersection(rankings.get(query_id, []))) / len(documents)
        for query_id, documents in relevant.items()
    ]
    return mean(values) if values else 0.0


def _relevance(snapshot, *, include_retired=False):
    document_ids = {row["doc_id"] for row in snapshot["documents"]}
    query_ids = {row["query_id"] for row in snapshot["queries"]}
    return [list(pair) for pair in sorted({
        (row["query_id"], row["doc_id"])
        for row in snapshot["annotations"]
        if row["status"] == "accepted"
        and row["doc_id"] in document_ids
        and (include_retired or row["query_id"] in query_ids)
    })]


def _evaluate(case, *, rank=_document_rankings, include_retired=False, cache_by_document=False):
    archive = {text: encode_query(text) for text in case["archive"]}
    saved = {}
    previous_documents = {}
    outputs = {}
    for phase in ("initial", "restart"):
        if phase not in case:
            continue
        snapshot = case[phase]
        placements = snapshot_placements(snapshot)
        cached = archive | saved
        if cache_by_document and phase == "restart":
            # The faulty loader aliases new passage text to the document's old vector.
            for document in snapshot["documents"]:
                previous = previous_documents.get(document["doc_id"])
                if previous is not None:
                    for text in document["passages"]:
                        cached.setdefault(text, saved[previous])
        current = {text: doc_id for doc_id, text in placements}
        encoded = sorted(current.keys() - cached.keys())
        vectors = {text: cached[text] for text in current if text in cached}
        vectors.update({text: encode_document(current[text], text) for text in encoded})

        rankings = rank(snapshot, placements, vectors)
        qrels = _relevance(snapshot, include_retired=include_retired)
        outputs[phase] = {
            "rankings": rankings,
            "qrels": qrels,
            "recall_at_3": recall_at_3(rankings, qrels),
            "placements": [list(pair) for pair in placements],
            "encoded_texts": encoded,
        }
        saved = vectors
        previous_documents = {
            document["doc_id"]: document["passages"][0] for document in snapshot["documents"]
        }
    return outputs


def evaluate(case):
    """Execute the initial snapshot and any restart using the documented rules."""
    return _evaluate(case)


def _passage_cutoff(snapshot, placements, vectors):
    output = {}
    for query in snapshot["queries"]:
        vector = encode_query(query["text"])
        scores = sorted(
            (-cosine_similarity(vector, vectors[text]), doc_id, text)
            for doc_id, text in placements
        )
        # This faulty merge cuts off at three passages before grouping documents.
        output[query["query_id"]] = list(dict.fromkeys(doc_id for _, doc_id, _ in scores[:3]))
    return output


def _first_passage(snapshot, placements, vectors):
    first = [(row["doc_id"], row["passages"][0]) for row in snapshot["documents"]]
    return _document_rankings(snapshot, first, vectors)


def _evaluate_passage_cutoff(case):
    return _evaluate(case, rank=_passage_cutoff)


def _evaluate_first_passage(case):
    return _evaluate(case, rank=_first_passage)


def _evaluate_stale_restart(case):
    return _evaluate(case, cache_by_document=True)


def _evaluate_retired_query(case):
    return _evaluate(case, include_retired=True)


PRACTICE_VARIANTS = {
    "passage_cutoff": _evaluate_passage_cutoff,
    "first_passage": _evaluate_first_passage,
    "stale_restart": _evaluate_stale_restart,
    "retired_query": _evaluate_retired_query,
}
