import math
import re
import zipfile
from collections import Counter   
from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.etree import ElementTree

try:
    import chromadb
except Exception:  # pragma: no cover - optional dependency fallback
    chromadb = None

try:
    from pypdf import PdfReader
except Exception:  # pragma: no cover - optional dependency fallback
    PdfReader = None

try:
    from docx import Document as DocxDocument
except Exception:  # pragma: no cover - optional dependency fallback
    DocxDocument = None


DOCUMENTS_DIR = Path(__file__).resolve().parent.parent / "documents"
CHROMA_DIR = Path(__file__).resolve().parent / "chroma_store"
COLLECTION_NAME = "banking_knowledge"
SUPPORTED_DOCUMENT_SUFFIXES = {".pdf", ".docx", ".txt", ".md", ".csv"}

# Core source files that contain the most authoritative information
CORE_SOURCES = {
    "faq.txt",
    "loan_policy.txt",
    "cards.txt",
    "investments.txt",
    "account_opening_kyc.txt",
    "savings_accounts.txt",
}

# Source boost multipliers - core documents get priority
SOURCE_BOOST = {
    "faq.txt": 1.5,
    "loan_policy.txt": 1.4,
    "cards.txt": 1.4,
    "investments.txt": 1.4,
    "account_opening_kyc.txt": 1.5,
    "savings_accounts.txt": 1.45,
    # Secondary documents get normal score
    "banking_products.txt": 1.0,
    "banking_products_additional.txt": 1.0,
    "loan_services.txt": 1.0,
    "loan_services_additional.txt": 1.0,
    "comprehensive_loans.txt": 1.0,
    "credit_card_knowledge.txt": 1.0,
    "savings_accounts.txt": 1.0,
    "digital_mobile_banking.txt": 1.0,
    "customer_support.txt": 1.0,
    "product_recommendations.txt": 1.0,
    "conversational_faqs.txt": 1.0,
    "banking_policies.txt": 1.0,
    # Default for unknown files
    "__default__": 0.9,
}

# Security/fraud related keywords for prioritization
SECURITY_KEYWORDS = {
    "fraud", "suspicious", "unauthorized", "hacked", "compromised",
    "stolen", "theft", "dispute", "scam", "phishing", "breach",
    "lock", "freeze", "block", "otp", "pin", "cvv", "password",
    "secure", "security", "alert", "alert", "report",
}

LOAN_KEYWORDS = {
    "loan", "loans", "home loan", "personal loan", "car loan", "education loan",
    "mortgage", "borrow", "borrowing", "lending", "emi", "interest",
    "eligibility", "eligible", "processing fee", "tenure", "prepayment",
    "foreclosure", "balance transfer",
}

CARD_KEYWORDS = {
    "card", "cards", "credit card", "debit card", "cashback", "rewards",
    "travel card", "premium card", "credit limit", "annual fee",
    "forex", "lounge", "concierge",
}

INVESTMENT_KEYWORDS = {
    "fd", "fixed deposit", "rd", "recurring deposit", "mutual fund",
    "savings", "investment", "invest", "returns", "interest rate",
    "deposit", "sip", "equity", "debt fund", "balanced fund",
}

FAQ_KEYWORDS = {
    "account", "open", "balance", "transfer", "neft", "rtgs", "imps",
    "minimum balance", "penalty", "charges", "fee", "alert",
    "statement", "passbook", "update", "profile", "kyc",
    "support", "customer", "helpline", "branch", "atm",
    "digital banking", "net banking", "mobile banking", "online",
}


def _get_source_boost(source: str) -> float:
    """Get boost multiplier for a document source."""
    return SOURCE_BOOST.get(source, SOURCE_BOOST.get("__default__", 0.9))


def _has_keyword(text: str, keyword: str) -> bool:
    text_lower = text.lower()
    keyword_lower = keyword.lower()
    if " " in keyword_lower:
        return keyword_lower in text_lower
    return bool(re.search(rf"\b{re.escape(keyword_lower)}\b", text_lower))


def _has_any_keyword(text: str, keywords: set[str]) -> bool:
    return any(_has_keyword(text, keyword) for keyword in keywords)


def _query_has_security_intent(query: str) -> bool:
    """Check if query is about security/fraud."""
    return _has_any_keyword(query, SECURITY_KEYWORDS)


def _query_has_loan_intent(query: str) -> bool:
    """Check if query is about loans."""
    return _has_any_keyword(query, LOAN_KEYWORDS)


