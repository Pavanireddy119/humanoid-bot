from backend.rag import rag_engine

def _infer_metadata_filter(query: str) -> dict:
    lower = query.lower()
    if any(keyword in lower for keyword in ["student", "campus", "college", "university"]):
        return {"category": "Banking Products", "product_name": "Student accounts"}
    if any(keyword in lower for keyword in ["travel card", "airport", "lounge", "foreign", "forex", "trip", "travel"]):
        return {"category": "Credit Card Knowledge Base", "product_name": "Travel cards"}
    if any(keyword in lower for keyword in ["salary account", "salary", "payroll", "employer", "paycheck"]):
        return {"category": "Banking Products", "product_name": "Salary accounts"}
    if any(keyword in lower for keyword in ["business loan", "small business", "startup", "msme", "merchant", "enterprise"]):
        return {"category": "Loan Services", "product_name": "Business loans"}
    if any(keyword in lower for keyword in ["cashback", "best cashback", "cash back", "grocery cashback"]):
        return {"category": "Credit Card Knowledge Base", "product_name": "Cashback cards"}
    if any(keyword in lower for keyword in ["home loan", "mortgage", "property", "house loan"]):
        return {"category": "Loan Services", "product_name": "Home loans"}
    if any(keyword in lower for keyword in ["car loan", "auto loan", "vehicle loan"]):
        return {"category": "Loan Services", "product_name": "Car loans"}
    if any(keyword in lower for keyword in ["password reset", "login", "netbanking", "forgot password", "internet banking"]):
        return {"category": "Internet & Mobile Banking"}
    if any(keyword in lower for keyword in ["blocked card", "block my debit card", "lost card", "stolen card"]):
        return {"category": "Customer Support Knowledge", "product_name": "Debit card blocked"}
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
    metadata_filter = _infer_metadata_filter(query)
    contexts = rag_engine.search(query, top_k=4, metadata_filter=metadata_filter if metadata_filter else None)
    # Filter out product cards and loan policy documents so the RAG assistant
    # only provides conversational/chat context (no product card suggestions).
    blocked_sources = {"cards.txt", "loan_policy.txt"}
    contexts = [c for c in contexts if c.get("source") not in blocked_sources]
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
