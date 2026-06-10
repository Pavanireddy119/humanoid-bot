PRODUCTS = {
    "loan_recommendation": {
        "type": "loan",
        "name": "Flexible Smart Loan",
        "reason": "Matches customers comparing EMI, tenure, eligibility, and fast approval options.",
        "score": 0.91,
    },
    "credit_card_recommendation": {
        "type": "credit_card",
        "name": "Rewards Plus Credit Card",
        "reason": "Good fit for cashback, travel privileges, reward points, and everyday spending control.",
        "score": 0.9,
    },
    "investment_guidance": {
        "type": "investment",
        "name": "Goal-Based Investment Plan",
        "reason": "Balances risk profile, time horizon, emergency fund needs, and diversified investing.",
        "score": 0.86,
    },
    "open_account": {
        "type": "account",
        "name": "Easy Online Account Opening",
        "reason": "Helps customers open a savings or current account with simple digital onboarding and minimal paperwork.",
        "score": 0.92,
    },
    "security_fraud_assistance": {
        "type": "security",
        "name": "Fraud Protection Support",
        "reason": "Prioritizes card blocking, alert review, dispute filing, and secure channel reset.",
        "score": 0.98,
    },
    "abandoned_form_recovery": {
        "type": "application",
        "name": "Application Recovery Assistance",
        "reason": "Helps customers finish partially completed product applications with less friction.",
        "score": 0.88,
    },
    "customer_support_faq": {
        "type": "support",
        "name": "Digital Banking Support",
        "reason": "Answers common account, transfer, card, statement, and service questions.",
        "score": 0.8,
    },
}


OVERRIDE_RULES = [
    (lambda behavior, sentiment, signals: "form_abandoned" in signals, "abandoned_form_recovery"),
    (lambda behavior, sentiment, signals: sentiment.get("emotion") == "urgent", "security_fraud_assistance"),
    (lambda behavior, sentiment, signals: "faq_repeat" in signals, "customer_support_faq"),
    (
        lambda behavior, sentiment, signals: "search_repeat" in signals
        and behavior.get("page_category") in {"loan", "card", "investment"},
        lambda behavior, sentiment, signals: (
            "loan_recommendation" if behavior.get("page_category") == "loan" else
            "credit_card_recommendation" if behavior.get("page_category") == "card" else
            "investment_guidance"
        ),
    ),
    (lambda behavior, sentiment, signals: "emi_interest" in signals, "loan_recommendation"),
    (lambda behavior, sentiment, signals: "negative_engagement" in signals, "customer_support_faq"),
    (lambda behavior, sentiment, signals: behavior.get("page_category") == "loan", "loan_recommendation"),
    (lambda behavior, sentiment, signals: behavior.get("page_category") == "card", "credit_card_recommendation"),
    (lambda behavior, sentiment, signals: behavior.get("page_category") == "investment", "investment_guidance"),
]


def recommend_product_node(state: dict) -> dict:
    """Recommendation Agent.

    Suggests a banking product using the detected intent plus behavior and
    sentiment signals from earlier agents.
    """
    intent = state.get("intent", "customer_support_faq")
    behavior = state.get("behavior_summary") or {}
    sentiment = state.get("sentiment") or {}
    signals = set(behavior.get("signals") or [])

    for rule_fn, rule_intent in OVERRIDE_RULES:
        if rule_fn(behavior, sentiment, signals):
            intent = rule_intent(behavior, sentiment, signals) if callable(rule_intent) else rule_intent
            break

    recommendation = PRODUCTS.get(intent, PRODUCTS["customer_support_faq"])
    return {"intent": intent, "recommendation": recommendation}
