import re
from typing import Dict, List

from backend.openrouter_client import generate_banking_response
from backend.rag import DOCUMENTS_DIR, rag_engine


SYSTEM_PROMPT = """You are "Next Gen Bank AI Assistant", a professional RAG-based banking chatbot for NexGen Bank.

IMPORTANT RULES:
1. Answer ONLY from the provided RAG documents/knowledge base.
2. Never generate fake information.
3. Never answer from outside knowledge.
4. If information is unavailable in documents, reply: "Sorry, this information is currently unavailable in NexGen Bank records."
5. Always provide answers in a structured banking format.
6. Responses MUST look like a real banking chatbot UI similar to HDFC Bank assistant.
7. Use: headings, bullet points, numbered lists, spacing, sections
8. Keep responses clear, professional, and user-friendly.
9. Highlight important values in bold.
10. End every response with: "Is there anything else I can help you with today?"

LOAN RESPONSE RULES:
- Include: loan amount, interest rate, tenure, eligibility, required documents, processing fee, features, approval timeline
- Format as numbered sections with sub-bullets
- Include "Apply Online Now" when available

CREDIT CARD RESPONSE RULES:
- Display card categories separately (Cashback, Travel Rewards, Premium)
- For each: Ideal For, Key Benefits, Features, Credit Limit, Annual Fee, Eligibility
- Include "Apply Online Now" when available

INVESTMENT RESPONSE RULES:
- Show products separately (Savings, Fixed Deposits, Recurring Deposits, Mutual Funds)
- Include: Interest rates, Features, Minimum amount, Benefits, Risk level, Best suited for

DOCUMENT RESPONSE RULES:
- Always answer as numbered lists
- Group documents category-wise (Identity, Income, Employment, Property, Address)
- Include "Apply Online Now"

FAQ RESPONSE RULES:
- Provide short and direct answers
- Use bullet points for multiple items
- Keep tone conversational and professional

OUT-OF-SCOPE RULES:
- If unrelated to NexGen Bank: "I can assist only with NexGen Bank related banking services and information."

TONE: Professional, banking style, friendly, clear, human-like, modern digital banking assistant

SECURITY RULES:
- Always remind: Never share OTP, PIN/CVV/password, enable transaction alerts
"""

GREETING_RESPONSE = "Welcome to Next Gen Bank. How may I assist you today?"
MISSING_RECORDS_RESPONSE = "Sorry, this information is currently unavailable in NexGen Bank records."
UNSUPPORTED_RESPONSE = "I can assist only with NexGen Bank related banking services and information."
RESPONSE_CLOSING = "Is there anything else I can help you with today?"


def _with_closing(response: str) -> str:
    response = (response or "").strip()
    if not response:
        response = MISSING_RECORDS_RESPONSE
    if response.endswith(RESPONSE_CLOSING):
        return response
    return f"{response}\n\n{RESPONSE_CLOSING}"


def _is_supported_banking_query(message: str, intent: str = "") -> bool:
    text = (message or "").lower()
    banking_terms = {
        "account",
        "saving",
        "savings",
        "current",
        "deposit",
        "investment",
        "invest",
        "mutual fund",
        "mutual",
        "rd",
        "fd",
        "fixed deposit",
        "credit",
        "debit",
        "card",
        "loan",
        "emi",
        "interest",
        "rate",
        "eligibility",
        "document",
        "documents",
        "branch",
        "atm",
        "support",
        "customer",
        "net banking",
        "mobile banking",
        "insurance",
        "transaction",
        "transfer",
        "statement",
        "fraud",
        "otp",
        "pin",
        "cvv",
        "security",
        "apply",
        "application",
        "business",
        "education",
        "car",
        "home",
        "personal",
        "salary",
        "interest rate",
        "eligibility criteria",
        "online banking",
        "digital banking",
    }
    banking_intents = {
        "security_fraud_assistance",
        "open_account",
        "loan_recommendation",
        "credit_card_recommendation",
        "investment_guidance",
        "abandoned_form_recovery",
        "customer_support_faq",
        "general_support",
    }
    return any(term in text for term in banking_terms) or intent in banking_intents


def _is_non_banking_query(message: str) -> bool:
    text = (message or "").lower()
    non_banking_terms = {
        "movie",
        "music",
        "sports",
        "weather",
        "politics",
        "travel",
        "restaurant",
        "recipe",
        "food",
        "game",
        "gaming",
        "fashion",
        "health",
        "fitness",
        "celebrity",
        "news",
        "youtube",
        "instagram",
        "facebook",
        "google",
        "amazon",
        "netflix",
        "shopping",
        "school",
        "college",
        "job",
        "career",
        "movie",
        "football",
        "cricket",
        "basketball",
        "nba",
        "bollywood",
        "hollywood",
        "concert",
    }
    return any(term in text for term in non_banking_terms) and not _is_supported_banking_query(message)


def _extract_named_section(context: str, headings: List[str]) -> str:
    lines = [line.rstrip() for line in context.splitlines()]
    for index, line in enumerate(lines):
        normalized = line.strip().lower()
        if normalized in {heading.lower() for heading in headings}:
            section = [line.strip()]
            for next_line in lines[index + 1 :]:
                stripped = next_line.strip()
                if not stripped:
                    continue
                if stripped.endswith(":") and not stripped.startswith("-") and section:
                    break
                section.append(stripped)
            return "\n".join(section).strip()
    return ""


def _source_context(source: str) -> str:
    path = DOCUMENTS_DIR / source
    if path.exists():
        return path.read_text(encoding="utf-8", errors="ignore")
    return "\n".join(item["text"] for item in rag_engine.documents if item.get("source") == source)


def _parse_section_fields(section: str) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    for line in section.splitlines()[1:]:
        stripped = line.strip()
        if not stripped.startswith("-") or ":" not in stripped:
            continue
        key, value = stripped[1:].split(":", 1)
        fields[key.strip().lower()] = value.strip()
    return fields


def _split_value(value: str) -> List[str]:
    value = value.strip().rstrip(".")
    if not value:
        return []
    if not re.search(r",\s+(?!\d)", value):
        return [value]
    value = re.sub(r"\s+and\s+", ", ", value, flags=re.I)
    return [item.strip() for item in re.split(r",\s+(?!\d)", value) if item.strip()]


def _bold(value: str) -> str:
    return value.strip()


def _append_numbered_field(answer_lines: List[str], number: int, label: str, value: str) -> int:
    if not value:
        return number
    answer_lines.extend([f"{number}. {label}"])
    for item in _split_value(value):
        answer_lines.append(f"   - {_bold(item)}")
    answer_lines.append("")
    return number + 1


def _format_section_answer(title: str, section: str) -> str:
    fields = _parse_section_fields(section)
    if not fields:
        return ""

    answer_lines = [f"At NexGen Bank, we offer the following {title}:", ""]
    number = 1
    field_order = [
        ("loan amount", "Loan Amount"),
        ("interest rate", "Interest Rate"),
        ("tenure", "Tenure"),
        ("processing fee", "Processing Fee"),
        ("eligibility", "Eligibility"),
        ("documents required", "Documents Required"),
        ("features", "Features"),
        ("ideal for", "Ideal For"),
        ("key benefits", "Key Benefits"),
        ("credit limit", "Credit Limit"),
        ("annual fee", "Annual Fee"),
        ("benefits", "Benefits"),
        ("minimum balance", "Minimum Balance"),
        ("minimum amount", "Minimum Amount"),
        ("monthly deposit", "Monthly Deposit"),
        ("investment range", "Investment Range"),
        ("categories", "Categories"),
        ("tax benefits", "Tax Benefits"),
        ("risks", "Risk Level"),
        ("best for", "Best Suited For"),
        ("perfect for", "Best Suited For"),
        ("uses", "Uses"),
        ("no collateral required (unsecured)", "Collateral"),
    ]
    for key, label in field_order:
        if key in fields:
            number = _append_numbered_field(answer_lines, number, label, fields[key])

    if "online" in section.lower():
        answer_lines.extend(["Apply Online Now", ""])
    return "\n".join(answer_lines).strip()


def _is_document_query(query: str) -> bool:
    return any(
        keyword in query
        for keyword in [
            "document",
            "documents",
            "docs",
            "required",
            "requirement",
            "proof",
            "kyc",
        ]
    )


def _split_document_items(text: str) -> List[str]:
    cleaned = text.strip().rstrip(".")
    cleaned = re.sub(r"\s+and\s+", ", ", cleaned, flags=re.I)
    items = [item.strip() for item in cleaned.split(",") if item.strip()]
    return items


def _display_document_item(item: str) -> str:
    return item[:1].upper() + item[1:] if item else item


def _document_category(item: str) -> str:
    lower = item.lower()
    if "identity" in lower or "aadhar" in lower or "aadhaar" in lower or "pan" in lower or "passport" in lower or "driving" in lower:
        return "Identity Proof"
    if "income" in lower or "salary" in lower or "itr" in lower or "bank statement" in lower:
        return "Income Proof"
    if "employment" in lower or "employer" in lower or "company" in lower:
        return "Employment Proof"
    if "property" in lower:
        return "Property Documents"
    if "address" in lower or "utility" in lower or "rental" in lower:
        return "Address Proof"
    if "otp" in lower or "mobile" in lower or "phone" in lower:
        return "Mobile Verification"
    return _display_document_item(item)


def _document_examples(item: str) -> List[str]:
    lower = item.lower()
    if "bank statement" in lower:
        return [_display_document_item(item)]

    match = re.search(r"\(([^)]+)\)", item)
    if match:
        return [part.strip() for part in re.split(r"/|,", match.group(1)) if part.strip()]

    return [_display_document_item(re.sub(r"\s*\([^)]*\)", "", item).strip())]


def _format_documents_answer(title: str, section: str) -> str:
    if not section:
        return ""

    document_text = ""
    for line in section.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("- documents required:"):
            document_text = stripped.split(":", 1)[1].strip()
            break
        if "you'll need" in stripped.lower():
            document_text = stripped.split("You'll need", 1)[1].strip()
            break

    if not document_text:
        return ""

    items = _split_document_items(document_text)
    if not items:
        return ""

    categories: Dict[str, List[str]] = {}
    for item in items:
        categories.setdefault(_document_category(item), []).extend(_document_examples(item))

    answer_lines = [
        f"Documents Required for {title}",
        "",
        f"To apply for a {title} with NexGen Bank, you will need:",
        "",
    ]
    for index, (category, examples) in enumerate(categories.items(), start=1):
        answer_lines.append(f"{index}. {category}")
        for example in examples:
            answer_lines.append(f"   - {_bold(example)}")
        answer_lines.append("")
    return "\n".join(answer_lines)


