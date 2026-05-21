import math
import re
from pathlib import Path
from typing import Any, Dict, List

try:
    import chromadb
except Exception:  # pragma: no cover - optional dependency fallback
    chromadb = None

try:
    from pypdf import PdfReader
except Exception:  # pragma: no cover - optional dependency fallback
    PdfReader = None


DOCUMENTS_DIR = Path(__file__).resolve().parent.parent / "documents"
CHROMA_DIR = Path(__file__).resolve().parent / "chroma_store"
COLLECTION_NAME = "banking_knowledge"

DEFAULT_BANKING_DOCS: Dict[str, str] = {
    "faq.txt": """
NexGen Bank - Frequently Asked Questions

ACCOUNT MANAGEMENT:
Q: How do I open a savings account? A: You can open a savings account online through our mobile app or website. You'll need identity verification (Aadhar, PAN, Passport), address proof, and mobile OTP verification. The process takes 5-10 minutes.

Q: What are the minimum balance requirements? A: Savings accounts require a minimum balance of Rs. 10,000. Failure to maintain this may result in a penalty of Rs. 500 per month.

Q: How can I update my profile information? A: Log in to your digital banking portal, go to Profile Settings, and update your address, phone number, or email. Changes take effect immediately.

DIGITAL BANKING & SECURITY:
Q: Is digital banking available 24/7? A: Yes, our digital banking services are available 24/7 for transfers, bill payments, card management, and account statements.

Q: What should I do if my account seems compromised? A: Immediately lock your account through the mobile app or call our 24/7 support line. Never share your OTP, card PIN, CVV, or password with anyone.

Q: How do I enable transaction alerts? A: Go to Notifications in settings and enable SMS/push alerts for all transactions. This helps you monitor suspicious activity.

TRANSACTIONS & TRANSFERS:
Q: How long do bank transfers take? A: NEFT transfers take 30 minutes to 2 hours during working hours. RTGS transfers are processed within 30 minutes. IMPS is instant.

Q: What are the transfer limits? A: Daily NEFT limit is Rs. 10 lakhs. RTGS limit is Rs. 50 lakhs per transaction. IMPS limit is Rs. 5 lakhs per transaction.

FRAUD & DISPUTE:
Q: I see a transaction I didn't make. What should I do? A: Report it immediately through the mobile app or by calling support. The bank will freeze the transaction channel and investigate. You may be eligible for reversal within 45 days.

Q: What's the bank's fraud liability policy? A: If fraud is established due to the bank's negligence, the bank bears full liability. If negligence is on your part (shared password, PIN), liability is shared.
""",
    "loan_policy.txt": """
NexGen Bank - Loan Products & Eligibility

HOME LOANS:
- Loan Amount: Rs. 5 lakhs to Rs. 5 crores
- Interest Rate: 6.5% - 8.5% p.a. (based on credit score and income)
- Tenure: 5 to 30 years
- Processing Fee: 0.5% - 1% of loan amount
- Eligibility: Salaried and self-employed professionals with 2+ years employment history and min. Rs. 3 lakhs annual income
- Documents Required: Income proof (salary slips/ITR), employment letter, property documents, identity proof
- Features: Balance transfer options, optional loan protection insurance, easy prepayment

PERSONAL LOANS:
- Loan Amount: Rs. 50,000 to Rs. 25 lakhs
- Interest Rate: 8% - 12% p.a. (based on credit score)
- Tenure: 6 to 60 months
- Processing Fee: 1% - 2% of loan amount
- Eligibility: Min. 21 years old, active employment/business with min. 6 months experience, min. Rs. 2 lakhs annual income
- No collateral required (unsecured)
- Uses: Education, travel, medical, debt consolidation, home improvement
- Documents Required: Identity proof, income proof, bank statements (last 6 months)
- Features: Quick approval (within 24 hours), fast disbursal, flexible EMI options

LOAN COMPARISON CHECKLIST:
- EMI amount and affordability based on income
- Total interest payable over tenure
- Processing fee and other charges
- Prepayment penalty (if any)
- Insurance options (life, disability, property)
- Hidden charges and compliance costs
- Approval timeline and documentation requirements
- Customer support quality and grievance handling
""",
    "cards.txt": """
NexGen Bank - Credit Card Products

CASHBACK CARDS:
- Ideal For: Everyday spenders on groceries, fuel, utilities, online shopping
- Key Benefits: 1-5% cashback on all purchases, no annual fee for first year, unlimited cashback
- Features: Fuel surcharge waiver up to Rs. 100, emergency cash advance, purchase protection
- Credit Limit: Rs. 10,000 to Rs. 5 lakhs based on income and credit score
- Annual Fee: Rs. 0 (first year), Rs. 499 (renewal)
- Eligibility: Min. 21 years, stable income, credit score 700+

TRAVEL REWARDS CARDS:
- Ideal For: Frequent travelers and business travelers
- Key Benefits: 4% reward points on flights/hotels, free airport lounge access, travel insurance
- Features: Complimentary travel insurance, forex benefits (0% forex markup), hotel discounts
- Credit Limit: Rs. 1 lakh to Rs. 10 lakhs
- Annual Fee: Rs. 2,999 (waived if spending exceeds Rs. 2 lakhs)
- Benefits: Priority customer service, emergency cash during travel

PREMIUM CARDS:
- Ideal For: High-value customers with significant spending
- Key Benefits: Concierge service, 2-3x reward multipliers, luxury shopping discounts
- Features: Airport lounge access (multiple cities), personal relationship manager, priority customer service
- Credit Limit: Rs. 5 lakhs to Rs. 50 lakhs
- Annual Fee: Rs. 5,000 to Rs. 10,000 (can be waived with min. annual spending)
- Exclusive Benefits: Golf access, fine dining partners, jewelry discounts

CREDIT CARD BEST PRACTICES:
- Pay full statement balance to avoid interest charges (21% p.a. is standard)
- Keep credit utilization below 30% for healthy credit score
- Enable transaction alerts for fraud monitoring
- Use EMI options for large purchases (0% EMI available on select merchants)
- Collect reward points and redeem for travel, shopping, or gift vouchers
""",
    "investments.txt": """
NexGen Bank - Investment & Savings Products

SAVINGS ACCOUNTS:
- Interest Rate: 3-4% p.a. (higher for NRI accounts)
- Minimum Balance: Rs. 10,000
- Features: Free debit card, mobile banking, unlimited transactions
- Perfect For: Daily banking needs and emergency funds

FIXED DEPOSITS (FDs):
- Interest Rate: 5-7% p.a. (based on tenure and amount)
- Tenure: 7 days to 10 years
- Minimum Amount: Rs. 1,000
- Features: Liquidity at maturity, premature withdrawal with penalty, interest on interest (compound)
- Tax Implications: Interest taxable as per income tax slab
- Best For: Risk-averse investors seeking guaranteed returns, emergency funds

RECURRING DEPOSITS (RDs):
- Interest Rate: 5-6.5% p.a.
- Monthly Deposit: Rs. 100 to Rs. 10 lakhs
- Tenure: 6 months to 10 years
- Features: Monthly savings habit, flexible tenure, good for retirement planning
- Best For: Salaried employees building systematic savings

MUTUAL FUNDS:
- Investment Range: Rs. 500 to unlimited
- Categories: Equity funds (high growth), debt funds (stable income), balanced funds (moderate risk)
- Tax Benefits: Equity funds get long-term capital gains tax benefit (1 year+ holding)
- Risks: Market-linked products carry investment risk, past performance is not guarantee of future returns
- Best For: Long-term wealth creation (5+ years horizon)
- Consult with certified financial advisor before investing

INVESTMENT PLANNING FRAMEWORK:
- Assess emergency fund (6 months expenses) first
- Determine risk tolerance (conservative, moderate, aggressive)
- Set clear goals (retirement, education, house, vacation)
- Choose investment horizon (short-term: <1 yr, medium: 1-5 yrs, long-term: 5+ yrs)
- Diversify portfolio across asset classes
- Review annually and rebalance based on goals
- Avoid market timing, focus on consistent investing
""",
}


