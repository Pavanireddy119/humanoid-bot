def analyze_behavior_node(state: dict) -> dict:
    """Behavior Analysis Agent.

    Turns raw website events into simple signals that later agents can use.
    Enhanced to detect all specific popup trigger conditions:
    1. User stays long time on a page (2+ minutes for loan pages, 90+ seconds for others)
    2. Repeated visits to same page (high interest indicator)
    3. User becomes idle (no movement/clicks)
    4. Repeated failed actions (multiple submits, form errors)
    5. Scrolling without taking action
    6. Exit intent detection
    7. High-intent pages (loan, pricing, checkout, application forms)
    8. After user completes an action

    The agent is intentionally rule-based so it is fast, predictable, and easy
    for beginners to tune.
    """
    behavior = state.get("behavior", {}) or {}
    page = behavior.get("page", "home").lower()
    time_spent = float(behavior.get("time_spent", 0) or 0)
    scroll_depth = float(behavior.get("scroll_depth", 0) or 0)
    repeated_visits = int(behavior.get("repeated_page_visits", 0) or 0)
    form_abandoned = bool(behavior.get("form_abandoned", False))
    exit_intent = bool(behavior.get("exit_intent", False))
    recent_events = behavior.get("recent_events", []) or []

    # High-intent pages that always need monitoring
    high_intent_pages = {
        "loan", "loans", "credit-card", "cards", "pricing", 
        "checkout", "apply", "application", "form", "account-open",
        "investment", "investments", "fixed-deposit"
    }
    is_high_intent_page = any(keyword in page for keyword in high_intent_pages)

    # Loan pages need special threshold (2+ minutes)
    is_loan_page = any(keyword in page for keyword in {"loan", "loans", "mortgage", "emi"})

    # Parse recent events for advanced pattern detection
    event_types = [event.get("event_type") for event in recent_events if isinstance(event, dict)]
    metadata_items = [
        event.get("metadata") or {}
        for event in recent_events
        if isinstance(event, dict)
    ]
    click_count = sum(1 for event_type in event_types if event_type == "click")
    search_queries = [metadata.get("search_query") for event_type, metadata in zip(event_types, metadata_items) if event_type == "search_query"]

    search_repeat = "search_repeat" in event_types or len(search_queries) >= 2
    faq_repeat = "faq_repeat" in event_types
    emi_interest = "emi_interest" in event_types or "emi" in page
    negative_engagement = "negative_engagement" in event_types
    comparison_intent = "comparison_intent" in event_types
    product_navigation = comparison_intent or (click_count >= 2 and repeated_visits >= 2)

    # Detect idle time (no movement/clicks for extended period)
    idle_detected = any(
        event_type in {"no_scroll_idle", "time_spent", "idle_check"}
        or bool(metadata.get("no_scroll_idle"))
        for event_type, metadata in zip(event_types, metadata_items)
    )

    # Detect button hover hesitation
    hover_hesitation = any(
        event_type == "button_hover_hesitation"
        or bool(metadata.get("button_hover_hesitation"))
        for event_type, metadata in zip(event_types, metadata_items)
    )

    # Detect repeated failed actions (multiple submits, form errors)
    failed_actions = sum(1 for event_type in event_types if event_type in {
        "form_error", "submit_failed", "validation_error", 
        "repeated_submit", "input_error"
    })
    has_failed_actions = failed_actions >= 2

    # Detect scrolling without action (deep scroll but no clicks on CTAs)
    has_scrolled_without_action = (
        scroll_depth >= 80 and 
        click_count <= 1 and 
        time_spent >= 30
    )

    # Detect action completion (form submitted, calculation done, etc.)
    action_completed = any(
        event_type in {"form_submit", "calculation_done", "account_created", "search_completed"}
        for event_type in event_types
    )

    # Build signals list based on all trigger conditions
    signals = []
    
    # 1. Long time on page
    if is_loan_page and time_spent >= 120:
        signals.append("long_time_loan_page")
    elif time_spent >= 90:
        signals.append("long_time_on_page")
    
    # 2. Repeated visits to same page
    if repeated_visits >= 2:
        signals.append("repeat_visit")
    if repeated_visits >= 3:
        signals.append("high_repeat_visit")
    
    # 3. User idle
    if idle_detected or (time_spent >= 60 and click_count == 0):
        signals.append("idle_time")
    
    # 4. Repeated failed actions
    if has_failed_actions:
        signals.append("failed_actions")
    
    # 5. Scrolling without action
    if has_scrolled_without_action:
        signals.append("scroll_no_action")
    
    # 6. Exit intent
    if exit_intent:
        signals.append("exit_intent")
    
    # 7. High-intent page
    if is_high_intent_page:
        signals.append("high_intent_page")
    
    # 8. Action completed
    if action_completed:
        signals.append("action_completed")
    
    # Additional signals
    if form_abandoned:
        signals.append("form_abandoned")
    if hover_hesitation:
        signals.append("button_hover_hesitation")
    if search_repeat:
        signals.append("search_repeat")
    if faq_repeat:
        signals.append("faq_repeat")
    if emi_interest:
        signals.append("emi_interest")
    if negative_engagement:
        signals.append("negative_engagement")
    if product_navigation:
        signals.append("product_navigation")
    if scroll_depth >= 70:
        signals.append("deep_scroll")
    if click_count >= 2:
        signals.append("active_comparison")

    # Calculate engagement score with weighted factors
    # Higher scores indicate stronger need for intervention
    risk_score = min(
        1.0,
        (0.30 if form_abandoned else 0)
        + (0.25 if exit_intent else 0)
        + (0.25 if has_failed_actions else 0)
        + (0.22 if hover_hesitation else 0)
        + (0.18 if search_repeat else 0)
        + (0.18 if faq_repeat else 0)
        + (0.16 if emi_interest else 0)
        + (0.15 if negative_engagement else 0)
        + (0.15 if (is_loan_page and time_spent >= 120) else 0)
        + (0.12 if (time_spent >= 90 and not is_loan_page) else 0)
        + (0.15 if idle_detected or (time_spent >= 60 and click_count == 0) else 0)
        + (0.12 if has_scrolled_without_action else 0)
        + (0.10 if repeated_visits >= 3 else 0)
        + (0.08 if repeated_visits >= 2 else 0)
        + (0.10 if is_high_intent_page else 0)
        + (0.05 if product_navigation else 0)
    )

    # Determine if popup should be shown based on comprehensive criteria
    # Avoid showing: on page load, too frequently, or without strong signals
    should_consider_engagement = (
        # Strong individual signals
        form_abandoned or
        exit_intent or
        has_failed_actions or
        (is_loan_page and time_spent >= 120) or
        (time_spent >= 90 and (idle_detected or hover_hesitation)) or
        repeated_visits >= 3 or
        # Combined moderate signals
        (risk_score >= 0.35) or
        # High-intent page with any engagement
        (is_high_intent_page and time_spent >= 45 and (scroll_depth >= 50 or click_count >= 1))
    )

    return {
        "behavior_summary": {
            "page": page,
            "page_category": (
                "loan" if is_loan_page else
                "card" if "card" in page or "credit" in page else
                "investment" if "invest" in page else
                "account" if "account" in page or "open" in page else
                "support" if "support" in page or "faq" in page else
                "banking"
            ),
            "time_spent": time_spent,
            "scroll_depth": scroll_depth,
            "repeated_page_visits": repeated_visits,
            "form_abandoned": form_abandoned,
            "exit_intent": exit_intent,
            "hover_hesitation": hover_hesitation,
            "idle_detected": idle_detected,
            "search_repeat": search_repeat,
            "faq_repeat": faq_repeat,
            "emi_interest": emi_interest,
            "negative_engagement": negative_engagement,
            "product_navigation": product_navigation,
            "click_count": click_count,
            "failed_actions": failed_actions,
            "has_failed_actions": has_failed_actions,
            "has_scrolled_without_action": has_scrolled_without_action,
            "action_completed": action_completed,
            "is_high_intent_page": is_high_intent_page,
            "is_loan_page": is_loan_page,
            "signals": signals,
            "engagement_score": round(risk_score, 2),
            "should_consider_engagement": should_consider_engagement,
        },
    }