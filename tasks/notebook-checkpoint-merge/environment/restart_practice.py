"""Additional public restart diagnostics for the local feedback runner."""

from workflow import evaluate


def ignored_appended_passage(case):
    """Fail to index passages appended to a continuing document on restart."""
    restart = case.get("restart")
    if restart is None:
        return evaluate(case)

    previous_passages = {
        document["doc_id"]: document["passages"]
        for document in case["initial"]["documents"]
    }
    documents = []
    for document in restart["documents"]:
        previous = previous_passages.get(document["doc_id"])
        current = document["passages"]
        if previous is not None and len(previous) < len(current) and current[:len(previous)] == previous:
            document = {**document, "passages": previous}
        documents.append(document)

    return evaluate({**case, "restart": {**restart, "documents": documents}})


def stale_annotation_status(case):
    """Keep an old accepted label when the same active pair is now draft."""
    restart = case.get("restart")
    if restart is None:
        return evaluate(case)

    initial = case["initial"]
    active_queries = {row["query_id"] for row in initial["queries"]} & {
        row["query_id"] for row in restart["queries"]
    }
    active_documents = {row["doc_id"] for row in initial["documents"]} & {
        row["doc_id"] for row in restart["documents"]
    }
    previous_accepted = {
        (row["query_id"], row["doc_id"])
        for row in initial["annotations"]
        if row["status"] == "accepted"
        and row["query_id"] in active_queries
        and row["doc_id"] in active_documents
    }
    annotations = []
    for row in restart["annotations"]:
        pair = (row["query_id"], row["doc_id"])
        if row["status"] == "draft" and pair in previous_accepted:
            row = {**row, "status": "accepted"}
        annotations.append(row)

    return evaluate({**case, "restart": {**restart, "annotations": annotations}})


RESTART_PRACTICE_VARIANTS = {
    "ignored_appended_passage": ignored_appended_passage,
    "stale_annotation_status": stale_annotation_status,
}