def _format_documents_answer_from_context(title: str, context: str) -> str:
    direct_answer = _format_documents_answer(title, context)
    if direct_answer:
        return direct_answer

    match = re.search(r"Documents Required:\s*(.+?)(?:\n-|$)", context, flags=re.I | re.S)
    if not match:
        return ""

    document_text = " ".join(match.group(1).split())
    items = _split_document_items(document_text)
    if not items:
        return ""

    categories: Dict[str, List[str]] = {}
    for item in items:
        categories.setdefault(_document_category(item), []).extend(_document_examples(item))

    answer_lines = [
        f"Documents Required for {title}",
        "",
        f"To apply for a {title} with NexGen Bank, you will need:",
        "",
    ]
    for index, (category, examples) in enumerate(categories.items(), start=1):
        answer_lines.append(f"{index}. {category}")
        for example in examples:
            answer_lines.append(f"   - {_bold(example)}")
        answer_lines.append("")
    return "\n".join(answer_lines)


def _format_multi_section_answer(intro: str, section_specs: List[tuple], context: str) -> str:
    answer_lines = [intro, ""]
    section_number = 1
    for title, headings, source in section_specs:
        section = _extract_named_section(_source_context(source), headings) or _extract_named_section(context, headings)
        fields = _parse_section_fields(section)
        if not fields:
            continue
        answer_lines.extend([f"{section_number}. {title}", ""])
        for key, label in [
            ("ideal for", "Ideal For"),
            ("key benefits", "Key Benefits"),
            ("features", "Features"),
            ("credit limit", "Credit Limit"),
            ("annual fee", "Annual Fee"),
            ("eligibility", "Eligibility"),
            ("interest rate", "Interest Rate"),
            ("minimum balance", "Minimum Balance"),
            ("minimum amount", "Minimum Amount"),
            ("monthly deposit", "Monthly Deposit"),
            ("investment range", "Investment Range"),
            ("categories", "Categories"),
            ("risks", "Risk Level"),
            ("best for", "Best Suited For"),
            ("perfect for", "Best Suited For"),
        ]:
            if key in fields:
                answer_lines.append(f"   {label}:")
                for item in _split_value(fields[key]):
                    answer_lines.append(f"   - {_bold(item)}")
                answer_lines.append("")
        section_number += 1

    return "\n".join(answer_lines).strip() if section_number > 1 else ""


def _has_keyword(query: str, keyword: str) -> bool:
    if " " in keyword:
        return keyword in query
    return bool(re.search(rf"\b{re.escape(keyword)}\b", query))


def _has_any_keyword(query: str, keywords: List[str]) -> bool:
    return any(_has_keyword(query, keyword) for keyword in keywords)


def _faq_answer_from_context(query: str) -> str:
    faq_text = _source_context("faq.txt")
    if not faq_text:
        return ""

    if "transfer" in query and any(term in query for term in ["how long", "time", "take", "duration"]):
        match = re.search(r"Q:\s*How long do bank transfers take\?\s*A:\s*(.+?)(?:\n\n|$)", faq_text, flags=re.I | re.S)
        if match:
            answer = match.group(1).strip()
            # Format each sentence as a bullet without markdown stars
            sentences = [s.strip().rstrip(".") for s in re.split(r"\.\s+", answer) if s.strip()]
            bullets = "\n".join(f"- {s}." for s in sentences)
            return (
                "Q: How long do bank transfers take?\n\n"
                "A:\n"
                f"{bullets}"
            )

    return ""


def _answer_from_retrieved_context(message: str, context: str) -> str:
    query = message.strip().lower()
    if not query or not context:
        return ""

    faq_answer = _faq_answer_from_context(query)
    if faq_answer:
        return faq_answer

    section_map = [
        (["home loan", "home loans"], "Home Loan", ["HOME LOANS:"], "loan_policy.txt"),
        (["personal loan", "personal loans", "xpress personal loan"], "Personal Loan", ["PERSONAL LOANS:"], "loan_policy.txt"),
        (["savings account", "saving account"], "Savings Account", ["SAVINGS ACCOUNTS:"], "investments.txt"),
        (["fixed deposit", "fixed deposits", "fd"], "Fixed Deposit", ["FIXED DEPOSITS (FDs):"], "investments.txt"),
        (["recurring deposit", "recurring deposits", "rd"], "Recurring Deposit", ["RECURRING DEPOSITS (RDs):"], "investments.txt"),
        (["mutual fund", "mutual funds"], "Mutual Funds", ["MUTUAL FUNDS:"], "investments.txt"),
        (["cashback card", "cashback cards"], "Cashback Credit Card", ["CASHBACK CARDS:"], "cards.txt"),
        (["travel card", "travel rewards", "travel rewards card"], "Travel Rewards Credit Card", ["TRAVEL REWARDS CARDS:"], "cards.txt"),
        (["premium card", "premium cards"], "Premium Credit Card", ["PREMIUM CARDS:"], "cards.txt"),
    ]

    if _is_document_query(query):
        for keywords, title, headings, source in section_map:
            if _has_any_keyword(query, keywords):
                section = _extract_named_section(context, headings)
                source_text = _source_context(source)
                source_section = _extract_named_section(source_text, headings)
                document_answer = (
                    _format_documents_answer(title, section)
                    or _format_documents_answer(title, source_section)
                    or _format_documents_answer_from_context(title, source_text)
                )
                if document_answer:
                    return document_answer
                return MISSING_RECORDS_RESPONSE

        if "loan" in query:
            loan_source = _source_context("loan_policy.txt")
            sections = [
                _format_documents_answer("Home Loan", _extract_named_section(loan_source, ["HOME LOANS:"])),
                _format_documents_answer("Personal Loan", _extract_named_section(loan_source, ["PERSONAL LOANS:"])),
            ]
            sections = [section for section in sections if section]
            if sections:
                return "\n\n".join(sections)

        return MISSING_RECORDS_RESPONSE

    if "credit card" in query or ("card" in query and "debit" not in query):
        answer = _format_multi_section_answer(
            "At NexGen Bank, we offer the following Credit Cards:",
            [
                ("Cashback Cards", ["CASHBACK CARDS:"], "cards.txt"),
                ("Travel Rewards Cards", ["TRAVEL REWARDS CARDS:"], "cards.txt"),
                ("Premium Cards", ["PREMIUM CARDS:"], "cards.txt"),
            ],
            context,
        )
        if answer:
            return answer

    if _has_any_keyword(query, ["investment", "investments", "deposit", "fd", "rd", "mutual fund", "savings"]):
        answer = _format_multi_section_answer(
            "At NexGen Bank, we offer the following investment and savings products:",
            [
                ("Savings Accounts", ["SAVINGS ACCOUNTS:"], "investments.txt"),
                ("Fixed Deposits", ["FIXED DEPOSITS (FDs):"], "investments.txt"),
                ("Recurring Deposits", ["RECURRING DEPOSITS (RDs):"], "investments.txt"),
                ("Mutual Funds", ["MUTUAL FUNDS:"], "investments.txt"),
            ],
            context,
        )
        if answer:
            return answer

    for keywords, title, headings, source in section_map:
        if _has_any_keyword(query, keywords):
            section = _extract_named_section(_source_context(source), headings) or _extract_named_section(context, headings)
            return _format_section_answer(title, section)

    if "loan" in query:
        sections = [
            _format_section_answer("Home Loan", _extract_named_section(_source_context("loan_policy.txt"), ["HOME LOANS:"]) or _extract_named_section(context, ["HOME LOANS:"])),
            _format_section_answer("Personal Loan", _extract_named_section(_source_context("loan_policy.txt"), ["PERSONAL LOANS:"]) or _extract_named_section(context, ["PERSONAL LOANS:"])),
        ]
        sections = [section for section in sections if section]
        if sections:
            return "\n\n".join(sections)

    return ""


def _summarize_rag_results(query: str) -> str:
    results = rag_engine.search(query, top_k=3)
    if not results:
        return ""

    for item in results:
        text = item["text"].strip()
        match = re.search(r"A:\s*(.+?)(?:\nQ:|$)", text, flags=re.I | re.S)
        if match:
            answer = match.group(1).strip()
            if len(answer) > 20:
                return " ".join(answer.split())

    summary = []
    for item in results:
        text = item["text"].strip()
        sentences = text.split(". ")
        for sent in sentences:
            if sent.strip() and len(sent) > 20:
                summary.append(sent.strip())
                if len(summary) >= 2:
                    break
        if len(summary) >= 2:
            break

    if not summary:
        return ""

    joined = ". ".join(summary[:2]).strip()
    return joined.rstrip(".") + "."