def ensure_default_documents() -> None:
    DOCUMENTS_DIR.mkdir(exist_ok=True)
    for filename, content in DEFAULT_BANKING_DOCS.items():
        path = DOCUMENTS_DIR / filename
        desired_text = content.strip() + "\n"
        if not path.exists() or path.read_text(encoding="utf-8", errors="ignore") != desired_text:
            path.write_text(desired_text, encoding="utf-8")


def _read_file(path: Path) -> str:
    if path.suffix.lower() == ".pdf" and PdfReader:
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if path.suffix.lower() in {".txt", ".md", ".csv"}:
        return path.read_text(encoding="utf-8", errors="ignore")
    return ""


def _parse_section_metadata(section: str) -> tuple[Dict[str, Any], str, str]:
    lines = section.splitlines()
    metadata: Dict[str, Any] = {}
    header_lines: List[str] = []
    body_lines: List[str] = []
    header_done = False

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if not header_done:
                header_done = True
                continue
            body_lines.append("")
            continue

        if not header_done:
            match = re.match(r"^([A-Za-z ]+):\s*(.*)$", stripped)
            if match:
                key = match.group(1).strip().lower().replace(" ", "_")
                value = match.group(2).strip()
                if "," in value:
                    metadata[key] = [item.strip() for item in value.split(",") if item.strip()]
                else:
                    metadata[key] = value
                header_lines.append(line)
                continue
            header_done = True

        body_lines.append(line)

    body = "\n".join(body_lines).strip()
    header_text = "\n".join(header_lines).strip()
    if not body:
        body = section.strip()

    return metadata, header_text, body