def _query_has_card_intent(query: str) -> bool:
    """Check if query is about cards."""
    return _has_any_keyword(query, CARD_KEYWORDS)


def _query_has_investment_intent(query: str) -> bool:
    """Check if query is about investments."""
    return _has_any_keyword(query, INVESTMENT_KEYWORDS)


def _is_core_intent_query(query: str) -> Optional[str]:
    """Identify which core source should be prioritized, if any."""
    query_lower = query.lower()
    
    # Check security first (highest priority)
    if _query_has_security_intent(query_lower):
        return "faq.txt"

    is_account_query = _has_any_keyword(
        query_lower,
        {"account", "savings account", "saving account", "current account", "open account"},
    )
    is_document_query = _has_any_keyword(
        query_lower,
        {"document", "documents", "docs", "proof", "kyc", "required", "requirement"},
    )
    if is_account_query and is_document_query:
        if _has_any_keyword(query_lower, {"savings", "saving"}):
            return "savings_accounts.txt"
        return "account_opening_kyc.txt"

    if is_account_query and _has_any_keyword(query_lower, {"open", "opening", "apply", "application"}):
        return "account_opening_kyc.txt"
    
    # Check loan
    if _query_has_loan_intent(query_lower):
        return "loan_policy.txt"
    
    # Check cards
    if _query_has_card_intent(query_lower):
        return "cards.txt"
    
    # Check investments
    if _query_has_investment_intent(query_lower):
        return "investments.txt"
    
    # Check FAQ-related
    if _has_any_keyword(query_lower, FAQ_KEYWORDS):
        return "faq.txt"
    
    return None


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

Q: My card is stolen or lost. What should I do? A: Immediately block your card through the mobile app or call 24/7 support. The bank will issue a replacement card within 5-7 working days. You are not liable for unauthorized transactions after reporting the loss.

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
    if path.suffix.lower() == ".docx":
        if DocxDocument:
            document = DocxDocument(str(path))
            paragraph_text = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
            table_text = []
            for table in document.tables:
                for row in table.rows:
                    values = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if values:
                        table_text.append(" | ".join(values))
            return "\n".join([*paragraph_text, *table_text])
        try:
            with zipfile.ZipFile(path) as archive:
                xml_text = archive.read("word/document.xml")
            root = ElementTree.fromstring(xml_text)
            namespace = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            paragraphs = []
            for paragraph in root.findall(".//w:p", namespace):
                text = "".join(node.text or "" for node in paragraph.findall(".//w:t", namespace)).strip()
                if text:
                    paragraphs.append(text)
            return "\n".join(paragraphs)
        except Exception:
            return ""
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
        if path.is_file() and path.suffix.lower() in SUPPORTED_DOCUMENT_SUFFIXES:
            text = _read_file(path)
            if text.strip():
                chunks.extend(_chunk_text(text, path.name))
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
    """Extract meaningful tokens from text."""
    return re.findall(r"[a-z0-9]+(?:['][a-z]+)?", text.lower())


def _normalize_query(query: str) -> str:
    """Correct a small set of common chat typos before retrieval."""
    replacements = {
        "teh": "the",
        "documnts": "documents",
        "documentst": "documents",
        "douments": "documents",
        "requied": "required",
        "requried": "required",
        "proeprly": "properly",
    }
    return " ".join(replacements.get(token, token) for token in _tokens(query))


def _score_bm25_like(query: str, document: str, avg_doc_len: float, idf_map: Dict[str, float], k1: float = 1.5, b: float = 0.75) -> float:
    """BM25-inspired scoring for better relevance ranking."""
    query_terms = _tokens(query)
    doc_terms = _tokens(document)
    if not query_terms or not doc_terms:
        return 0
    doc_len = len(doc_terms)
    doc_counts = Counter(doc_terms)

    score = 0.0
    query_term_count = len(set(query_terms))
    matched_terms = 0
    
    for term in set(query_terms):
        tf = doc_counts.get(term, 0)
        if tf == 0:
            continue
        matched_terms += 1
        idf = idf_map.get(term, 0.5)
        # BM25 term frequency normalization with higher k1 for better sensitivity
        tf_norm = (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * (doc_len / avg_doc_len)))
        score += idf * tf_norm
    
    # Penalty if query has many terms but document matches few
    if query_term_count > 0:
        match_ratio = matched_terms / query_term_count
        score *= (0.7 + 0.3 * match_ratio)  # Documents must match at least 70% of query terms

    # Bonus for exact phrase matches (increased weight)
    query_phrases = re.findall(r'"([^"]+)"', query)
    for phrase in query_phrases:
        if phrase.lower() in document.lower():
            score += len(phrase) * 0.05
    
    # Bonus for multiple term matches
    score += matched_terms * 0.1

    return max(score, 0)


