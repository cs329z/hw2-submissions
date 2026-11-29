"""Alternate implementation and verifier-only regression variants."""

from collections import Counter, defaultdict
from statistics import mean

from provided import cosine_similarity, encode_query


def _passage_scores(snapshot, query):
    query_vector = encode_query(query["text"])
    return [
        (cosine_similarity(query_vector, encode_query(text)), doc["doc_id"], text)
        for doc in snapshot["documents"]
        for text in doc["passages"]
    ]


def _recall(rankings, pairs):
    relevant = defaultdict(set)
    for query_id, doc_id in pairs:
        relevant[query_id].add(doc_id)
    fractions = [
        len(relevant_ids.intersection(rankings.get(query_id, ()))) / len(relevant_ids)
        for query_id, relevant_ids in relevant.items()
    ]
    return mean(fractions) if fractions else 0.0


def evaluate_alternate(case):
    """Rank every passage and keep the first occurrence of each document."""
    outputs = {}
    previous_texts = set()
    for phase in ("initial", "restart"):
        if phase not in case:
            continue
        snapshot = case[phase]
        placements = set()
        encoded = []
        known = set(case["archive"]) | previous_texts
        for doc in snapshot["documents"]:
            for text in doc["passages"]:
                if text not in known:
                    encoded.append(text)
                    known.add(text)
                placements.add((doc["doc_id"], text))

        rankings = {}
        for query in snapshot["queries"]:
            matches = sorted(_passage_scores(snapshot, query), key=lambda row: (-row[0], row[1], row[2]))
            doc_order = dict.fromkeys(doc_id for _, doc_id, _ in matches)
            rankings[query["query_id"]] = list(doc_order)[:3]

        doc_ids = {doc_id for doc_id, _ in placements}
        qrel_pairs = set()
        for annotation in snapshot["annotations"]:
            query_id, doc_id = annotation["query_id"], annotation["doc_id"]
            if annotation["status"] == "accepted" and query_id in rankings and doc_id in doc_ids:
                qrel_pairs.add((query_id, doc_id))
        qrels = [list(pair) for pair in sorted(qrel_pairs)]
        outputs[phase] = {
            "rankings": rankings,
            "qrels": qrels,
            "recall_at_3": _recall(rankings, qrels),
            "placements": [list(pair) for pair in sorted(placements)],
            "encoded_texts": sorted(encoded),
        }
        previous_texts = {text for _, text in placements}
    return outputs


def _owners(placements):
    owners = defaultdict(set)
    for doc_id, text in placements:
        owners[text].add(doc_id)
    return owners


def evict_shared_placement(case):
    """Invalidating one edited owner evicts the cache placement for other owners."""
    outputs = evaluate_alternate(case)
    if "restart" in outputs:
        before = _owners(outputs["initial"]["placements"])
        after = outputs["restart"]
        current = _owners(after["placements"])
        active_ids = {doc["doc_id"] for doc in case["restart"]["documents"]}
        evicted = {
            text for text, previous in before.items()
            if len(previous) > 1 and (previous & active_ids) - current[text]
        }
        after["placements"] = [row for row in after["placements"] if row[1] not in evicted]
    return outputs


def encode_each_new_owner(case):
    """The restart schedules each new shared passage independently for each owner."""
    outputs = evaluate_alternate(case)
    if "restart" in outputs:
        after = outputs["restart"]
        owner_counts = Counter(text for _, text in after["placements"])
        after["encoded_texts"] = sorted(
            text for text in after["encoded_texts"] for _ in range(owner_counts[text])
        )
    return outputs


def open_original_archive_on_restart(case):
    """The restart uses the original archive and loses the newly saved vectors."""
    outputs = evaluate_alternate(case)
    if "restart" in outputs:
        after = outputs["restart"]
        after["encoded_texts"] = sorted(
            {text for _, text in after["placements"]} - set(case["archive"])
        )
    return outputs


def retain_deleted_document_labels(case):
    """The restarted report carries over the previous corpus's document eligibility."""
    outputs = evaluate_alternate(case)
    if "restart" in outputs:
        after = outputs["restart"]
        previous_doc_ids = {doc["doc_id"] for doc in case["initial"]["documents"]}
        eligible_doc_ids = previous_doc_ids | {doc_id for doc_id, _ in after["placements"]}
        pairs = {
            (row["query_id"], row["doc_id"])
            for row in case["restart"]["annotations"]
            if row["status"] == "accepted"
            and row["query_id"] in after["rankings"]
            and row["doc_id"] in eligible_doc_ids
        }
        after["qrels"] = [list(pair) for pair in sorted(pairs)]
        after["recall_at_3"] = _recall(after["rankings"], after["qrels"])
    return outputs


def pooled_recall(case):
    """The report averages relevant pairs instead of giving each query equal weight."""
    outputs = evaluate_alternate(case)
    for outcome in outputs.values():
        pairs = outcome["qrels"]
        if pairs:
            hits = sum(doc_id in outcome["rankings"][query_id] for query_id, doc_id in pairs)
            outcome["recall_at_3"] = hits / len(pairs)
    return outputs


def use_input_order_for_ties_on_restart(case):
    """The reload path sorts by score while relying on the corpus's row order for ties."""
    outputs = evaluate_alternate(case)
    if "restart" in outputs:
        snapshot = case["restart"]
        ranking = {}
        for query in snapshot["queries"]:
            best = {doc["doc_id"]: -1.0 for doc in snapshot["documents"]}
            for score, doc_id, _ in _passage_scores(snapshot, query):
                best[doc_id] = max(best[doc_id], score)
            ranking[query["query_id"]] = sorted(best, key=best.get, reverse=True)[:3]
        outputs["restart"]["rankings"] = ranking
        outputs["restart"]["recall_at_3"] = _recall(ranking, outputs["restart"]["qrels"])
    return outputs


HELD_OUT_VARIANTS = {
    "evict_shared_placement": evict_shared_placement,
    "encode_each_new_owner": encode_each_new_owner,
    "open_original_archive_on_restart": open_original_archive_on_restart,
    "retain_deleted_document_labels": retain_deleted_document_labels,
    "pooled_recall": pooled_recall,
    "use_input_order_for_ties_on_restart": use_input_order_for_ties_on_restart,
}