def _split_body_into_chunks(body: str, max_size: int) -> List[str]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    chunks: List[str] = []
    current: List[str] = []
    current_length = 0

    for paragraph in paragraphs:
        paragraph_length = len(paragraph)
        if paragraph_length > max_size:
            if current:
                chunks.append("\n\n".join(current).strip())
                current = []
                current_length = 0
            for start in range(0, paragraph_length, max_size):
                chunk = paragraph[start : start + max_size].strip()
                if chunk:
                    chunks.append(chunk)
            continue

        if current_length + paragraph_length + (2 if current else 0) <= max_size:
            current.append(paragraph)
            current_length += paragraph_length + (2 if current else 0)
            continue

        if current:
            chunks.append("\n\n".join(current).strip())
        current = [paragraph]
        current_length = paragraph_length

    if current:
        chunks.append("\n\n".join(current).strip())

    return chunks


def _chunk_text(text: str, source: str, chunk_size: int = 850) -> List[Dict[str, Any]]:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = re.sub(r"[ \t]+", " ", normalized)
    cleaned = re.sub(r"\n{2,}", "\n\n", cleaned)
    cleaned = re.sub(r"[ ]*\n[ ]*", "\n", cleaned).strip()
    chunks: List[Dict[str, Any]] = []

    if "Category:" in cleaned:
        sections = [section.strip() for section in re.split(r"(?m)(?=^Category:)", cleaned) if section.strip()]
    else:
        sections = [cleaned]

    for section in sections:
        metadata, header_text, body = _parse_section_metadata(section)
        if not body:
            body = section

        if header_text:
            header_block = header_text + "\n\n"
        else:
            header_block = ""

        available_size = chunk_size - len(header_block)
        if available_size <= 256:
            available_size = chunk_size

        body_chunks = _split_body_into_chunks(body, available_size)
        for body_chunk in body_chunks:
            chunk_text = (header_block + body_chunk).strip()
            if chunk_text:
                chunk_item: Dict[str, Any] = {
                    "source": source,
                    "text": chunk_text,
                    "metadata": {"source": source, **metadata} if metadata else {"source": source},
                }
                chunks.append(chunk_item)

    return chunks