class BankingRAG:
    def __init__(self) -> None:
        self.documents = load_documents()
        self.collection = None
        self._avg_doc_len = 0.0
        self._idf_map: Dict[str, float] = {}
        self._build_index()
        self._init_chroma()

    def _build_index(self) -> None:
        """Build TF-IDF index for BM25 scoring."""
        self._avg_doc_len = 0.0
        self._idf_map = {}
        if not self.documents:
            return
        doc_term_counts: List[Counter] = []
        total_docs = len(self.documents)
        doc_freq: Counter = Counter()

        for item in self.documents:
            terms = _tokens(item["text"])
            doc_term_counts.append(Counter(terms))
            doc_len = len(terms)
            self._avg_doc_len += doc_len
            for term in set(terms):
                doc_freq[term] += 1

        self._avg_doc_len = self._avg_doc_len / total_docs if total_docs > 0 else 1.0

        # Compute IDF for each term
        for term, df in doc_freq.items():
            self._idf_map[term] = math.log((total_docs - df + 0.5) / (df + 0.5) + 1.0)

    def _init_chroma(self) -> None:
        if chromadb is None:
            return
        try:
            client = chromadb.PersistentClient(path=str(CHROMA_DIR))
            self.collection = client.get_or_create_collection(COLLECTION_NAME)
            current_count = self.collection.count()
            if current_count != len(self.documents):
                if current_count > 0:
                    client.delete_collection(COLLECTION_NAME)
                    self.collection = client.get_or_create_collection(COLLECTION_NAME)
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
        self._build_index()
        self._init_chroma()

    def _expand_query(self, query: str) -> str:
        """Expand query with better synonyms and context for improved retrieval."""
        synonyms = {
            "loan": "lending credit borrow loans home personal car education mortgage",
            "home": "house property mortgage real estate",
            "personal": "individual unsecured",
            "card": "credit debit cashback rewards travel premium visa mastercard",
            "credit": "card loans eligibility score rating",
            "cashback": "rewards points cash back rebate",
            "travel": "lounge flight hotel airport benefits",
            "premium": "luxury exclusive concierge",
            "fd": "fixed deposit savings investment returns",
            "rd": "recurring deposit systematic savings monthly",
            "savings": "account interest deposit investment secure",
            "mutual": "fund investment equity debt balanced sip",
            "fraud": "unauthorized suspicious theft scam phishing compromise breach",
            "transfer": "neft rtgs imps payment upi transaction",
            "emi": "installment repayment monthly loan tenure",
            "interest": "rate percentage p.a annual charges",
            "fee": "charges penalty cost annual renewal",
            "document": "proof identity income employment kyc papers",
            "documents": "document proof identity address income employment kyc papers",
            "eligibility": "criteria requirements age income employment",
            "stolen": "lost theft unauthorized blocked reported",
            "compromised": "hacked breach security risk alert",
            "account": "opening deposit withdrawal balance statement",
            "support": "help customer service contact helpline branch",
            "apply": "application approval process online form",
        }
        
        query = _normalize_query(query)
        query_lower = query.lower()
        tokens = _tokens(query_lower)
        
        # Start with original query
        expanded = [query]
        
        # Add relevant synonyms for matched tokens
        for token in tokens:
            if token in synonyms:
                expanded.append(synonyms[token])
        
        # Append important contextual terms based on detected intent
        if _query_has_security_intent(query_lower):
            expanded.append("fraud security alert report dispute unauthorized suspicious")
        elif _query_has_loan_intent(query_lower):
            expanded.append("loan eligibility interest rate emi tenure documents approval")
        elif _query_has_card_intent(query_lower):
            expanded.append("credit card cashback rewards benefits annual fee eligibility")
        elif _query_has_investment_intent(query_lower):
            expanded.append("investment fixed deposit recurring fund returns interest rate safety")
        else:
            expanded.append("banking account support digital help information")
        
        # Remove duplicates while preserving order
        seen = set()
        expanded_unique = []
        for item in expanded:
            if item not in seen:
                seen.add(item)
                expanded_unique.append(item)
        
        return " ".join(expanded_unique)

    def _search_core_sources_directly(self, query: str) -> List[Dict[str, Any]]:
        """Directly search core source documents for relevant content.
        This ensures core banking data is always considered."""
        query = _normalize_query(query)
        query_lower = query.lower()
        results = []
        
        # Determine which core source to prioritize
        core_source = _is_core_intent_query(query_lower)
        
        # If no specific core source detected, search across all core sources
        sources_to_search = [core_source] if core_source else list(CORE_SOURCES)
        account_document_intent = (
            _has_any_keyword(query_lower, {"account", "savings account", "saving account"})
            and _has_any_keyword(query_lower, {"document", "documents", "proof", "kyc", "required"})
        )
        
        for item in self.documents:
            source = item.get("source", "")
            if source in sources_to_search:
                score = _score_bm25_like(query, item["text"], self._avg_doc_len, self._idf_map)
                if score > 0.5:  # Only include results with minimum relevance
                    boost = SOURCE_BOOST.get(source, 1.2)
                    text_lower = item["text"].lower()
                    if account_document_intent:
                        if "required documents for opening:" in text_lower:
                            score += 12
                        elif "individual kyc documents" in text_lower:
                            score += 10
                    # Extra boost if it's the primary source
                    if core_source and source == core_source:
                        boost *= 1.5
                    results.append((score * boost, item))
        
        # Sort by score descending
        results.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in results[:6]]

    def search(self, query: str, top_k: int = 6, metadata_filter: Dict[str, Any] | None = None) -> List[Dict[str, Any]]:
        if not query or not query.strip():
            return []

        # Expand query with better synonyms
        expanded_query = self._expand_query(query)

        # First, try to get core source results directly (highest relevance)
        core_results = self._search_core_sources_directly(query)
        
        # Collect all candidate results
        all_scored: List[tuple[float, Dict[str, Any]]] = []
        seen_candidates = set()

        def add_candidate(score: float, meta: Dict[str, Any], text: str) -> None:
            source = meta.get("source", "knowledge-base")
            key = (source, " ".join(text.split())[:240])
            if score <= 0.1 or key in seen_candidates:  # Increased minimum threshold
                return
            seen_candidates.add(key)
            all_scored.append((score, meta, text))

        # Try Chroma vector search
        if self.collection is not None:
            try:
                query_kwargs: Dict[str, Any] = {"query_texts": [expanded_query], "n_results": max(top_k * 4, 20)}
                if metadata_filter:
                    query_kwargs["where"] = metadata_filter
                result = self.collection.query(**query_kwargs)
                docs = result.get("documents", [[]])[0]
                metas = result.get("metadatas", [[]])[0]
                for index, text in enumerate(docs):
                    if not text or not metas or index >= len(metas):
                        continue
                    meta = metas[index]
                    source = meta.get("source", "knowledge-base")
                    boost = _get_source_boost(source)
                    score = _score_bm25_like(expanded_query, text, self._avg_doc_len, self._idf_map) * boost
                    add_candidate(score, meta, text)
            except Exception:
                pass

        # Also search all documents with BM25
        for item in self.documents:
            if metadata_filter and not _matches_metadata_filters(item.get("metadata", {}), metadata_filter):
                continue
            source = item.get("source", "")
            boost = _get_source_boost(source)
            score = _score_bm25_like(expanded_query, item["text"], self._avg_doc_len, self._idf_map) * boost
            add_candidate(score, item.get("metadata", {"source": source}), item["text"])

        if not all_scored and not core_results:
            return []

        # Sort by score descending
        all_scored.sort(key=lambda item: item[0], reverse=True)
        
        # Build final results with core sources taking priority
        final_results = []
        source_counts: Dict[str, int] = {}
        used_texts = set()
        
        # Add core results first (they are the most authoritative)
        for item in core_results:
            source = item.get("source", "")
            text_key = (source, " ".join(item.get("text", "").split())[:240])
            if text_key not in used_texts and len(final_results) < top_k:
                final_results.append(item)
                used_texts.add(text_key)
                source_counts[source] = source_counts.get(source, 0) + 1
        
        # Then add from scored results, preferring high-score items
        for score, meta, text in all_scored:
            if len(final_results) >= top_k:
                break
            source = meta.get("source", "knowledge-base")
            text_key = (source, " ".join(text.split())[:240])
            if text_key in used_texts:
                continue
            # Allow up to 3 results from core sources, 2 from others
            max_from_source = 3 if source in CORE_SOURCES else 2
            if source_counts.get(source, 0) >= max_from_source:
                continue
            final_results.append({
                "source": source,
                "text": text,
                "metadata": meta,
            })
            used_texts.add(text_key)
            source_counts[source] = source_counts.get(source, 0) + 1
        
        return final_results[:top_k]

rag_engine = BankingRAG()
