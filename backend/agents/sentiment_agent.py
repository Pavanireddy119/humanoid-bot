CONFUSION_WORDS = {"confused", "stuck", "help", "how", "why", "which", "explain", "not sure"}
FRUSTRATION_WORDS = {"angry", "frustrated", "annoyed", "bad", "issue", "problem", "failed", "error"}
URGENCY_WORDS = {"urgent", "immediately", "fraud", "scam", "lost", "blocked", "unauthorized"}


EMOTION_RULES = [
    (lambda text, signals: any(word in text for word in URGENCY_WORDS), "urgent", 0.95),
    (lambda text, signals: any(word in text for word in FRUSTRATION_WORDS), "frustrated", 0.8),
    (lambda text, signals: any(word in text for word in CONFUSION_WORDS) or "form_abandoned" in signals, "confused", 0.7),
    (lambda text, signals: "button_hover_hesitation" in signals or "idle_time" in signals, "hesitant", 0.6),
]


def detect_sentiment_node(state: dict) -> dict:
    """Sentiment Agent.

    Detects broad customer emotion from chat text and behavior signals. This is
    deliberately lightweight; it can be replaced with an LLM classifier later.
    """
    text = (state.get("message") or "").lower()
    behavior_summary = state.get("behavior_summary") or {}
    signals = set(behavior_summary.get("signals") or [])

    _, emotion, score = next((rule for rule in EMOTION_RULES if rule[0](text, signals)), (None, "neutral", 0.0))

    return {
        "sentiment": {
            "emotion": emotion,
            "score": score,
            "needs_gentle_prompt": emotion in {"confused", "frustrated", "hesitant", "urgent"},
        }
    }
