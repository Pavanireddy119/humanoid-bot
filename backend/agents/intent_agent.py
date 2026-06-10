INTENT_PATTERNS = [
    (
        [
            "fraud",
            "scam",
            "otp",
            "lost card",
            "stolen card",
            "card stolen",
            "stolen",
            "theft",
            "suspicious",
            "unauthorized",
            "dispute",
            "block card",
            "freeze card",
            "compromised",
            "hacked",
        ],
        "security_fraud_assistance",
    ),
    (
        [
            "open account",
            "open an account",
            "new account",
            "account opening",
            "account open",
            "saving account",
            "savings account",
            "current account",
            "checking account",
            "minimum balance",
            "min balance",
            "balance requirement",
        ],
        "open_account",
    ),
    (
        ["loan", "emi", "mortgage", "borrow", "personal loan", "home loan"],
        "loan_recommendation",
    ),
    (
        ["credit card", "card", "cashback", "reward", "lounge"],
        "credit_card_recommendation",
    ),
    (
        ["invest", "wealth", "mutual fund", "deposit", "fixed deposit", "fd", "recurring deposit", "rd", "sip", "portfolio"],
        "investment_guidance",
    ),
    (
        ["form", "application", "resume", "abandon", "stuck"],
        "abandoned_form_recovery",
    ),
    (
        ["fee", "support", "hours", "branch", "transfer", "statement", "card statement", "faq"],
        "customer_support_faq",
    ),
]


def detect_intent_node(state: dict) -> dict:
    text = (state.get("message") or "").lower()
    page = (state.get("page") or "").lower()
    combined = f"{text} {page}"

    for terms, intent in INTENT_PATTERNS:
        if any(term in combined for term in terms):
            return {"intent": intent}

    return {"intent": "general_support"}
