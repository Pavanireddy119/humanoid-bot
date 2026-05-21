def decide_popup_node(state: dict) -> dict:
    """Decision Agent.

    Combines behavior, sentiment, intent, and recommendation to decide whether
    Ava should proactively appear and what the first popup line should say.
    """
    behavior = state.get("behavior_summary") or {}
    sentiment = state.get("sentiment") or {}
    recommendation = state.get("recommendation") or {}
    signals = set(behavior.get("signals") or [])
    emotion = sentiment.get("emotion", "neutral")
    intent = state.get("intent", "customer_support_faq")
    score = float(behavior.get("engagement_score", 0) or 0)

    should_consider_engagement = bool(behavior.get("should_consider_engagement", False))

    should_engage = (
        should_consider_engagement
        or score >= 0.25
        or sentiment.get("needs_gentle_prompt", False)
        or intent in {"security_fraud_assistance", "abandoned_form_recovery"}
    )

    recommendation_name = recommendation.get("name")

    page = behavior.get("page", "").lower()
    page_category = behavior.get("page_category", "banking")
    recommendation_name = recommendation.get("name")

    smart_messages = {
        "loan": "Looking for the best loan offers? I can compare rates, EMI plans, and eligibility in seconds.",
        "card": "Would you like me to compare these credit cards for you? I can highlight rewards, fees, and benefits.",
        "investment": "Can I recommend an investment plan based on your needs and time horizon?",
        "account": "Can I help you open the right savings or digital account without paperwork?",
        "support": "Need help with banking support, transactions, or account issues? I’m here to assist.",
        "banking": "Hi! Need help finding the right banking product?"
    }

    exit_messages = {
        "loan": "Before you leave, I can help finalize your loan options and compare EMI plans.",
        "card": "Before you leave, I can help you compare credit card rewards, fees, and eligibility.",
        "investment": "Before you leave, I can recommend the best investment or savings option for your goals.",
        "account": "Before you leave, I can help you open the right savings or digital account quickly.",
        "support": "Before you leave, I can answer your banking support question or resolve your account issue.",
        "banking": "Before you leave, would you like a quick answer on NexGen Bank products or services?"
    }

    message_rules = [
        (lambda: "form_abandoned" in signals, "Need a hand finishing that form? I can explain the fields or help you choose the right product."),
        (lambda: "exit_intent" in signals and page_category in exit_messages, exit_messages[page_category]),
        (lambda: "exit_intent" in signals, "Before you leave, I can answer one quick banking question or help recover your application."),
        (lambda: "negative_engagement" in signals, "I can help resolve the issue you encountered and support your banking request."),
        (lambda: "search_repeat" in signals, "I found several relevant banking answers. Want me to compare the best options for you?"),
        (lambda: "faq_repeat" in signals, "I can answer your banking questions directly so you don’t have to search multiple FAQs."),
        (lambda: "emi_interest" in signals, "I can help calculate your EMI instantly and compare the best loan options."),
        (lambda: "repeat_visit" in signals, smart_messages.get(page_category, smart_messages["banking"])),
        (lambda: "high_intent_page" in signals, smart_messages.get(page_category, smart_messages["banking"])),
        (lambda: "deep_scroll" in signals, "You’ve been reviewing options carefully. I can help simplify the best choices for you."),
        (lambda: "scroll_no_action" in signals, "I can help you find the right banking solution without scrolling further."),
        (lambda: "button_hover_hesitation" in signals, "Looks like you are considering this option. I can quickly explain it or compare it for you."),
        (lambda: emotion == "frustrated", "I can help sort this out. Tell me what went wrong and I will guide you step by step."),
        (lambda: emotion == "urgent", "I can help with urgent banking support. If this is fraud or a lost card, act quickly and avoid sharing sensitive details."),
        (lambda: bool(recommendation_name), f"Based on your browsing, I recommend {recommendation_name}. I can explain why it fits your needs."),
    ]

    message = next((text for condition, text in message_rules if condition()), smart_messages.get(page_category, smart_messages["banking"]))

    return {
        "should_engage": should_engage,
        "engagement_message": message if should_engage else None,
        "decision": {
            "should_engage": should_engage,
            "reason": ", ".join(sorted(signals)) or emotion or "no strong signal",
            "score": score,
        },
    }