def load_documents() -> List[Dict[str, Any]]:
    ensure_default_documents()
    chunks: List[Dict[str, Any]] = []
    for path in DOCUMENTS_DIR.iterdir():
        if path.is_file():
            chunks.extend(_chunk_text(_read_file(path), path.name))
    return chunks


def _matches_metadata_filters(item_metadata: Dict[str, Any], filters: Dict[str, Any]) -> bool:
    for key, value in filters.items():
        if key not in item_metadata:
            return False
        item_value = item_metadata[key]
        if isinstance(value, list):
            if isinstance(item_value, list):
                if not any(v.lower() == iv.lower() for v in value for iv in item_value):
                    return False
            else:
                if not any(v.lower() == str(item_value).lower() for v in value):
                    return False
        else:
            if isinstance(item_value, list):
                if not any(str(item_value_value).lower() == str(value).lower() for item_value_value in item_value):
                    return False
            else:
                if str(item_value).lower() != str(value).lower():
                    return False
    return True


def _tokens(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _score(query: str, document: str) -> float:
    query_terms = _tokens(query)
    doc_terms = _tokens(document)
    if not query_terms or not doc_terms:
        return 0
    doc_counts = {term: doc_terms.count(term) for term in set(doc_terms)}
    return sum(doc_counts.get(term, 0) / math.sqrt(len(doc_terms)) for term in query_terms)


class BankingRAG:
    def __init__(self) -> None:
        self.documents = load_documents()
        self.collection = None
        self._init_chroma()

    def _init_chroma(self) -> None:
        if chromadb is None:
            return
        try:
            client = chromadb.PersistentClient(path=str(CHROMA_DIR))
            self.collection = client.get_or_create_collection(COLLECTION_NAME)
            current_count = self.collection.count()
            if current_count != len(self.documents):
                if current_count > 0:
                    self.collection.delete()
                if self.documents:
                    self.collection.add(
                        ids=[f"doc-{index}" for index, _ in enumerate(self.documents)],
                        documents=[item["text"] for item in self.documents],
                        metadatas=[item.get("metadata", {"source": item["source"]}) for item in self.documents],
                    )
        except Exception:
            self.collection = None

    def refresh(self) -> None:
        self.documents = load_documents()
        self._init_chroma()

    def search(self, query: str, top_k: int = 4, metadata_filter: Dict[str, Any] | None = None) -> List[Dict[str, Any]]:
        if not query or not query.strip():
            return []

        if self.collection is not None:
            try:
                query_kwargs: Dict[str, Any] = {"query_texts": [query], "n_results": top_k}
                if metadata_filter:
                    query_kwargs["where"] = metadata_filter
                result = self.collection.query(**query_kwargs)
                docs = result.get("documents", [[]])[0]
                metas = result.get("metadatas", [[]])[0]
                scored_docs = []
                for index, text in enumerate(docs):
                    if not text or not metas or index >= len(metas):
                        continue
                    meta = metas[index]
                    score = _score(query, text)
                    scored_docs.append((score, meta, text))
                scored_docs.sort(key=lambda item: item[0], reverse=True)
                if scored_docs and scored_docs[0][0] > 0:
                    return [
                        {"source": meta.get("source", "knowledge-base"), "text": text, "metadata": meta}
                        for _, meta, text in scored_docs[:top_k]
                    ]
                return [
                    {"source": metas[index].get("source", "knowledge-base"), "text": text, "metadata": metas[index]}
                    for index, text in enumerate(docs)
                    if text and metas and index < len(metas)
                ]
            except Exception:
                pass

        scored = []
        for item in self.documents:
            if metadata_filter and not _matches_metadata_filters(item.get("metadata", {}), metadata_filter):
                continue
            score = _score(query, item["text"])
            if score > 0:
                scored.append((score, item))

        if not scored:
            return []

        ranked = sorted(scored, key=lambda pair: pair[0], reverse=True)
        return [item for _, item in ranked[:top_k]]


rag_engine = BankingRAG()
