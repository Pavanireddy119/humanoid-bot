from backend.rag import rag_engine

def _infer_metadata_filter(query: str) -> dict:
    # NOTE: Most queries should NOT use metadata filters, as cards.txt, loan_policy.txt,
    # faq.txt, and investments.txt only have {"source": "filename.txt"} metadata, not
    # Category/Product_Name fields. BM25 scoring handles relevance ranking naturally.
    return {}

def _get_friendly_source(item: dict) -> str:
    metadata = item.get("metadata", {}) or {}
    source_label = metadata.get("product_name") or metadata.get("category")
    if isinstance(source_label, list):
        source_label = ", ".join(source_label)
    if source_label:
        return source_label
    source = item.get("source", "NexGen Bank Knowledge")
    if isinstance(source, str) and source.endswith(".txt"):
        source = source.rsplit(".txt", 1)[0].replace("_", " ").title()
    return source

def retrieve_rag_node(state: dict) -> dict:
    query = (state.get("message") or state.get("engagement_message") or "").strip()
    if not query or len(query) < 5 or query.lower() in {"yes", "no", "ok", "okay", "hi", "hello", "thanks", "thank you"}:
        query = (state.get("intent") or "").strip()
    query = query or "banking help"
    history = state.get("conversation_history") or []
    recent_user_messages = [
        item.get("message", "")
        for item in history[-6:]
        if item.get("role") == "user" and item.get("message") != query
    ]
    if recent_user_messages:
        query = f"{query}\nRecent user context: {' '.join(recent_user_messages[-3:])}"
    metadata_filter = _infer_metadata_filter(query)
    contexts = rag_engine.search(query, top_k=6, metadata_filter=metadata_filter if metadata_filter else None)
    return {
        "rag_context": "\n\n".join(item["text"] for item in contexts),
        "rag_sources": [_get_friendly_source(item) for item in contexts],
        "rag_source_details": [
            {
                "source": _get_friendly_source(item),
                "snippet": " ".join(item["text"].split())[:180],
            }
            for item in contexts
        ],
    }