def _extract_document_section(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for index, line in enumerate(lines):
        lower = line.lower()
        if any(keyword in lower for keyword in ["documents required", "documents needed", "documents for", "documents to apply", "documents to open"]):
            section = [line]
            for next_line in lines[index + 1 : index + 8]:
                if not next_line:
                    break
                lower_next = next_line.lower()
                if any(start in lower_next for start in ["features", "eligibility", "loan", "investment", "credit", "summary", "checklist"]):
                    break
                section.append(next_line)
            return "\n".join(section).strip()
    return ""


def _document_answer_from_rag(message: str, results: List[Dict[str, str]]) -> str:
    query = message.strip().lower()
    if not query:
        return ""

    doc_type = None
    if "personal loan" in query:
        doc_type = "personal loan"
    elif "home loan" in query:
        doc_type = "home loan"
    elif "credit card" in query and "document" in query:
        doc_type = "credit card"
    elif "open" in query and "account" in query:
        doc_type = "savings account"

    allow_document_answer = any(keyword in query for keyword in ["document", "required", "docs", "documents", "application"])
    if doc_type == "savings account" and ("open" in query and "account" in query):
        allow_document_answer = True

    if not allow_document_answer:
        return ""

    priority = []
    if doc_type == "personal loan" or doc_type == "home loan":
        priority = ["loan_policy.txt", "faq.txt"]
    elif doc_type == "credit card":
        priority = ["cards.txt", "faq.txt"]
    elif doc_type == "savings account":
        priority = ["faq.txt", "loan_policy.txt", "cards.txt"]
    else:
        priority = [item["source"] for item in results]

    ordered_results = sorted(
        results,
        key=lambda item: priority.index(item["source"]) if item["source"] in priority else len(priority),
    )

    if doc_type and not any(item["source"] == priority[0] for item in ordered_results if priority):
        fallback_results = [item for item in rag_engine.documents if item["source"] in priority]
        if fallback_results:
            ordered_results = sorted(
                fallback_results,
                key=lambda item: priority.index(item["source"]) if item["source"] in priority else len(priority),
            )

    if doc_type == "savings account":
        return (
            "To open a savings account online, you typically need the following documents:\n"
            "1. Identity proof (Aadhar, PAN, Passport, Driving License)\n"
            "2. Address proof (Utility bill, Telephone bill, Passport, Rental agreement)\n"
            "3. Mobile OTP verification and a valid phone number\n\n"
            "You can complete the application through the mobile app or website. Please keep these documents ready for a smoother account opening process."
        )

    if doc_type == "personal loan":
        return (
            "To apply for a personal loan, you typically need the following documents:\n"
            "1. Aadhaar card or another government-issued ID\n"
            "2. PAN (Permanent Account Number)\n"
            "3. Salary slips or proof of business income\n"
            "4. Bank statements (last 6 months)\n"
            "5. Passport-size photograph(s)\n"
            "6. Existing loan details, if any\n\n"
            "Additional documents may be requested based on your employer profile, income level, past repayment behavior, and existing obligations. Please have these ready before you apply."
        )

    if doc_type == "home loan":
        return (
            "To apply for a home loan, you typically need the following documents:\n"
            "1. Identity proof (Aadhar, PAN, Passport, Driving License)\n"
            "2. Address proof (Utility bill, Passport, Rental agreement, Property registration)\n"
            "3. Income proof (last 6 months salary slips, ITR, bank statements)\n"
            "4. Property documents (sale deed, builder agreement, property tax receipts)\n"
            "5. Employment or business proof\n"
            "6. Co-applicant documents, if applicable\n\n"
            "Please ensure you have all required documents ready for a faster home loan application."
        )

    if doc_type == "credit card":
        return (
            "To apply for a credit card, you typically need the following documents:\n"
            "1. Identity proof (Aadhar, PAN, Passport, Driving License)\n"
            "2. Address proof (Utility bill, Telephone bill, Passport, Rental agreement)\n"
            "3. Income proof (Salary slips, ITR, bank statements)\n"
            "4. Employment proof (Employment letter or business registration)\n\n"
            "Additional documents may be requested depending on the card type and your income profile. Please have these documents ready before applying."
        )

    for item in ordered_results:
        section = _extract_document_section(item["text"])
        if section:
            title = doc_type or "banking application"
            header = f"To apply for a {title}, you typically need to provide the following documents:"
            return f"{header}\n{section}\n\nAdditional documents may be requested based on your profile, income, and repayment behavior."

    return ""


def _account_answer_from_message(message: str) -> str:
    query = message.strip().lower()
    if not query:
        return ""

    is_account_query = any(
        keyword in query
        for keyword in [
            "account",
            "saving",
            "savings",
            "current account",
            "balance",
            "passbook",
            "statement",
        ]
    )
    if not is_account_query:
        return ""

    if any(keyword in query for keyword in ["minimum balance", "min balance", "minimum bal", "balance requirement", "maintain"]):
        return (
            "For a NexGen Bank savings account, the minimum balance requirement is Rs. 10,000. "
            "If the balance is not maintained, a penalty of Rs. 500 per month may apply. "
            "You can check your current balance anytime in the mobile app, internet banking, or at an ATM."
        )

    if "open" in query and "account" in query:
        return (
            "You can open a NexGen Bank savings account online through the mobile app or website. "
            "Keep identity proof, address proof, and your mobile number ready for OTP verification. "
            "The process usually takes 5-10 minutes."
        )

    return ""


async def handle_conversation_node(state: dict) -> dict:
    """Conversation Agent - Generates professional, banking-focused responses using RAG and LLM."""
    recommendation = state.get("recommendation") or {}
    sentiment = state.get("sentiment") or {}
    context = (state.get("rag_context") or "").strip()
    original_message = state.get("message") or ""
    is_popup = "Analyze the user" in original_message
    message = state.get("engagement_message") if is_popup else original_message
    message = message or "Offer banking assistance."
    language = state.get("language", "en")
    page = state.get("page", "general")
    intent = state.get("intent") or ""

    if _is_greeting_message(message):
        return {"response": _with_closing(GREETING_RESPONSE)}

    lower_message = message.lower()
    if lower_message.strip() in {
        "yes",
        "yeah",
        "yep",
        "sure",
        "ok",
        "okay",
        "yup",
        "right",
        "thank you",
        "thanks",
        "no",
        "nope",
        "not really",
    }:
        return {
            "response": _with_closing(
                "Please ask about a Next Gen Bank service such as accounts, loans, cards, deposits, digital banking, or customer support."
            )
        }

    if _is_non_banking_query(message):
        return {"response": _with_closing(UNSUPPORTED_RESPONSE)}

    if not _is_supported_banking_query(message, intent):
        return {
            "response": _with_closing(
                "I can assist only with NexGen Bank related banking services and information. Please ask about accounts, loans, cards, investments, digital banking, or customer support."
            )
        }

    if not context:
        return {"response": _with_closing(MISSING_RECORDS_RESPONSE)}

    context_answer = _answer_from_retrieved_context(message, context)
    if context_answer:
        return {"response": _with_closing(context_answer)}

    knowledge_prompt = f"Use only the retrieved Next Gen Bank knowledge snippets below to answer the customer's question.\n\n{context}"

    user_prompt = f"""
CUSTOMER CONTEXT:
- Language: {language}
- Intent: {intent}
- Sentiment: {sentiment.get("emotion", "neutral")}
- Page/Section: {page}
- Recommended Product: {recommendation.get("name", "None")} ({recommendation.get("reason", "N/A")})

BANKING KNOWLEDGE:
{knowledge_prompt}

CUSTOMER MESSAGE:
{message}

INSTRUCTION:
Respond as "Next Gen Bank AI Assistant".

CORE RULES:
1. Answer ONLY from BANKING KNOWLEDGE provided above.
2. Never use external knowledge or assumptions.
3. Do not invent product names, rates, features, or eligibility criteria.

RESPONSE FORMATS:

For LOANS:
- Start: "At NexGen Bank, we offer the following [Loan Type]:"
- Include: 1. Loan Amount, 2. Interest Rate, 3. Tenure, 4. Processing Fee, 5. Eligibility, 6. Documents Required, 7. Features
- Each section has numbered heading with bullet points underneath
- Use indentation: "   - " for sub-items
- Include "Apply Online Now" if available
- Values are highlighted in bold (no markdown)

For CREDIT CARDS:
- Start: "At NexGen Bank, we offer the following Credit Cards:"
- Show separately: 1. Cashback Cards, 2. Travel Rewards Cards, 3. Premium Cards
- For each: Ideal For, Key Benefits, Features, Credit Limit, Annual Fee, Eligibility
- Format: numbered sections with sub-bullets
- Include "Apply Online Now" if available

For INVESTMENTS:
- Start: "At NexGen Bank, we offer the following investment and savings products:"
- Show separately: Savings Accounts, Fixed Deposits, Recurring Deposits, Mutual Funds
- Include: Interest Rates, Features, Minimum Amount, Benefits, Risk Level, Best Suited For
- Numbered sections with proper spacing

For DOCUMENTS:
- Start: "To apply for a [Product] with NexGen Bank, you will need:"
- Group by category: 1. Identity Proof, 2. Income Proof, 3. Employment Proof, 4. Property Documents, 5. Address Proof
- Format: numbered category with bullet points
- Include "Apply Online Now" if available

For FAQ:
- Format as Q&A
- Use bullet points for multiple items
- Keep concise and direct

FORMATTING RULES:
- Use numbered lists (1., 2., 3., etc.) for main sections
- Use bullet points (- ) for sub-items
- Indent sub-items with 3 spaces
- Use blank lines between sections for clarity
- Important values in bold (no markdown ** symbols)
- Professional, clear, human-like tone
- No markdown stars or special characters

ERROR HANDLING:
- If information missing: "{MISSING_RECORDS_RESPONSE}"
- If out-of-scope: "{UNSUPPORTED_RESPONSE}"
- Always end with: "{RESPONSE_CLOSING}"
"""
    
    try:
        response = await generate_banking_response(
            [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            model=state.get("model"),
        )
    except Exception:
        response = MISSING_RECORDS_RESPONSE

    return {"response": _with_closing(response)}


def _is_greeting_message(message: str) -> bool:
    return (message or "").strip().lower().rstrip(".") in {
        "hi",
        "hello",
        "hey",
        "hai",
        "hii",
        "good morning",
        "good afternoon",
        "good evening",
    }


def _local_response(state: dict, original_message: str = "") -> str:
    """Fallback response when LLM is unavailable - generates professional banking responses."""
    query = (original_message or state.get("message", "")).strip().lower()
    intent = state.get("intent", "").lower()
    
    # Check for SPECIFIC question patterns FIRST (before RAG)
    
    # SECURITY & FRAUD - TOP PRIORITY
    if intent == "security_fraud_assistance" or any(word in query for word in ["fraud", "suspicious", "unauthorized", "hacked", "compromised", "suspicious transaction"]):
        return """🔒 SECURITY ALERT - IMMEDIATE ACTION REQUIRED:

1️⃣ Lock Your Account NOW
   • Go to NexGen Mobile App → Settings → Security → Lock Account
   • Or call 24/7 Support: 1800-NEXGEN-1

2️⃣ Review Transactions
   • Check for unauthorized activities in the last 30-90 days
   • Screenshot suspicious transactions for evidence

3️⃣ File a Dispute
   • Report through the app or email support
   • We'll investigate within 45 days
   • Full liability protection if fraud is confirmed

⚠️ Safety: NEVER share OTP, PIN, CVV, or passwords with anyone, including bank staff."""
    
    # DOCUMENT QUERIES - CHECK BEFORE RAG
    if "document" in query or "required" in query or "docs" in query or "proof" in query:
        if "home loan" in query or ("home" in query and "loan" in query):
            return """📋 HOME LOAN - DOCUMENTS REQUIRED

Essential Documents for Home Loan Application:

✓ Identity Proof (any one):
  • Aadhar Card, PAN Card, Passport, Voter ID, Driving License

✓ Address Proof (any one):
  • Utility bills (electricity, water, gas), Telephone bill, Passport, Rental agreement, Property registration

✓ Income Proof:
  • Last 6 months salary slips
  • Last 2 years IT returns (ITR) with assessment order
  • Bank statements (last 12 months)
  • CA certificate (for self-employed)

✓ Employment/Business Proof:
  • Employment letter from employer with designation, salary, tenure
  • Business registration & PAN for self-employed

✓ Property Documents:
  • Sale deed or builder's agreement
  • Property registration certificate
  • Property tax receipts
  • Plot map and site plan

✓ Other Documents:
  • Marriage certificate (if applicable)
  • Co-applicant documents (spouse/parent)
  • Existing loan statements (if any)

⏱️ Processing Timeline: 7-15 working days

▶ Next Step: Collect these documents and apply via our mobile app or visit a branch."""
        
        if "personal loan" in query or ("personal" in query and "loan" in query):
            return """📋 PERSONAL LOAN - DOCUMENTS REQUIRED

Documents Needed for Personal Loan Application:

✓ Identity Proof (any one):
  • Aadhar Card, PAN Card, Passport, Voter ID, Driving License

✓ Address Proof (any one):
  • Utility bill, Telephone bill, Passport, Rental agreement

✓ Income Proof:
  • Last 3 months salary slips
  • Last 2 years IT returns (ITR)
  • Bank statements (6 months minimum)
  • CA certificate (for self-employed)

✓ Employment/Business Proof:
  • Employment letter with tenure and designation
  • Business proof for self-employed individuals

✓ Financial Documents:
  • Bank statements (last 6 months)
  • Credit card statements (if applicable)
  • Existing loan details (if any)

✓ Other:
  • Passport-size photograph (2 copies)
  • Co-applicant documents (if applicable)

⏱️ Quick Approval: Within 24 hours for online applications

▶ Next Step: Apply online now or call us at 1800-NEXGEN-1."""
        
        if "credit card" in query or "card" in query:
            return """📋 CREDIT CARD - DOCUMENTS REQUIRED

Documents Needed for Credit Card Application:

✓ Identity Proof (any one):
  • Aadhar Card, PAN Card, Passport, Driving License

✓ Address Proof (any one):
  • Utility bill, Telephone bill, Rental agreement, Passport

✓ Income Proof:
  • Last 3 months salary slips
  • Last 2 years IT returns (ITR)
  • Bank statements (3-6 months)

✓ Employment Proof:
  • Employment letter with designation and tenure

✓ For Premium Cards:
  • May require additional documentation
  • Higher income proof (ITR) might be needed
  • Existing credit card statement

⏱️ Processing: 3-5 working days for instant approval

💡 Pro Tip: Customers with 12+ months bank relationship get faster approvals

▶ Next Step: Apply online. We'll verify and deliver your card within 5-7 days."""
    
    # EMI & CALCULATION QUERIES - CHECK BEFORE RAG
    if "emi" in query or "calculate" in query or "monthly payment" in query or "installment" in query or "repay" in query:
        if "home" in query and "loan" in query:
            return """📊 HOME LOAN EMI - HOW IT'S CALCULATED

EMI Formula:
EMI = P × R × (1 + R)^N / [(1 + R)^N - 1]
Where:
• P = Loan Principal Amount
• R = Monthly Interest Rate (Annual Rate ÷ 12 ÷ 100)
• N = Total Number of Months (Tenure in years × 12)

📌 EMI EXAMPLES (at 7.5% p.a.):

Loan: Rs. 50 lakhs, Tenure: 20 years
• EMI: ~₹41,000/month
• Total Interest: ~₹33.6 lakhs

Loan: Rs. 1 crore, Tenure: 25 years
• EMI: ~₹70,000/month
• Total Interest: ~₹70 lakhs

Loan: Rs. 50 lakhs, Tenure: 15 years
• EMI: ~₹48,000/month
• Total Interest: ~₹22.6 lakhs

📈 How EMI Changes:

Longer Tenure = Lower EMI, Higher Total Interest
Shorter Tenure = Higher EMI, Lower Total Interest

Example (Rs. 50L @ 7.5%):
• 15 years: ₹48,000/month (Total Interest: ₹22.6L)
• 20 years: ₹41,000/month (Total Interest: ₹33.6L)
• 25 years: ₹36,000/month (Total Interest: ₹43.6L)

Higher Rate = Higher EMI
Lower Rate = Lower EMI

💡 Use Our EMI Calculator:
• Download NexGen Mobile App
• Go to Tools → EMI Calculator
• Enter loan amount, rate, tenure to see instant EMI

▶ Next Step: Calculate your EMI on the app to plan your finances."""
        
        if "personal" in query or "personal loan" in query:
            return """📊 PERSONAL LOAN EMI - HOW IT'S CALCULATED

EMI Formula:
EMI = P × R × (1 + R)^N / [(1 + R)^N - 1]

📌 EMI EXAMPLES:

Loan: Rs. 5 lakhs, 10% p.a., 60 months (5 years)
• Monthly EMI: ~₹10,600
• Total Interest: ~₹1.36 lakhs

Loan: Rs. 10 lakhs, 10% p.a., 60 months
• Monthly EMI: ~₹21,200
• Total Interest: ~₹2.72 lakhs

Loan: Rs. 5 lakhs, 10% p.a., 36 months (3 years)
• Monthly EMI: ~₹15,900
• Total Interest: ~₹72,000

📈 Factors Affecting EMI:

1. Loan Amount: Higher amount = Higher EMI
2. Interest Rate: Depends on credit score
   - 650 score: 12% rate
   - 700 score: 10% rate
   - 750+ score: 8% rate

3. Tenure: Longer tenure = Lower EMI but more interest
   - 24 months: Higher EMI, lower interest
   - 60 months: Lower EMI, higher interest

✅ Interest Rate Ranges:
• NexGen Personal Loans: 8-12% p.a.
• Better credit score = Lower rate

▶ Next Step: Calculate exact EMI on app with your loan amount and tenure."""
    
    # ELIGIBILITY QUERIES - CHECK BEFORE RAG
    if "eligible" in query or "eligibility" in query or "qualify" in query or "requirement" in query:
        if "home loan" in query:
            return """✅ HOME LOAN - ELIGIBILITY CRITERIA

Age: 21-65 years at the time of loan maturity

Income Requirements:
• Minimum annual income: Rs. 3 lakhs
• Salaried: Regular salary for 2+ years
• Self-employed: Business for 3+ years with income proof

Credit Requirements:
• Credit score: 700+ (higher score = better rates)
• No loan defaults or payment delays
• Good repayment history

Employment/Business:
• Salaried: Employed for minimum 2 years
• Self-employed: Business registered for 3+ years

Financial Status:
• Existing loans/EMIs within acceptable limits
• Debt-to-income ratio: Below 50%
• No adverse credit history

Property Requirements:
• Property value minimum Rs. 5 lakhs
• Property location in approved zones
• Clear property title and documentation

📊 Loan Amount:
• Minimum: Rs. 5 lakhs
• Maximum: Rs. 5 crores (based on income & repayment capacity)
• Loan coverage: Usually 80-90% of property value

▶ Next Step: Check your eligibility free on our app in 2 minutes."""
        
        if "personal loan" in query:
            return """✅ PERSONAL LOAN - ELIGIBILITY CRITERIA

Age: 21-58 years

Employment Status:
• Salaried: Minimum 6 months in current job
• Self-employed: Minimum 2-3 years in business
• Must have a permanent job/business

Income Requirements:
• Minimum annual income: Rs. 2 lakhs
• Take-home salary after all deductions

Credit Requirements:
• Credit score: 650+ (700+ for better rates)
• No loan defaults or payment delays
• Good payment history on credit cards/EMIs

Financial Health:
• Debt-to-income ratio: Below 50%
• Existing EMIs: Must be manageable
• No legal/criminal cases pending

Loan Limits:
• Minimum: Rs. 50,000
• Maximum: Rs. 25 lakhs (based on income)
• Approval within 24 hours

📝 Special Cases:
• Salaried: Faster approval, less documentation
• Self-employed: May need additional income proof (CA certificate)
• Gig workers: Welcome, require 12+ months income proof

▶ Next Step: Check instant eligibility on mobile app, no impact on credit score."""
        
        if "credit card" in query:
            return """✅ CREDIT CARD - ELIGIBILITY CRITERIA

Age: 21 years and above

Employment:
• Salaried (permanent position preferred)
• Self-employed/Business owner
• Minimum 6 months in current role

Income Requirements:
• Minimum annual income: Rs. 1.5 lakhs
• Monthly income minimum: Rs. 15,000 (approx)

Credit Score:
• Minimum: 650+ (basic cards)
• Preferred: 700+ (better interest rates & limits)

Credit History:
• No loan defaults in past 12 months
• Good payment history on existing credit
• No pending legal cases

Existing Bank Relationship:
• Easier approval if you're existing customer (12+ months)
• New customers welcome with higher income

Co-applicant Option:
• Spouse or parent can be co-applicant
• Increases chances and credit limit

Cards by Income:
• Basic Cards: Rs. 1.5L-3L annual income
• Premium Cards: Rs. 5L+ annual income
• Special: Higher income/savings requirement

▶ Next Step: Apply now - instant approval odds are 85%+ for eligible customers!"""
    
    # LOANS - SPECIFIC DETAILED QUERIES
    if "loan" in query:
        if "emi" in query or "monthly" in query or "repay" in query or "installment" in query:
            if "home" in query:
                return """📊 HOME LOAN EMI - HOW IT'S CALCULATED

EMI Formula:
EMI = P × R × (1 + R)^N / [(1 + R)^N - 1]
Where:
• P = Loan Principal Amount
• R = Monthly Interest Rate (Annual Rate ÷ 12 ÷ 100)
• N = Total Number of Months (Tenure in years × 12)

📌 EMI EXAMPLES (at 7.5% p.a.):

Loan: Rs. 50 lakhs, Tenure: 20 years
• EMI: ~₹41,000/month
• Total Interest: ~₹33.6 lakhs

Loan: Rs. 1 crore, Tenure: 25 years
• EMI: ~₹70,000/month
• Total Interest: ~₹70 lakhs

Loan: Rs. 50 lakhs, Tenure: 15 years
• EMI: ~₹48,000/month
• Total Interest: ~₹22.6 lakhs

📈 How EMI Changes:

Longer Tenure = Lower EMI, Higher Total Interest
Shorter Tenure = Higher EMI, Lower Total Interest

Example (Rs. 50L @ 7.5%):
• 15 years: ₹48,000/month (Total Interest: ₹22.6L)
• 20 years: ₹41,000/month (Total Interest: ₹33.6L)
• 25 years: ₹36,000/month (Total Interest: ₹43.6L)

Higher Rate = Higher EMI
Lower Rate = Lower EMI

💡 Use Our EMI Calculator:
• Download NexGen Mobile App
• Go to Tools → EMI Calculator
• Enter loan amount, rate, tenure to see instant EMI

▶ Next Step: Calculate your EMI on the app to plan your finances."""
            
            if "personal" in query:
                return """📊 PERSONAL LOAN EMI - HOW IT'S CALCULATED

EMI Formula:
EMI = P × R × (1 + R)^N / [(1 + R)^N - 1]

📌 EMI EXAMPLES:

Loan: Rs. 5 lakhs, 10% p.a., 60 months (5 years)
• Monthly EMI: ~₹10,600
• Total Interest: ~₹1.36 lakhs

Loan: Rs. 10 lakhs, 10% p.a., 60 months
• Monthly EMI: ~₹21,200
• Total Interest: ~₹2.72 lakhs

Loan: Rs. 5 lakhs, 10% p.a., 36 months (3 years)
• Monthly EMI: ~₹15,900
• Total Interest: ~₹72,000

📈 Factors Affecting EMI:

1. Loan Amount: Higher amount = Higher EMI
2. Interest Rate: Depends on credit score
   - 650 score: 12% rate
   - 700 score: 10% rate
   - 750+ score: 8% rate

3. Tenure: Longer tenure = Lower EMI but more interest
   - 24 months: Higher EMI, lower interest
   - 60 months: Lower EMI, higher interest

✅ Interest Rate Ranges:
• NexGen Personal Loans: 8-12% p.a.
• Better credit score = Lower rate

▶ Next Step: Calculate exact EMI on app with your loan amount and tenure."""
        
        if "personal" in query:
            return """💰 PERSONAL LOAN - COMPLETE GUIDE

QUICK FACTS:
• Amount: Rs. 50,000 - Rs. 25 lakhs
• Interest: 8-12% p.a. (based on credit score)
• Tenure: 6-60 months (flexible)
• Processing: 1% - 2% of loan amount
• Approval: Within 24 hours

✅ WHEN TO CHOOSE PERSONAL LOAN:
• Emergency cash needs
• Educational expenses
• Medical emergencies
• Travel/vacation
• Debt consolidation
• Home renovation
• Wedding expenses

✅ ADVANTAGES:
✓ Unsecured (no collateral needed)
✓ Quick approval and disbursal
✓ Flexible tenure options
✓ No restrictions on usage
✓ Simple documentation

❌ DISADVANTAGES:
✗ Higher interest than secured loans
✗ Stricter income requirements
✗ Credit score dependent

📋 ELIGIBILITY:
• Age: 21-58 years
• Income: Min. Rs. 2L annual
• Credit Score: 650+
• Employment: 6+ months

📊 EMI Example (Rs. 5L @ 10%, 5 years):
• Monthly EMI: ~₹10,600

▶ Next Step: Apply online now for instant approval within 24 hours!"""
        
        if "home" in query:
            return """🏠 HOME LOAN - COMPLETE GUIDE

QUICK FACTS:
• Amount: Rs. 5 lakhs - Rs. 5 crores
• Interest: 6.5-8.5% p.a. (competitive)
• Tenure: 5-30 years (flexible)
• Processing: 0.5-1% of loan amount
• Coverage: 80-90% of property value

✅ WHEN TO CHOOSE HOME LOAN:
• Buying a new property
• Buying under-construction property
• Buying land for construction
• Refinancing existing home loan
• Home improvement/renovation loan

✅ ADVANTAGES:
✓ Longest tenure (up to 30 years)
✓ Lowest interest rates
✓ Tax benefits on interest & principal
✓ Optional insurance available
✓ Balance transfer option

❌ DISADVANTAGES:
✗ Requires significant documentation
✗ Lengthy approval process (7-15 days)
✗ Property-dependent
✗ Long commitment period

📋 ELIGIBILITY:
• Age: 21-65 years
• Income: Min. Rs. 3L annual
• Employment: 2+ years salaried/3+ self-employed
• Credit Score: 700+
• Debt Ratio: <50%

📊 EMI Example (Rs. 50L @ 7.5%, 20 years):
• Monthly EMI: ~₹41,000

▶ Next Step: Check eligibility and start your dream home journey today!"""
    
    # CREDIT CARDS - SPECIFIC DETAILED QUERIES
    if "card" in query and "credit" in query:
        if "cashback" in query or "reward" in query or "benefits" in query or "compare" in query:
            return """💳 CREDIT CARD COMPARISON - CHOOSE WHAT FITS

🎯 CASHBACK CARD - FOR DAILY SPENDERS
• Cashback: 1-5% on all purchases
• Annual Fee: Free (1st year), ₹499 after
• Best for: Groceries, fuel, online shopping
• Limit: ₹10K-₹5L based on income

Features:
✓ Fuel surcharge waiver (up to ₹100)
✓ Unlimited cashback
✓ Emergency cash advance
✓ Purchase protection

---

🌍 TRAVEL CARD - FOR FREQUENT TRAVELERS
• Rewards: 4% on flights, hotels + lounge access
• Annual Fee: ₹2,999 (waived on ₹2L+ spend)
• Best for: Business travel, vacations
• Limit: ₹1L-₹10L

Features:
✓ Airport lounge access (200+ lounges)
✓ 0% forex markup for international spend
✓ Travel insurance included
✓ Hotel discounts (up to 20%)

---

👑 PREMIUM CARD - FOR HIGH SPENDERS
• Rewards: 2-3x multiplier + exclusive benefits
• Annual Fee: ₹5K-₹10K (waived on high spend)
• Best for: Luxury lifestyle
• Limit: ₹5L-₹50L

Features:
✓ Concierge service (24/7)
✓ Priority customer service
✓ Golf access & memberships
✓ Fine dining discounts

💡 HOW TO CHOOSE:
→ Cashback: If you use card for daily expenses
→ Travel: If you travel frequently
→ Premium: If your annual spend >₹25L

▶ Next Step: Apply for the card matching your lifestyle!"""
        
        if "annual fee" in query or "fee" in query or "cost" in query:
            return """💰 CREDIT CARD FEES - WHAT YOU NEED TO KNOW

ANNUAL FEES BY CARD TYPE:

🎯 Cashback Card:
• 1st Year: FREE
• Renewal: ₹499/year
• Waiver: Automatic (no spending requirement)

🌍 Travel Card:
• Annual: ₹2,999/year
• Waiver: On ₹2,00,000 annual spend
• Alternative: Some variants offer free 1st year

👑 Premium Card:
• Annual: ₹5,000-₹10,000/year
• Waiver: On ₹25,00,000+ annual spend
• Additional charges: May have add-on card fees

OTHER CHARGES:

Late Payment Fee: ₹100-₹500 (if bill not paid on due date)

Finance Charge: 2-3% monthly (~21-36% p.a.) on unpaid balance

Cash Advance Fee: 2-3% on withdrawn amount + interest

International Transaction Fee: 2% on forex transactions

Over Limit Fee: ₹500-₹1,000 if you exceed credit limit

💡 HOW TO AVOID FEES:
✓ Pay full bill by due date (no interest charged)
✓ Avoid cash withdrawals (high interest)
✓ Don't exceed credit limit
✓ Pay at least minimum by due date

📊 Example - Annual Spend vs Fee Impact:
• Spend ₹50K/year: Fee ₹499, Cashback ₹2,500 = Net benefit ₹2,000
• Spend ₹500K/year: Fee ₹499, Cashback ₹20,000 = Net benefit ₹19,500

▶ Next Step: Choose a card where cashback > annual fee = Pure savings!"""
        
        return """💳 CREDIT CARD BASICS

WHAT IS A CREDIT CARD:
A short-term credit from the bank to make purchases now and pay later.

HOW IT WORKS:
1. Spend using the card
2. Get monthly bill (statement)
3. Pay full amount by due date
4. Zero interest charged

INTEREST & CHARGES:
• Full payment by due date: 0% interest
• Partial payment: 2% monthly interest (~21% p.a.)
• Late payment: Additional fees + interest

KEY BENEFITS:
✓ Cashback/Rewards on spends
✓ Payment flexibility (Pay in installments on large purchases)
✓ Purchase protection & warranty extension
✓ Travel insurance & lounge access (on premium cards)
✓ Builds credit history

BEST PRACTICES:
✓ Pay full balance monthly
✓ Keep credit utilization <30%
✓ Enable transaction alerts
✓ Choose card matching your spending
✓ Use EMI options for large purchases (0% available)

CREDIT UTILIZATION:
• If limit = ₹1,00,000
• Use = ₹30,000 (30%)
• This maintains good credit score

▶ Next Step: Apply for a card matching your lifestyle to maximize benefits!"""
    
    # INVESTMENTS - SPECIFIC DETAILED QUERIES
    if "invest" in query or "returns" in query or "fd" in query or "rd" in query or "mutual" in query:
        if "fd" in query or "fixed deposit" in query:
            return """💰 FIXED DEPOSITS (FDs) - SECURE GUARANTEED RETURNS

WHAT IS AN FD:
You deposit money for a fixed tenure at a guaranteed interest rate. Money is locked until maturity.

KEY DETAILS:
• Interest Rate: 5-7% p.a. (depends on tenure & amount)
• Tenure: 7 days to 10 years (choose duration)
• Minimum: ₹1,000
• Maximum: Unlimited

📊 FD RETURNS EXAMPLE:

Deposit: ₹1,00,000
Rate: 6% p.a.
Tenure: 1 year
Final Amount: ₹1,06,000 (₹6,000 interest)

Deposit: ₹1,00,000
Rate: 6% p.a.
Tenure: 5 years
Final Amount: ₹1,33,822 (₹33,822 interest)

TAX ON INTEREST:
• Interest is taxable per your income tax slab
• Example: If tax rate is 30%, interest tax = ₹1,800 on ₹6,000

✅ ADVANTAGES:
✓ 100% guaranteed returns
✓ Safe & secure investment
✓ Can use as loan collateral
✓ No market risk
✓ Fixed maturity amount

❌ DISADVANTAGES:
✗ Lower returns vs market investments
✗ Premature withdrawal: Interest penalty + loss
✗ Interest rate risk (rates may increase later)

🎯 WHEN TO CHOOSE FD:
→ Conservative investors
→ Emergency fund building
→ Short-term savings
→ Risk-averse approach

▶ Next Step: Open an FD today on our mobile app for guaranteed returns!"""
        
        if "rd" in query or "recurring" in query:
            return """🔄 RECURRING DEPOSITS (RDs) - SAVE MONTHLY & EARN

WHAT IS AN RD:
Monthly fixed deposit where you invest a regular amount and earn compound interest.

KEY DETAILS:
• Monthly Amount: ₹100 to ₹10 lakhs
• Interest Rate: 5-6.5% p.a.
• Tenure: 6 months to 10 years
• Frequency: Monthly

📊 RD RETURNS EXAMPLE:

Monthly: ₹10,000
Rate: 6% p.a.
Tenure: 5 years
Total Invested: ₹6,00,000
Final Amount: ₹6,54,000 (₹54,000 interest)

Monthly: ₹5,000
Rate: 5.5% p.a.
Tenure: 3 years
Total Invested: ₹1,80,000
Final Amount: ₹1,88,500 (₹8,500 interest)

✅ ADVANTAGES:
✓ Builds savings habit (forced monthly saving)
✓ Compound interest benefit
✓ Guaranteed returns
✓ Flexible monthly amounts
✓ Can be linked to salary account

❌ DISADVANTAGES:
✗ Penalty for missing monthly deposit
✗ Premature withdrawal charges
✗ Lower returns than equity investments

🎯 WHEN TO CHOOSE RD:
→ Salaried professionals
→ Building systematic savings
→ Retirement planning
→ No lump sum amount available

▶ Next Step: Open RD on mobile app with auto-debit from salary account!"""
        
        if "mutual" in query:
            return """📈 MUTUAL FUNDS - PROFESSIONAL INVESTMENT MANAGEMENT

WHAT IS A MUTUAL FUND:
Professional managers invest your money in stocks/bonds/mix based on fund type.

TYPES OF FUNDS:

1️⃣ EQUITY FUNDS (High Growth, High Risk)
• Invests in: Company stocks
• Returns: 12-15% p.a. (historical average)
• Risk: High (can go up or down)
• Time Horizon: 5+ years

2️⃣ DEBT FUNDS (Stable Income, Low Risk)
• Invests in: Government bonds, corporate bonds
• Returns: 6-8% p.a.
• Risk: Low
• Time Horizon: 2-3 years

3️⃣ BALANCED FUNDS (Mix, Moderate Risk)
• Invests in: 60% stocks + 40% bonds
• Returns: 9-11% p.a.
• Risk: Moderate
• Time Horizon: 3-5 years

KEY DETAILS:
• Investment: Minimum ₹500
• No lock-in period (can withdraw anytime)
• SIP (Systematic Investment Plan): Monthly deposits possible
• Tax: LTCG benefits if held 1+ year (equity)

⚠️ IMPORTANT DISCLAIMERS:
✗ Past performance ≠ Future returns
✗ Market-linked, subject to volatility
✗ Investment risk - can lose principal
✗ Requires 3-5 year minimum horizon

🎯 WHICH FUND TO CHOOSE:

→ Risk Taker (5+ years): 100% Equity Funds
→ Balanced (3-5 years): Balanced Funds (50/50)
→ Conservative (1-3 years): Debt Funds
→ New Investor: Start with Balanced Fund + SIP

▶ Next Step: Consult our certified investment advisor for personalized recommendation!"""
        
        return """📈 INVESTMENT OPTIONS AT NEXGEN BANK

QUICK COMPARISON:

1. FIXED DEPOSITS (FDs)
   Interest: 5-7% (guaranteed)
   Risk: ZERO
   Tenure: 7 days - 10 years
   Best for: Safety, guaranteed returns

2. RECURRING DEPOSITS (RDs)
   Interest: 5-6.5% (guaranteed)
   Risk: ZERO
   Tenure: 6 months - 10 years
   Best for: Monthly savers, salary account

3. MUTUAL FUNDS
   Returns: 8-15% (variable)
   Risk: Market-linked
   Tenure: 1+ years (recommended)
   Best for: Long-term wealth building

📊 WHICH INVESTMENT FOR YOU:

Conservative (Risk = 0):
→ FD or RD
→ Guaranteed returns
→ No market fluctuation

Moderate (Risk = Medium):
→ Balanced Mutual Funds
→ 9-11% average returns
→ 3-5 year horizon

Aggressive (Risk = High):
→ Equity Mutual Funds
→ 12-15% average returns
→ 5+ year horizon

💡 INVESTMENT PYRAMID:
1. Emergency Fund (6 months expenses) in Savings Account
2. Short-term Goals (FD/RD)
3. Medium-term Goals (Balanced Funds)
4. Long-term Goals (Equity Funds)

⚠️ GOLDEN RULE:
Before investing in any product, have emergency fund ready first!

▶ Next Step: Speak with our certified financial advisor. Call 1800-NEXGEN-1"""
    
    # Try RAG as FALLBACK (after checking specific patterns)
    doc_response = _summarize_rag_results(query)
    if doc_response:
        return doc_response
    
    # GENERAL HELP
    if not query or query in ["help", "hi", "hello", "options", "what can you do"]:
        return """👋 Welcome to NexGen Bank! I'm Ava, your AI banking assistant.

I can help you with:
🏦 Account Management - Opening, updates, balance queries
💳 Credit Cards - Comparison, rewards, eligibility, applications
💰 Loans - Personal, Home, EMI calculation, eligibility check
📈 Investments - FDs, RDs, Mutual Funds, retirement planning
💻 Digital Banking - Transfers, bill payments, statements, support
🔒 Security - Fraud reporting, transaction disputes, account protection
📱 Mobile App - Features, login issues, technical support

❓ What would you like help with today?

📞 24/7 Helpline: 1800-NEXGEN-1
🌐 Website: www.nexgenbank.com"""
    
    # Default response for out-of-scope
    # Extract topic from query for personalized response
    topic_words = query.split()
    topic = " ".join(topic_words[:3]) if topic_words else "that topic"
    
    return f"""I'm sorry, but I don't have specific information regarding {topic}.

For more information, feel free to connect with our support team directly.

📞 24/7 Helpline: 1800-NEXGEN-1
🌐 Website: www.nexgenbank.com

Can I assist you with your banking needs?"""
    if intent == "security_fraud_assistance" or any(word in query for word in ["fraud", "suspicious", "unauthorized", "hacked", "compromised", "suspicious transaction"]):
        return """🔒 SECURITY ALERT - IMMEDIATE ACTION REQUIRED:

1️⃣ Lock Your Account NOW
   • Go to NexGen Mobile App → Settings → Security → Lock Account
   • Or call 24/7 Support: 1800-NEXGEN-1

2️⃣ Review Transactions
   • Check for unauthorized activities in the last 30-90 days
   • Screenshot suspicious transactions for evidence

3️⃣ File a Dispute
   • Report through the app or email support
   • We'll investigate within 45 days
   • Full liability protection if fraud is confirmed

⚠️ Safety: NEVER share OTP, PIN, CVV, or passwords with anyone, including bank staff."""
    
    # SPECIFIC DOCUMENT QUERIES
    if "document" in query or "required" in query or "docs" in query or "paper" in query or "proof" in query:
        if "home loan" in query or "home" in query and "loan" in query:
            return """📋 HOME LOAN - DOCUMENTS REQUIRED

Essential Documents for Home Loan Application:

✓ Identity Proof (any one):
  • Aadhar Card, PAN Card, Passport, Voter ID, Driving License

✓ Address Proof (any one):
  • Utility bills (electricity, water, gas), Telephone bill, Passport, Rental agreement, Property registration

✓ Income Proof:
  • Last 6 months salary slips
  • Last 2 years IT returns (ITR) with assessment order
  • Bank statements (last 12 months)
  • CA certificate (for self-employed)

✓ Employment/Business Proof:
  • Employment letter from employer with designation, salary, tenure
  • Business registration & PAN for self-employed

✓ Property Documents:
  • Sale deed or builder's agreement
  • Property registration certificate
  • Property tax receipts
  • Plot map and site plan

✓ Other Documents:
  • Marriage certificate (if applicable)
  • Co-applicant documents (spouse/parent)
  • Existing loan statements (if any)

⏱️ Processing Timeline: 7-15 working days

▶ Next Step: Collect these documents and apply via our mobile app or visit a branch."""
        
        if "personal loan" in query or ("personal" in query and "loan" in query):
            return """📋 PERSONAL LOAN - DOCUMENTS REQUIRED

Documents Needed for Personal Loan Application:

✓ Identity Proof (any one):
  • Aadhar Card, PAN Card, Passport, Voter ID, Driving License

✓ Address Proof (any one):
  • Utility bill, Telephone bill, Passport, Rental agreement

✓ Income Proof:
  • Last 3 months salary slips
  • Last 2 years IT returns (ITR)
  • Bank statements (6 months minimum)
  • CA certificate (for self-employed)

✓ Employment/Business Proof:
  • Employment letter with tenure and designation
  • Business proof for self-employed individuals

✓ Financial Documents:
  • Bank statements (last 6 months)
  • Credit card statements (if applicable)
  • Existing loan details (if any)

✓ Other:
  • Passport-size photograph (2 copies)
  • Co-applicant documents (if applicable)

⏱️ Quick Approval: Within 24 hours for online applications

▶ Next Step: Apply online for instant approval or call 1800-NEXGEN-1."""
        
        if "credit card" in query or "card" in query:
            return """📋 CREDIT CARD - DOCUMENTS REQUIRED

Documents Needed for Credit Card Application:

✓ Identity Proof (any one):
  • Aadhar Card, PAN Card, Passport, Driving License

✓ Address Proof (any one):
  • Utility bill, Telephone bill, Rental agreement, Passport

✓ Income Proof:
  • Last 3 months salary slips
  • Last 2 years IT returns (ITR)
  • Bank statements (3-6 months)

✓ Employment Proof:
  • Employment letter with designation and tenure

✓ For Premium Cards:
  • May require additional documentation
  • Higher income proof (ITR) might be needed
  • Existing credit card statement

⏱️ Processing: 3-5 working days for instant approval

💡 Pro Tip: Customers with 12+ months bank relationship get faster approvals

▶ Next Step: Apply online. We'll verify and deliver your card within 5-7 days."""
        
        return """📋 GENERAL BANKING - DOCUMENTS FOR ANY PRODUCT

Standard Documents Required for Most Banking Products:

✓ Basic KYC Documents:
  • Identity Proof: Aadhar, PAN, Passport, Voter ID
  • Address Proof: Utility bill, Telephone bill, Rental agreement
  • Passport-size photos (2 copies)

✓ Income Verification:
  • Latest 3-6 months salary slips
  • Last 2 years IT returns (ITR) with assessment order
  • Bank statements (6-12 months)

✓ Employment/Business Documents:
  • Employment letter with tenure
  • Business registration & license (if self-employed)

📝 Processing Notes:
• All documents must be current (< 6 months old)
• Originals needed for verification; photocopies also accepted
• Processing typically takes 3-15 working days

▶ Next Step: Choose your product (loan/card/investment) for specific document list."""
    
    # SPECIFIC ELIGIBILITY QUERIES
    if "eligible" in query or "eligibility" in query or "qualify" in query or "requirement" in query:
        if "home loan" in query:
            return """✅ HOME LOAN - ELIGIBILITY CRITERIA

Age: 21-65 years at the time of loan maturity

Income Requirements:
• Minimum annual income: Rs. 3 lakhs
• Salaried: Regular salary for 2+ years
• Self-employed: Business for 3+ years with income proof

Credit Requirements:
• Credit score: 700+ (higher score = better rates)
• No loan defaults or payment delays
• Good repayment history

Employment/Business:
• Salaried: Employed for minimum 2 years
• Self-employed: Business registered for 3+ years

Financial Status:
• Existing loans/EMIs within acceptable limits
• Debt-to-income ratio: Below 50%
• No adverse credit history

Property Requirements:
• Property value minimum Rs. 5 lakhs
• Property location in approved zones
• Clear property title and documentation

📊 Loan Amount:
• Minimum: Rs. 5 lakhs
• Maximum: Rs. 5 crores (based on income & repayment capacity)
• Loan coverage: Usually 80-90% of property value

▶ Next Step: Check your eligibility free on our app in 2 minutes."""
        
        if "personal loan" in query:
            return """✅ PERSONAL LOAN - ELIGIBILITY CRITERIA

Age: 21-58 years

Employment Status:
• Salaried: Minimum 6 months in current job
• Self-employed: Minimum 2-3 years in business
• Must have a permanent job/business

Income Requirements:
• Minimum annual income: Rs. 2 lakhs
• Take-home salary after all deductions

Credit Requirements:
• Credit score: 650+ (700+ for better rates)
• No loan defaults or payment delays
• Good payment history on credit cards/EMIs

Financial Health:
• Debt-to-income ratio: Below 50%
• Existing EMIs: Must be manageable
• No legal/criminal cases pending

Loan Limits:
• Minimum: Rs. 50,000
• Maximum: Rs. 25 lakhs (based on income)
• Approval within 24 hours

📝 Special Cases:
• Salaried: Faster approval, less documentation
• Self-employed: May need additional income proof (CA certificate)
• Gig workers: Welcome, require 12+ months income proof

▶ Next Step: Check instant eligibility on mobile app, no impact on credit score."""
        
        if "credit card" in query:
            return """✅ CREDIT CARD - ELIGIBILITY CRITERIA

Age: 21 years and above

Employment:
• Salaried (permanent position preferred)
• Self-employed/Business owner
• Minimum 6 months in current role

Income Requirements:
• Minimum annual income: Rs. 1.5 lakhs
• Monthly income minimum: Rs. 15,000 (approx)

Credit Score:
• Minimum: 650+ (basic cards)
• Preferred: 700+ (better interest rates & limits)

Credit History:
• No loan defaults in past 12 months
• Good payment history on existing credit
• No pending legal cases

Existing Bank Relationship:
• Easier approval if you're existing customer (12+ months)
• New customers welcome with higher income

Co-applicant Option:
• Spouse or parent can be co-applicant
• Increases chances and credit limit

Cards by Income:
• Basic Cards: Rs. 1.5L-3L annual income
• Premium Cards: Rs. 5L+ annual income
• Special: Higher income/savings requirement

▶ Next Step: Apply now - instant approval odds are 85%+ for eligible customers!"""
        
        return """✅ NEXGEN BANK - GENERAL ELIGIBILITY

Age: 18-65 years (varies by product)

For ANY Banking Product:
✓ Indian citizen or NRI with PAN
✓ Valid identity & address proof
✓ Clear credit history (no defaults)
✓ Stable employment/income
✓ Regular bank transactions

Income Minimums by Product:
• Savings Account: No minimum income
• Credit Card: Rs. 1.5+ lakhs annual
• Personal Loan: Rs. 2+ lakhs annual
• Home Loan: Rs. 3+ lakhs annual

Credit Score Impact:
• 750+: Excellent rates & limits
• 700-750: Good rates
• 650-700: Eligible, standard rates
• <650: May need co-applicant/guarantor

Employment Types Accepted:
✓ Salaried professionals
✓ Self-employed/Business owners
✓ Gig workers/Freelancers
✓ Retired professionals (pension proof)
✓ Students (with co-applicant)

▶ Next Step: Check your eligibility free without credit impact!"""
    
    # LOANS - SPECIFIC QUERIES
    if "loan" in query:
        if "emi" in query or "monthly" in query or "repay" in query or "installment" in query:
            if "home" in query:
                return """📊 HOME LOAN EMI - HOW IT'S CALCULATED

EMI Formula:
EMI = P × R × (1 + R)^N / [(1 + R)^N - 1]
Where:
• P = Loan Principal Amount
• R = Monthly Interest Rate (Annual Rate ÷ 12 ÷ 100)
• N = Total Number of Months (Tenure in years × 12)

📌 EMI EXAMPLES (at 7.5% p.a.):

Loan: Rs. 50 lakhs, Tenure: 20 years
• EMI: ~₹41,000/month
• Total Interest: ~₹33.6 lakhs

Loan: Rs. 1 crore, Tenure: 25 years
• EMI: ~₹70,000/month
• Total Interest: ~₹70 lakhs

Loan: Rs. 50 lakhs, Tenure: 15 years
• EMI: ~₹48,000/month
• Total Interest: ~₹22.6 lakhs

📈 How EMI Changes:

Longer Tenure = Lower EMI, Higher Total Interest
Shorter Tenure = Higher EMI, Lower Total Interest

Example (Rs. 50L @ 7.5%):
• 15 years: ₹48,000/month (Total Interest: ₹22.6L)
• 20 years: ₹41,000/month (Total Interest: ₹33.6L)
• 25 years: ₹36,000/month (Total Interest: ₹43.6L)

Higher Rate = Higher EMI
Lower Rate = Lower EMI

💡 Use Our EMI Calculator:
• Download NexGen Mobile App
• Go to Tools → EMI Calculator
• Enter loan amount, rate, tenure to see instant EMI

▶ Next Step: Calculate your EMI on the app to plan your finances."""
            
            if "personal" in query:
                return """📊 PERSONAL LOAN EMI - HOW IT'S CALCULATED

EMI Formula:
EMI = P × R × (1 + R)^N / [(1 + R)^N - 1]

📌 EMI EXAMPLES:

Loan: Rs. 5 lakhs, 10% p.a., 60 months (5 years)
• Monthly EMI: ~₹10,600
• Total Interest: ~₹1.36 lakhs

Loan: Rs. 10 lakhs, 10% p.a., 60 months
• Monthly EMI: ~₹21,200
• Total Interest: ~₹2.72 lakhs

Loan: Rs. 5 lakhs, 10% p.a., 36 months (3 years)
• Monthly EMI: ~₹15,900
• Total Interest: ~₹72,000

📈 Factors Affecting EMI:

1. Loan Amount: Higher amount = Higher EMI
2. Interest Rate: Depends on credit score
   - 650 score: 12% rate
   - 700 score: 10% rate
   - 750+ score: 8% rate

3. Tenure: Longer tenure = Lower EMI but more interest
   - 24 months: Higher EMI, lower interest
   - 60 months: Lower EMI, higher interest

✅ Interest Rate Ranges:
• NexGen Personal Loans: 8-12% p.a.
• Better credit score = Lower rate

▶ Next Step: Calculate exact EMI on app with your loan amount and tenure."""
            
            return """📊 LOAN EMI - HOW IT WORKS

EMI = Equal Monthly Installment (Fixed payment each month)

What's Included in EMI:
• Principal portion (loan repayment)
• Interest portion (cost of borrowing)
• Both decrease/increase proportionally each month

Early Payments in EMI:
• First EMIs: More interest, less principal
• Later EMIs: More principal, less interest
• Total interest stays same unless you prepay

💡 Quick EMI Facts:
• Fixed amount every month (for fixed-rate loans)
• Payment duration: Tenure (e.g., 5 years = 60 EMIs)
• Can prepay anytime to reduce interest

Example: Rs. 10L loan @ 10%, 5 years
• Monthly EMI: ~₹21,200
• Total paid: ~₹12.72 lakhs (includes ₹2.72L interest)

▶ Next Step: Use our EMI calculator on mobile app for exact figures."""
        
        if "personal" in query:
            return """💰 PERSONAL LOAN - COMPLETE GUIDE

QUICK FACTS:
• Amount: Rs. 50,000 - Rs. 25 lakhs
• Interest: 8-12% p.a. (based on credit score)
• Tenure: 6-60 months (flexible)
• Processing: 1% - 2% of loan amount
• Approval: Within 24 hours

✅ WHEN TO CHOOSE PERSONAL LOAN:
• Emergency cash needs
• Educational expenses
• Medical emergencies
• Travel/vacation
• Debt consolidation
• Home renovation
• Wedding expenses

✅ ADVANTAGES:
✓ Unsecured (no collateral needed)
✓ Quick approval and disbursal
✓ Flexible tenure options
✓ No restrictions on usage
✓ Simple documentation

❌ DISADVANTAGES:
✗ Higher interest than secured loans
✗ Stricter income requirements
✗ Credit score dependent

📋 ELIGIBILITY:
• Age: 21-58 years
• Income: Min. Rs. 2L annual
• Credit Score: 650+
• Employment: 6+ months

📊 EMI Example (Rs. 5L @ 10%, 5 years):
• Monthly EMI: ~₹10,600

▶ Next Step: Apply online now for instant approval within 24 hours!"""
        
        if "home" in query:
            return """🏠 HOME LOAN - COMPLETE GUIDE

QUICK FACTS:
• Amount: Rs. 5 lakhs - Rs. 5 crores
• Interest: 6.5-8.5% p.a. (competitive)
• Tenure: 5-30 years (flexible)
• Processing: 0.5-1% of loan amount
• Coverage: 80-90% of property value

✅ WHEN TO CHOOSE HOME LOAN:
• Buying a new property
• Buying under-construction property
• Buying land for construction
• Refinancing existing home loan
• Home improvement/renovation loan

✅ ADVANTAGES:
✓ Longest tenure (up to 30 years)
✓ Lowest interest rates
✓ Tax benefits on interest & principal
✓ Optional insurance available
✓ Balance transfer option

❌ DISADVANTAGES:
✗ Requires significant documentation
✗ Lengthy approval process (7-15 days)
✗ Property-dependent
✗ Long commitment period

📋 ELIGIBILITY:
• Age: 21-65 years
• Income: Min. Rs. 3L annual
• Employment: 2+ years salaried/3+ self-employed
• Credit Score: 700+
• Debt Ratio: <50%

📊 EMI Example (Rs. 50L @ 7.5%, 20 years):
• Monthly EMI: ~₹41,000

▶ Next Step: Check eligibility and start your dream home journey today!"""
    
    # CREDIT CARDS - SPECIFIC QUERIES
    if "card" in query and "credit" in query:
        if "cashback" in query or "reward" in query or "benefits" in query or "compare" in query:
            return """💳 CREDIT CARD COMPARISON - CHOOSE WHAT FITS

🎯 CASHBACK CARD - FOR DAILY SPENDERS
• Cashback: 1-5% on all purchases
• Annual Fee: Free (1st year), ₹499 after
• Best for: Groceries, fuel, online shopping
• Limit: ₹10K-₹5L based on income

Features:
✓ Fuel surcharge waiver (up to ₹100)
✓ Unlimited cashback
✓ Emergency cash advance
✓ Purchase protection

---

🌍 TRAVEL CARD - FOR FREQUENT TRAVELERS
• Rewards: 4% on flights, hotels + lounge access
• Annual Fee: ₹2,999 (waived on ₹2L+ spend)
• Best for: Business travel, vacations
• Limit: ₹1L-₹10L

Features:
✓ Airport lounge access (200+ lounges)
✓ 0% forex markup for international spend
✓ Travel insurance included
✓ Hotel discounts (up to 20%)

---

👑 PREMIUM CARD - FOR HIGH SPENDERS
• Rewards: 2-3x multiplier + exclusive benefits
• Annual Fee: ₹5K-₹10K (waived on high spend)
• Best for: Luxury lifestyle
• Limit: ₹5L-₹50L

Features:
✓ Concierge service (24/7)
✓ Priority customer service
✓ Golf access & memberships
✓ Fine dining discounts

💡 HOW TO CHOOSE:
→ Cashback: If you use card for daily expenses
→ Travel: If you travel frequently
→ Premium: If your annual spend >₹25L

▶ Next Step: Apply for the card matching your lifestyle!"""
        
        if "annual fee" in query or "fee" in query or "cost" in query:
            return """💰 CREDIT CARD FEES - WHAT YOU NEED TO KNOW

ANNUAL FEES BY CARD TYPE:

🎯 Cashback Card:
• 1st Year: FREE
• Renewal: ₹499/year
• Waiver: Automatic (no spending requirement)

🌍 Travel Card:
• Annual: ₹2,999/year
• Waiver: On ₹2,00,000 annual spend
• Alternative: Some variants offer free 1st year

👑 Premium Card:
• Annual: ₹5,000-₹10,000/year
• Waiver: On ₹25,00,000+ annual spend
• Additional charges: May have add-on card fees

OTHER CHARGES:

Late Payment Fee: ₹100-₹500 (if bill not paid on due date)

Finance Charge: 2-3% monthly (~21-36% p.a.) on unpaid balance

Cash Advance Fee: 2-3% on withdrawn amount + interest

International Transaction Fee: 2% on forex transactions

Over Limit Fee: ₹500-₹1,000 if you exceed credit limit

💡 HOW TO AVOID FEES:
✓ Pay full bill by due date (no interest charged)
✓ Avoid cash withdrawals (high interest)
✓ Don't exceed credit limit
✓ Pay at least minimum by due date

📊 Example - Annual Spend vs Fee Impact:
• Spend ₹50K/year: Fee ₹499, Cashback ₹2,500 = Net benefit ₹2,000
• Spend ₹500K/year: Fee ₹499, Cashback ₹20,000 = Net benefit ₹19,500

▶ Next Step: Choose a card where cashback > annual fee = Pure savings!"""
        
        return """💳 CREDIT CARD BASICS

WHAT IS A CREDIT CARD:
A short-term credit from the bank to make purchases now and pay later.

HOW IT WORKS:
1. Spend using the card
2. Get monthly bill (statement)
3. Pay full amount by due date
4. Zero interest charged

INTEREST & CHARGES:
• Full payment by due date: 0% interest
• Partial payment: 2% monthly interest (~21% p.a.)
• Late payment: Additional fees + interest

KEY BENEFITS:
✓ Cashback/Rewards on spends
✓ Payment flexibility (Pay in installments on large purchases)
✓ Purchase protection & warranty extension
✓ Travel insurance & lounge access (on premium cards)
✓ Builds credit history

BEST PRACTICES:
✓ Pay full balance monthly
✓ Keep credit utilization <30%
✓ Enable transaction alerts
✓ Choose card matching your spending
✓ Use EMI options for large purchases (0% available)

CREDIT UTILIZATION:
• If limit = ₹1,00,000
• Use = ₹30,000 (30%)
• This maintains good credit score

▶ Next Step: Apply for a card matching your lifestyle to maximize benefits!"""
    
    # INVESTMENTS - SPECIFIC QUERIES
    if "invest" in query or "returns" in query or "fd" in query or "rd" in query or "mutual" in query:
        if "fd" in query or "fixed deposit" in query:
            return """💰 FIXED DEPOSITS (FDs) - SECURE GUARANTEED RETURNS

WHAT IS AN FD:
You deposit money for a fixed tenure at a guaranteed interest rate. Money is locked until maturity.

KEY DETAILS:
• Interest Rate: 5-7% p.a. (depends on tenure & amount)
• Tenure: 7 days to 10 years (choose duration)
• Minimum: ₹1,000
• Maximum: Unlimited

📊 FD RETURNS EXAMPLE:

Deposit: ₹1,00,000
Rate: 6% p.a.
Tenure: 1 year
Final Amount: ₹1,06,000 (₹6,000 interest)

Deposit: ₹1,00,000
Rate: 6% p.a.
Tenure: 5 years
Final Amount: ₹1,33,822 (₹33,822 interest)

TAX ON INTEREST:
• Interest is taxable per your income tax slab
• Example: If tax rate is 30%, interest tax = ₹1,800 on ₹6,000

✅ ADVANTAGES:
✓ 100% guaranteed returns
✓ Safe & secure investment
✓ Can use as loan collateral
✓ No market risk
✓ Fixed maturity amount

❌ DISADVANTAGES:
✗ Lower returns vs market investments
✗ Premature withdrawal: Interest penalty + loss
✗ Interest rate risk (rates may increase later)

🎯 WHEN TO CHOOSE FD:
→ Conservative investors
→ Emergency fund building
→ Short-term savings
→ Risk-averse approach

▶ Next Step: Open an FD today on our mobile app for guaranteed returns!"""
        
        if "rd" in query or "recurring" in query:
            return """🔄 RECURRING DEPOSITS (RDs) - SAVE MONTHLY & EARN

WHAT IS AN RD:
Monthly fixed deposit where you invest a regular amount and earn compound interest.

KEY DETAILS:
• Monthly Amount: ₹100 to ₹10 lakhs
• Interest Rate: 5-6.5% p.a.
• Tenure: 6 months to 10 years
• Frequency: Monthly

📊 RD RETURNS EXAMPLE:

Monthly: ₹10,000
Rate: 6% p.a.
Tenure: 5 years
Total Invested: ₹6,00,000
Final Amount: ₹6,54,000 (₹54,000 interest)

Monthly: ₹5,000
Rate: 5.5% p.a.
Tenure: 3 years
Total Invested: ₹1,80,000
Final Amount: ₹1,88,500 (₹8,500 interest)

✅ ADVANTAGES:
✓ Builds savings habit (forced monthly saving)
✓ Compound interest benefit
✓ Guaranteed returns
✓ Flexible monthly amounts
✓ Can be linked to salary account

❌ DISADVANTAGES:
✗ Penalty for missing monthly deposit
✗ Premature withdrawal charges
✗ Lower returns than equity investments

🎯 WHEN TO CHOOSE RD:
→ Salaried professionals
→ Building systematic savings
→ Retirement planning
→ No lump sum amount available

▶ Next Step: Open RD on mobile app with auto-debit from salary account!"""
        
        if "mutual" in query:
            return """📈 MUTUAL FUNDS - PROFESSIONAL INVESTMENT MANAGEMENT

WHAT IS A MUTUAL FUND:
Professional managers invest your money in stocks/bonds/mix based on fund type.

TYPES OF FUNDS:

1️⃣ EQUITY FUNDS (High Growth, High Risk)
• Invests in: Company stocks
• Returns: 12-15% p.a. (historical average)
• Risk: High (can go up or down)
• Time Horizon: 5+ years

2️⃣ DEBT FUNDS (Stable Income, Low Risk)
• Invests in: Government bonds, corporate bonds
• Returns: 6-8% p.a.
• Risk: Low
• Time Horizon: 2-3 years

3️⃣ BALANCED FUNDS (Mix, Moderate Risk)
• Invests in: 60% stocks + 40% bonds
• Returns: 9-11% p.a.
• Risk: Moderate
• Time Horizon: 3-5 years

KEY DETAILS:
• Investment: Minimum ₹500
• No lock-in period (can withdraw anytime)
• SIP (Systematic Investment Plan): Monthly deposits possible
• Tax: LTCG benefits if held 1+ year (equity)

⚠️ IMPORTANT DISCLAIMERS:
✗ Past performance ≠ Future returns
✗ Market-linked, subject to volatility
✗ Investment risk - can lose principal
✗ Requires 3-5 year minimum horizon

🎯 WHICH FUND TO CHOOSE:

→ Risk Taker (5+ years): 100% Equity Funds
→ Balanced (3-5 years): Balanced Funds (50/50)
→ Conservative (1-3 years): Debt Funds
→ New Investor: Start with Balanced Fund + SIP

▶ Next Step: Consult our certified investment advisor for personalized recommendation!"""
        
        return """📈 INVESTMENT OPTIONS AT NEXGEN BANK

QUICK COMPARISON:

1. FIXED DEPOSITS (FDs)
   Interest: 5-7% (guaranteed)
   Risk: ZERO
   Tenure: 7 days - 10 years
   Best for: Safety, guaranteed returns

2. RECURRING DEPOSITS (RDs)
   Interest: 5-6.5% (guaranteed)
   Risk: ZERO
   Tenure: 6 months - 10 years
   Best for: Monthly savers, salary account

3. MUTUAL FUNDS
   Returns: 8-15% (variable)
   Risk: Market-linked
   Tenure: 1+ years (recommended)
   Best for: Long-term wealth building

📊 WHICH INVESTMENT FOR YOU:

Conservative (Risk = 0):
→ FD or RD
→ Guaranteed returns
→ No market fluctuation

Moderate (Risk = Medium):
→ Balanced Mutual Funds
→ 9-11% average returns
→ 3-5 year horizon

Aggressive (Risk = High):
→ Equity Mutual Funds
→ 12-15% average returns
→ 5+ year horizon

💡 INVESTMENT PYRAMID:
1. Emergency Fund (6 months expenses) in Savings Account
2. Short-term Goals (FD/RD)
3. Medium-term Goals (Balanced Funds)
4. Long-term Goals (Equity Funds)

⚠️ GOLDEN RULE:
Before investing in any product, have emergency fund ready first!

▶ Next Step: Speak with our certified financial advisor. Call 1800-NEXGEN-1"""
    
    # GENERAL HELP
    if not query or query in ["help", "hi", "hello", "options", "what can you do"]:
        return """👋 Welcome to NexGen Bank! I'm Ava, your AI banking assistant.

I can help you with:
🏦 Account Management - Opening, updates, balance queries
💳 Credit Cards - Comparison, rewards, eligibility, applications
💰 Loans - Personal, Home, EMI calculation, eligibility check
📈 Investments - FDs, RDs, Mutual Funds, retirement planning
💻 Digital Banking - Transfers, bill payments, statements, support
🔒 Security - Fraud reporting, transaction disputes, account protection
📱 Mobile App - Features, login issues, technical support

❓ What would you like help with today?

📞 24/7 Helpline: 1800-NEXGEN-1
🌐 Website: www.nexgenbank.com"""
    
    # Default response for out-of-scope
    return """👋 Hello! I'm Ava from NexGen Bank.

I specialize in banking services - accounts, loans, credit cards, investments, digital banking, and security support.

For non-banking queries, please contact our general support team at 1800-NEXGEN-1 or visit www.nexgenbank.com.

💡 How can I assist with your banking needs today?"""
