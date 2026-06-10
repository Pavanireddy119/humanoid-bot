const configuredApiBase = new URLSearchParams(window.location.search).get("api");
const sameOriginApi = window.location.origin
    && window.location.origin !== "null"
    && window.location.protocol !== "file:"
    && ["8000", "8010"].includes(window.location.port);
const DEFAULT_API_BASE = "http://127.0.0.1:8000";
const API_BASE = configuredApiBase || (sameOriginApi ? window.location.origin : DEFAULT_API_BASE);
const API_FALLBACKS = Array.from(new Set([
    API_BASE,
    DEFAULT_API_BASE,
    "http://127.0.0.1:8001",
    "http://localhost:8001",
    "http://localhost:8000",
    "http://127.0.0.1:8010",
    "http://localhost:8010"
]));
const SESSION_KEY = "nexgen_bank_session_id";
const CHAT_KEY = "nexgen_bank_chat_history";
const DISMISSED_KEY = "nexgen_bank_assistant_dismissed_until";
const INITIAL_POPUP_SESSION_KEY = "nexgen_bank_initial_popup_shown";
const PAGE_KEY_PREFIX = "nexgen_page_visits_";
const ANALYTICS_KEY = "nexgen_bank_analytics";
const DAY_MS = 24 * 60 * 60 * 1000;
const INITIAL_WELCOME_DELAY_MS = 1000;
const DISMISS_COOLDOWN_MS = DAY_MS;
const POPUP_COOLDOWN_MS = DAY_MS;
const BUBBLE_COOLDOWN_MS = 5 * 60 * 1000; // 5 minutes
const BUBBLE_DISPLAY_MS = 12000;
const IDLE_POPUP_MIN_MS = 20000;
const IDLE_POPUP_MAX_MS = 30000;
const PASSIVE_POPUP_DELAY_MS = 10000;
const PASSIVE_HOVER_DELAY_MS = 1800;
const PASSIVE_MOVEMENT_DELAY_MS = 12000;
const LOAN_HOVER_DELAY_MS = 700;
const BUTTON_HOVER_DELAY_MS = 700;
const FORM_HESITATION_MS = 15000;
const PRODUCT_INTEREST_TIME_MS = 20000;
const SEARCH_QUERY_WINDOW_MS = 120000;
const SEARCH_REPEAT_THRESHOLD = 2;
const FAQ_REPEAT_THRESHOLD = 2;
const EMI_CALCULATOR_INTERACTIONS = 2;
const MOBILE_TAP_THRESHOLD = 6;
const MOBILE_SCROLL_SESSION_MS = 22000;
const COMPARISON_INTENT_WINDOW_MS = 30000;
const NEGATIVE_CLICK_WINDOW_MS = 2500;
const NEGATIVE_CLICK_THRESHOLD = 4;
const LONG_SESSION_THRESHOLD_MS = 180 * 1000;
const EXIT_INTENT_BUFFER_MS = 800;
const EXIT_UPWARD_VELOCITY_THRESHOLD = 1.05;
const EXIT_TOP_ZONE_PX = 80;
const RAPID_SCROLL_EVENTS_MIN = 3;
const RAPID_SCROLL_WINDOW_MS = 2000;
const RAPID_SCROLL_SPEED_THRESHOLD = 30; // pixels per scroll event average (lowered to detect faster)

// Testing flag: when true, hover/rapid-scroll popup conditions bypass dismissal cooldowns.
// WARNING: temporary — revert to `false` after testing in production.
const TEST_BYPASS_HOVER_POPUP = false;

const page = document.body.dataset.page || "home";
const isMobileUser = /Mobi|Android|iPhone|iPad|iPod|Windows Phone/i.test(navigator.userAgent) || navigator.maxTouchPoints > 0;
const sessionId = getSessionId();
const startedAt = Date.now();
let maxScroll = 0;
let hasOpened = false;
let assistantDismissedUntil = getDismissedUntil();
let formTouched = false;
let formSubmitted = false;
let workingApiBase = API_BASE;
let clickCount = 0;
let scrollTriggerSent = false;
let formHelpTimer = null;
let buttonHoverTimer = null;
let buttonHoverPopupTimer = null;
let idlePopupTimer = null;
let passiveHoverTimer = null;
let passiveMovementTimer = null;
let lastHoverTarget = null;
let lastClickAt = Date.now();
let movementWithoutClickCount = 0;
let assistantMinimized = false;
let hasScrolled = false;
let closeAttempted = false;
let scrollTimes = [];
let lastScrollY = window.scrollY;
let scrollDirections = [];
let scrollDistances = [];
let rapidScrollTriggered = false;
let loanHoverTimer = null;
let loanHoverPopupTriggered = false;
let pageIntentPopupTriggered = false;
let welcomeAssistantTimer = null;
let longSessionTriggered = false;
let scrollConfusionTriggered = false;
let productInterestTriggered = false;
let repeatedProductPopupTriggered = false;
let faqPopupTriggered = false;
let searchPopupTriggered = false;
let comparisonPopupTriggered = false;
let calculatorPopupTriggered = false;
let mobileEngagementTriggered = false;
let negativeEngagementTriggered = false;
let exitIntentTriggered = false;
let lastBubbleMessage = null;
let bubbleTimer = null;
let formHesitationTimer = null;
let proactiveBubble = null;
let bubbleCooldownUntil = 0;
let popupRetryTimer = null;
let searchHistory = [];
let faqHistory = [];
let productNavHistory = [];
let lastAssistantProductTopic = null;
let lastAssistantProductPrompt = "";
let calculatorInteractions = 0;
let mobileTapHistory = [];
let mobileScrollStart = 0;
let negativeClickTracker = { lastElement: null, count: 0, lastTime: 0 };
const MOUSE_MOVE_THROTTLE_MS = 250;
let lastMouseMove = 0;
let lastMouseY = window.innerHeight;
let lastMouseMoveAt = Date.now();
let activityIdleTimer = null;
let analyticsState = loadAnalyticsState();

// Track last trigger timestamps so popups can re-fire after cooldowns.
const LAST_TRIGGER_KEY = 'nexgen_last_triggers';
let lastTriggers = (() => {
    try {
        return JSON.parse(sessionStorage.getItem(LAST_TRIGGER_KEY) || '{}');
    } catch (e) {
        return {};
    }
})();
function saveLastTriggers() {
    try { sessionStorage.setItem(LAST_TRIGGER_KEY, JSON.stringify(lastTriggers)); } catch (e) {}
}
function canTriggerType(type, cooldown = POPUP_COOLDOWN_MS) {
    const last = lastTriggers[type] || 0;
    return Date.now() - last >= cooldown;
}
function markTriggered(type) {
    lastTriggers[type] = Date.now();
    saveLastTriggers();
}


function getSessionId() {
    let id = localStorage.getItem(SESSION_KEY);
    if (!id) {
        id = window.crypto && window.crypto.randomUUID
            ? window.crypto.randomUUID()
            : `session-${Date.now()}-${Math.random().toString(16).slice(2)}`;
        localStorage.setItem(SESSION_KEY, id);
    }
    return id;
}

function getDismissedUntil() {
    const stored = Number(localStorage.getItem(DISMISSED_KEY) || "0");
    if (!stored || stored <= Date.now()) {
        localStorage.removeItem(DISMISSED_KEY);
        return 0;
    }
    // Return the stored dismissed-until timestamp if still in the future.
    return stored;
}

function loadAnalyticsState() {
    const defaults = {
        page_visit_counts: {},
        search_queries: [],
        faq_interactions: 0,
        emi_engagements: 0,
        mobile_taps: 0,
        product_navigations: [],
        last_engagement_type: null,
        created_at: Date.now(),
    };

    try {
        const stored = JSON.parse(localStorage.getItem(ANALYTICS_KEY) || "{}");
        return Object.assign({}, defaults, stored);
    } catch (error) {
        console.warn("Analytics state cleared due to parse error", error);
        localStorage.removeItem(ANALYTICS_KEY);
        return defaults;
    }
}

function saveAnalyticsState() {
    try {
        localStorage.setItem(ANALYTICS_KEY, JSON.stringify(analyticsState));
    } catch (error) {
        console.warn("Unable to save analytics state", error);
    }
}

function pageVisitCount() {
    const key = PAGE_KEY_PREFIX + page;
    const count = Number(localStorage.getItem(key) || "0") + 1;
    localStorage.setItem(key, String(count));
    analyticsState.page_visit_counts[page] = count;
    saveAnalyticsState();
    return count;
}

function getIdleDelayMs() {
    return IDLE_POPUP_MIN_MS + Math.floor(Math.random() * (IDLE_POPUP_MAX_MS - IDLE_POPUP_MIN_MS + 1));
}

function getPageCategory(pageName) {
    const lower = (pageName || "").toLowerCase();
    if (lower.includes("loan")) return "loan";
    if (lower.includes("card") || lower.includes("credit")) return "card";
    if (lower.includes("invest")) return "investment";
    if (lower.includes("insurance")) return "insurance";
    return null;
}

function getIntentFromInteraction(data) {
    if (!data) return "banking_assistance";
    const { pageCategory, triggerType, query } = data;
    if (triggerType === "form_hesitation") return "form_help";
    if (triggerType === "high_intent") return "apply_flow";
    if (triggerType === "product_interest") return pageCategory ? `${pageCategory}_interest` : "product_interest";
    if (triggerType === "comparison_intent") return "comparison_help";
    if (triggerType === "search_repeat") return "search_assistance";
    if (triggerType === "faq_repeat") return "faq_support";
    if (triggerType === "emi_interest") return "emi_advice";
    if (triggerType === "exit_intent") return "retention";
    if (triggerType === "negative_engagement") return "support_offer";
    if (triggerType === "scroll_confusion") return "contextual_help";
    return query ? "banking_assistance" : "engagement";
}

function personalizeEngagementMessage(triggerType, metadata = {}) {
    const category = metadata.pageCategory || getPageCategory(page) || "banking";
    const searchFragment = metadata.searchQuery ? metadata.searchQuery.trim() : "";

    const messages = {
        idle_time: "Hi! Need help finding the right banking service?",
        product_interest: {
            loan: "Looks like you’re comparing loans. I can guide you to the best EMI and eligibility options.",
            card: "Still comparing credit cards? I can help you choose the best one.",
            investment: "Need help choosing the right investment plan? I can compare options for you.",
            insurance: "Looking at insurance choices? I can explain coverage, premium, and benefits.",
            banking: "I can help you compare banking products and find the best fit for your goals.",
        },
        repeated_visit: {
            loan: "Still comparing home loan offers? I can help you pick the best rate and EMI plan.",
            card: "Still comparing credit cards? I can help you choose the best one.",
            investment: "Returning to investments? I can help you continue where you left off.",
            insurance: "Still reviewing insurance? I can help you narrow the best coverage.",
            banking: "Welcome back! Would you like to continue where you left off?",
        },
        scroll_confusion: "I noticed repeated scrolling while you compare options. Want me to explain the most relevant products?",
        form_hesitation: "Need help filling this application form? I can guide you step by step.",
        exit_intent: "Before you leave, would you like assistance with your banking needs?",
        search_repeat: searchFragment ? `I found multiple ${category} options for you. Want a quick comparison?` : "I found multiple banking options for you. Want help comparing them?",
        comparison_intent: "Would you like me to compare these banking products for you?",
        faq_repeat: "I can answer your banking questions quickly. Would you like live AI support?",
        emi_interest: "I can help you find a loan with lower EMI options.",
        mobile_engagement: "I’m here to help — tap to open assistant for instant banking guidance.",
        high_intent: "I’m ready to guide you through the next step. Would you like my help?",
        negative_engagement: "Looks like you need assistance. I’m here to help.",
        long_session: "You’ve been browsing for a while. Can I recommend the best banking options for your needs?",
        default: "I’m here to help you find the right banking solution.",
    };

    const messageSet = messages[triggerType] || messages.default;
    if (typeof messageSet === "object") {
        return messageSet[category] || messageSet.banking || messages.default;
    }
    return messageSet;
}

function shouldOpenAssistantDirectly(triggerType) {
    if (triggerType === "high_intent" || triggerType === "form_hesitation") {
        return true;
    }
    if (triggerType === "exit_intent") {
        return !isMobileUser;
    }
    return false;
}

function clearProactiveBubble() {
    if (bubbleTimer) {
        clearTimeout(bubbleTimer);
        bubbleTimer = null;
    }
    if (proactiveBubble) {
        proactiveBubble.remove();
        proactiveBubble = null;
    }
    document.querySelectorAll(".ai-launcher-wrapper.proactive").forEach((node) => node.classList.remove("proactive"));
}

function showProactiveBubble(message, metadata = {}) {
    if (!canShowAssistantPrompt() || isAssistantOpen()) return;
    const now = Date.now();
    if (now < bubbleCooldownUntil) return;
    if (!message || message === lastBubbleMessage) return;

    clearProactiveBubble();
    bubbleCooldownUntil = now + BUBBLE_COOLDOWN_MS;
    lastBubbleMessage = message;

    const root = document.getElementById("assistant-root");
    if (!root) return;

    proactiveBubble = document.createElement("div");
    proactiveBubble.className = "ai-proactive-bubble";
    proactiveBubble.innerHTML = `
        <div class="ai-proactive-copy">
            <div class="ai-proactive-avatar"></div>
            <div>
                <div class="ai-proactive-title">${escapeHtml(message)}</div>
                <div class="ai-proactive-subtitle">Tap to open ADYA for a quick answer.</div>
            </div>
        </div>
        <div class="ai-proactive-quick-actions">
            <button type="button" data-prompt="Tell me about personal loans">Personal Loans</button>
            <button type="button" data-prompt="Tell me about home loans">Home Loans</button>
            <button type="button" data-prompt="Tell me about savings accounts">Savings Accounts</button>
            <button type="button" data-prompt="Recommend credit cards for me">Credit Cards</button>
            <button type="button" data-prompt="Tell me about fixed deposits">Fixed Deposits</button>
            <button type="button" data-chat="true">Chat with AI</button>
        </div>
        <div class="ai-proactive-actions">
            <button type="button" class="ai-proactive-btn">Open ADYA</button>
            <button type="button" class="ai-proactive-minimize" aria-label="Minimize">-</button>
            <button type="button" class="ai-proactive-close" aria-label="Dismiss">x</button>
        </div>
    `;

    root.appendChild(proactiveBubble);
    track("popup_impression", {
        element: metadata.triggerType || "smart_popup",
        metadata: { trigger_type: metadata.triggerType || "smart_popup", message }
    });
    document.querySelectorAll(".ai-launcher-wrapper").forEach((node) => node.classList.add("proactive"));

    proactiveBubble.querySelector(".ai-proactive-btn").addEventListener("click", () => {
        track("popup_click", {
            element: "open_adya",
            metadata: { trigger_type: metadata.triggerType || "smart_popup", clicked: true }
        });
        clearProactiveBubble();
        forceOpenAssistant(message);
    });
    proactiveBubble.querySelectorAll(".ai-proactive-quick-actions button").forEach((button) => {
        button.addEventListener("click", () => {
            track("popup_click", {
                element: button.textContent.trim(),
                metadata: { trigger_type: metadata.triggerType || "smart_popup", clicked: true }
            });
            clearProactiveBubble();
            if (button.dataset.chat === "true") {
                openAssistant(undefined, true);
                return;
            }
            forceOpenAssistant(button.dataset.prompt || button.textContent.trim());
        });
    });
    proactiveBubble.querySelector(".ai-proactive-minimize").addEventListener("click", (event) => {
        event.stopPropagation();
        clearProactiveBubble();
    });
    proactiveBubble.querySelector(".ai-proactive-close").addEventListener("click", (event) => {
        event.stopPropagation();
        track("popup_dismiss", {
            element: "close",
            metadata: { trigger_type: metadata.triggerType || "smart_popup", clicked: false }
        });
        dismissAssistantPrompt(DISMISS_COOLDOWN_MS);
        clearProactiveBubble();
    });

    bubbleTimer = setTimeout(clearProactiveBubble, BUBBLE_DISPLAY_MS);
}

function triggerAssistantEngagement(triggerType, overrideMessage, openNow = false, metadata = {}) {
    if (isAssistantOpen()) return;
    analyticsState.last_engagement_type = triggerType;
    saveAnalyticsState();

    const message = overrideMessage || personalizeEngagementMessage(triggerType, metadata);
    if (!canShowAssistantPrompt()) return;
    markTriggered(triggerType);
    showProactiveBubble(message, { ...metadata, triggerType });
}

function inferPageInterest() {
    const category = getPageCategory(page);
    if (category) {
        return category;
    }
    const insuranceSection = document.querySelector('[id*="insurance" i], [class*="insurance" i], [data-section*="insurance" i]');
    if (insuranceSection) return "insurance";
    return null;
}

function getButtonHoverTopic(control) {
    const explicitTopic = (control.dataset.topic || "").toLowerCase().trim();
    if (explicitTopic) {
        if (/(loan|loans)/.test(explicitTopic)) return "loans";
        if (/(card|cards|credit|credit-card|credit cards)/.test(explicitTopic)) return "credit cards";
        if (/(invest|investment|investments|sip|mutual fund|fd|fixed deposit|recurring deposit|rd|deposit)/.test(explicitTopic)) return "investments";
        if (/(account|accounts|savings|current account|digital account|salary account|student account|joint account|nri account)/.test(explicitTopic)) return "accounts";
        if (/(support|help|faq|customer service|contact us|complaint|query)/.test(explicitTopic)) return "support";
        if (/(insurance|coverage|premium|claim|policy)/.test(explicitTopic)) return "insurance";
    }

    const text = (control.dataset.track || control.textContent || "").toLowerCase();
    if (!text) return null;
    if (/(loan|emi|mortgage|borrow|home loan|personal loan|auto loan|car loan)/.test(text)) return "loans";
    if (/(card|credit|cashback|reward|visa|mastercard|amex)/.test(text)) return "credit cards";
    if (/(invest|investment|sip|mutual fund|fd|fixed deposit|recurring deposit|rd|deposit)/.test(text)) return "investments";
    if (/(account|open account|savings|current account|digital account|salary account|student account|joint account|nri account)/.test(text)) return "accounts";
    if (/(support|help|faq|customer service|contact us|complaint|query)/.test(text)) return "support";
    if (/(insurance|coverage|premium|claim|policy)/.test(text)) return "insurance";
    return null;
}

function getButtonHoverPopupMessage(control) {
    const topic = getButtonHoverTopic(control);
    if (!topic) return null;
    switch (topic) {
        case "loans":
            return "Need help with loans? I can explain eligibility, EMI, and interest options for home, car, and personal loans.";
        case "credit cards":
            return "Looking at credit cards? I can recommend the best cashback, travel rewards, or premium card for your spending pattern.";
        case "investments":
            return "Want help choosing investments? I can compare savings, fixed deposits, recurring deposits, and mutual funds.";
        case "accounts":
            return "Need help opening an account? I can guide you through the right savings or digital account and required documents.";
        case "support":
            return "Need banking support? I can answer your questions about transactions, net banking, documentation, and account services.";
        case "insurance":
            return "Interested in insurance? I can explain coverage, premiums, and the right protection plan for you.";
        default:
            return null;
    }
}

function getTopicFromAssistantPrompt(message) {
    const lower = (message || "").toLowerCase();
    if (/(loan|emi|mortgage|borrow|home loan|personal loan|car loan|auto loan)/.test(lower)) return "loans";
    if (/(credit card|card|cashback|reward|annual fee|lounge)/.test(lower)) return "credit cards";
    if (/(investment|invest|fixed deposit|recurring deposit|mutual fund|fd|rd|sip|deposit)/.test(lower)) return "investments";
    if (/(account|savings|current account|digital account|open an account)/.test(lower)) return "accounts";
    if (/(insurance|coverage|premium|claim|policy)/.test(lower)) return "insurance";
    if (/(support|transaction|net banking|documentation|customer)/.test(lower)) return "support";
    return null;
}

function isAffirmativeReply(text) {
    return /^(yes|yeah|yep|sure|ok|okay|yup|please|haan|ha|s|yes please)\.?$/i.test((text || "").trim());
}

function getProductExplanationQuery(topic) {
    switch (topic) {
        case "loans":
            return "Please explain NexGen Bank loan products and loan options, including EMI, eligibility, interest rates, tenure, processing fees, and features.";
        case "credit cards":
            return "Please explain NexGen Bank credit card products, including cashback cards, travel rewards cards, premium cards, benefits, fees, eligibility, and credit limits.";
        case "investments":
            return "Please explain NexGen Bank investment products, including savings accounts, fixed deposits, recurring deposits, mutual funds, interest rates, minimum amount, features, and risks.";
        case "accounts":
            return "Please explain NexGen Bank account products, account opening, savings accounts, minimum balance, documents, and digital banking features.";
        case "insurance":
            return "Please explain NexGen Bank insurance products, coverage, premiums, claims, and policy options.";
        case "support":
            return "Please explain NexGen Bank support options for transactions, net banking, documentation, account services, and complaints.";
        default:
            return "";
    }
}

function scheduleButtonHoverPopup(control) {
    if (isAssistantOpen()) return;
    clearTimeout(buttonHoverPopupTimer);
    const message = getButtonHoverPopupMessage(control) || "I can help you with this smart banking option.";
    const elementLabel = control.dataset.track || control.dataset.openChat || control.textContent.trim().slice(0, 80);
    console.debug && console.debug('scheduleButtonHoverPopup', { element: elementLabel });
    buttonHoverPopupTimer = setTimeout(() => {
        track("button_hover_hesitation", {
            element: elementLabel,
            metadata: { button_hover_hesitation: true }
        });
        triggerAssistantEngagement('button_hover_hesitation', message, false, { pageCategory: inferPageInterest() });
    }, BUTTON_HOVER_DELAY_MS);
}

function setupButtonHoverPopup() {
    const hoverControls = document.querySelectorAll('[data-open-chat], [data-track]');
    hoverControls.forEach((control) => {
        if (control.closest('#assistant-root')) return;
        if (control.matches('#assistant-launcher, .ai-chat-panel, .ai-launcher-wrapper, .ai-launcher-circular, #assistant-panel, #assistant-form')) return;
        control.addEventListener('mouseenter', () => scheduleButtonHoverPopup(control));
        control.addEventListener('mouseleave', () => clearTimeout(buttonHoverPopupTimer));
    });
}

function getBankingQueryType(query) {
    if (!query) return null;
    const lower = query.toLowerCase();
    if (/(loan|emi|interest|mortgage|borrow)/.test(lower)) return "loan";
    if (/(card|credit|cashback|reward|annual fee)/.test(lower)) return "card";
    if (/(invest|investment|sip|fd|mutual fund|portfolio)/.test(lower)) return "investment";
    if (/(insurance|premium|coverage|claim|policy)/.test(lower)) return "insurance";
    return null;
}

function isBankingQuery(query) {
    return Boolean(getBankingQueryType(query));
}

function setupSearchBarTracking() {
    const searchInput = document.querySelector('.ai-search-input');
    const searchForm = searchInput ? searchInput.closest('form') : null;

    const handleSearchQuery = (query) => {
        if (!query) return;
        const now = Date.now();
        searchHistory.push({ query, time: now });
        searchHistory = searchHistory.filter(item => now - item.time <= SEARCH_QUERY_WINDOW_MS);
        analyticsState.search_queries = analyticsState.search_queries || [];
        analyticsState.search_queries.push({ query, time: now });
        saveAnalyticsState();

        track('search_query', {
            element: query,
            metadata: { search_query: query, page_category: inferPageInterest() }
        });

        if (searchHistory.length >= SEARCH_REPEAT_THRESHOLD && canTriggerType('search_repeat')) {
            markTriggered('search_repeat');
            triggerAssistantEngagement('search_repeat', null, false, { searchQuery: query });
            track('search_repeat', {
                element: query,
                metadata: { search_query: query, page_category: inferPageInterest() }
            });
        }
    };

    if (searchForm) {
        searchForm.addEventListener('submit', (event) => {
            const query = searchInput?.value.trim();
            if (query) handleSearchQuery(query);
        });
    }
    if (searchInput) {
        searchInput.addEventListener('keydown', (event) => {
            if (event.key !== 'Enter') return;
            const query = searchInput.value.trim();
            if (query) handleSearchQuery(query);
        });
    }
}

function setupProductInterestDetection() {
    const productCategory = inferPageInterest();
    if (!productCategory || !canTriggerType('product_interest')) return;

    setTimeout(() => {
        if (!canTriggerType('product_interest') || isAssistantOpen()) return;
        const pageCategory = inferPageInterest();
        if (!pageCategory) return;
        markTriggered('product_interest');
        triggerAssistantEngagement('product_interest', null, false, { pageCategory });
    }, PRODUCT_INTEREST_TIME_MS);
}

function setupComparisonIntentDetection() {
    try {
        const stored = sessionStorage.getItem('nexgen_product_nav');
        if (stored) {
            productNavHistory = JSON.parse(stored) || [];
        }
    } catch (error) {
        productNavHistory = [];
    }

    const category = inferPageInterest();
    if (!category) return;
    const now = Date.now();
    productNavHistory.push({ category, page, time: now });
    productNavHistory = productNavHistory.filter(item => now - item.time <= COMPARISON_INTENT_WINDOW_MS);
    sessionStorage.setItem('nexgen_product_nav', JSON.stringify(productNavHistory));
    if (productNavHistory.length >= 2 && canTriggerType('comparison_intent')) {
        markTriggered('comparison_intent');
        triggerAssistantEngagement('comparison_intent', null, false, { pageCategory: category });
    }
}

function setupFaqInteractionDetection() {
    document.querySelectorAll('a[href*="faq" i], a[href*="support" i], [data-faq], .faq-toggle, .support-link').forEach((link) => {
        link.addEventListener('click', () => {
            faqHistory.push(Date.now());
            faqHistory = faqHistory.filter(time => Date.now() - time <= SEARCH_QUERY_WINDOW_MS);
            analyticsState.faq_interactions += 1;
            saveAnalyticsState();
            if (faqHistory.length >= FAQ_REPEAT_THRESHOLD && canTriggerType('faq_repeat')) {
                markTriggered('faq_repeat');
                triggerAssistantEngagement('faq_repeat');
            }
        });
    });
}

function setupCalculatorEngagement() {
    const calculatorSelectors = '[id*="emi" i], [class*="emi" i], [id*="calculator" i], [class*="calculator" i], [data-widget*="emi" i], [data-widget*="calculator" i]';
    document.querySelectorAll(calculatorSelectors).forEach((element) => {
        element.addEventListener('click', () => {
            calculatorInteractions += 1;
            analyticsState.emi_engagements += 1;
            saveAnalyticsState();
            if (calculatorInteractions >= EMI_CALCULATOR_INTERACTIONS && canTriggerType('emi_interest')) {
                markTriggered('emi_interest');
                triggerAssistantEngagement('emi_interest');
            }
        });
    });
}

function setupFormHesitation() {
    document.querySelectorAll('form').forEach((form) => {
        const inputs = form.querySelectorAll('input, textarea, select');
        inputs.forEach((field) => {
            field.addEventListener('focus', () => {
                if (!canShowAssistantPrompt() || formSubmitted || isAssistantOpen()) return;
                clearTimeout(formHesitationTimer);
                formHesitationTimer = setTimeout(() => {
                    track('form_hesitation', {
                        form_id: form.id || form.name || 'generic_form',
                        form_abandoned: true,
                        metadata: { form_hesitation: true }
                    });
                    triggerAssistantEngagement('form_hesitation', null, false, { pageCategory: inferPageInterest() });
                }, FORM_HESITATION_MS);
            });
            field.addEventListener('input', () => {
                clearTimeout(formHesitationTimer);
            });
        });
        form.addEventListener('submit', () => {
            clearTimeout(formHesitationTimer);
        });
    });
}

function setupMobileEngagementTriggers() {
    if (!('ontouchstart' in window || navigator.maxTouchPoints > 0)) return;
    document.addEventListener('touchstart', () => {
        const now = Date.now();
        mobileTapHistory.push(now);
        mobileTapHistory = mobileTapHistory.filter(time => now - time <= MOBILE_SCROLL_SESSION_MS);
        analyticsState.mobile_taps += 1;
        saveAnalyticsState();
        if (mobileTapHistory.length >= MOBILE_TAP_THRESHOLD && canTriggerType('mobile_engagement')) {
            markTriggered('mobile_engagement');
            triggerAssistantEngagement('mobile_engagement');
        }
    }, { passive: true });

    document.addEventListener('touchmove', () => {
        if (!mobileScrollStart) {
            mobileScrollStart = Date.now();
        }
        if (Date.now() - mobileScrollStart > MOBILE_SCROLL_SESSION_MS && canTriggerType('mobile_engagement')) {
            markTriggered('mobile_engagement');
            triggerAssistantEngagement('mobile_engagement');
        }
    }, { passive: true });
}

function setupExitIntentTracking() {
    document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'hidden' && !isAssistantOpen() && canShowAssistantPrompt() && canTriggerType('exit_intent')) {
            markTriggered('exit_intent');
            track('exit_intent', { metadata: { exit_intent: true } });
            triggerAssistantEngagement('exit_intent', 'Before you go, can I help you find the best banking option for your needs?', false, { pageCategory: inferPageInterest() });
        }
    });

    if (window.history && history.pushState) {
        history.replaceState({ assistantPopup: true }, '', window.location.href);
        window.addEventListener('popstate', (event) => {
            if (!isAssistantOpen() && canShowAssistantPrompt() && canTriggerType('exit_intent')) {
                markTriggered('exit_intent');
                track('exit_intent', { metadata: { exit_intent: true } });
                triggerAssistantEngagement('exit_intent', 'Thinking of going back? I can help you finish your banking task.', false, { pageCategory: inferPageInterest() });
            }
        });
    }
}

function recordHighIntentClick(target) {
    const label = (target.dataset.track || target.textContent || '').toString().toLowerCase();
    const triggers = ["apply now", "get started", "open account", "check eligibility", "apply", "start", "open account"];
    return triggers.some((token) => label.includes(token));
}

function recordNegativeEngagement(target) {
    const now = Date.now();
    const elementId = target.dataset.track || target.textContent || target.id || 'unknown';
    if (negativeClickTracker.lastElement === elementId && now - negativeClickTracker.lastTime < NEGATIVE_CLICK_WINDOW_MS) {
        negativeClickTracker.count += 1;
    } else {
        negativeClickTracker.count = 1;
        negativeClickTracker.lastElement = elementId;
    }
    negativeClickTracker.lastTime = now;
    if (negativeClickTracker.count >= NEGATIVE_CLICK_THRESHOLD && canTriggerType('negative_engagement')) {
        markTriggered('negative_engagement');
        triggerAssistantEngagement('negative_engagement');
    }
}

function recordProductNavigationFromClick(target) {
    const href = (target.getAttribute('href') || '').toLowerCase();
    const label = (target.dataset.track || target.textContent || '').toString().toLowerCase();
    const category = getBankingQueryType(href) || getBankingQueryType(label) || inferPageInterest();
    if (!category) return;
    const now = Date.now();
    productNavHistory.push({ category, time: now });
    productNavHistory = productNavHistory.filter(item => now - item.time <= COMPARISON_INTENT_WINDOW_MS);
    if (productNavHistory.length >= 2 && canTriggerType('comparison_intent')) {
        markTriggered('comparison_intent');
        triggerAssistantEngagement('comparison_intent', null, false, { pageCategory: category });
    }
}

function reserveLongSessionEngagement() {
    if (isAssistantOpen() || !canTriggerType('long_session')) return;
    if (Date.now() - startedAt > LONG_SESSION_THRESHOLD_MS) {
        markTriggered('long_session');
        triggerAssistantEngagement('long_session');
    }
}

const repeatedVisits = pageVisitCount();

function assistantMarkup() {
    return `
        <!-- Floating Assistant Button -->
        <div id="assistant-launcher" class="ai-launcher-wrapper">
            <button class="ai-launcher-circular" type="button" aria-label="Open Ask ADYA AI Assistant">
                <div class="ai-avatar-glow-ring"></div>
                <div class="ai-launcher-avatar">
                    <img class="ai-launcher-avatar-img" src="assets/adya_avatar.png" alt="ADYA - Banking AI Assistant">
                    <span class="ai-online-indicator"></span>
                </div>
                <span id="ai-unread-badge" class="ai-unread-badge hidden" aria-label="New assistant message">1</span>
            </button>
            <div id="ai-launcher-tooltip" class="ai-launcher-tooltip" role="status">Need help? Ask ADYA</div>
            <div class="ai-launcher-text-label">Ask ADYA</div>
        </div>

        <!-- Main Chat Panel -->
        <section id="assistant-panel" class="ai-chat-panel hidden" aria-live="polite">
            <div class="ai-panel-shell">
                <header class="ai-chat-header">
                    <div class="ai-header-left">
                        <div class="ai-header-avatar">
                            <img class="ai-header-avatar-img" src="assets/adya_avatar.png" alt="ADYA - Banking AI Assistant">
                            <span class="ai-online-indicator-inner"></span>
                        </div>
                        <div class="ai-header-text">
                            <div class="ai-header-title">ADYA Banking Assistant</div>
                            <p><span class="ai-status-dot"></span>Online now</p>
                        </div>
                    </div>
                    <div class="ai-header-actions">
                        <button id="ai-minimize" class="ai-icon-btn" type="button" title="Minimize" aria-label="Minimize assistant">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <line x1="5" y1="12" x2="19" y2="12"/>
                            </svg>
                        </button>
                        <button id="ai-close" class="ai-icon-btn" type="button" title="Close">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <line x1="18" y1="6" x2="6" y2="18"/>
                                <line x1="6" y1="6" x2="18" y2="18"/>
                            </svg>
                        </button>
                    </div>
                </header>

                <div class="ai-chat-body">
                    <div id="assistant-messages" class="ai-messages-container"></div>
                    <div id="assistant-suggestions" class="ai-suggestions-container hidden"></div>
                    <div class="ai-quick-actions">
                        <button type="button" class="ai-quick-action-card" data-action="Recommend credit cards for me">
                            <strong>Credit Cards</strong>
                            <p>Cashback, travel, and rewards cards.</p>
                        </button>
                        <button type="button" class="ai-quick-action-card" data-action="Help me choose a loan">
                            <strong>Loans</strong>
                            <p>Eligibility, documents, and offers.</p>
                        </button>
                        <button type="button" class="ai-quick-action-card" data-action="Tell me about savings accounts">
                            <strong>Savings Account</strong>
                            <p>Open account, KYC, and benefits.</p>
                        </button>
                        <button type="button" class="ai-quick-action-card" data-action="Help me plan my investments">
                            <strong>Investments</strong>
                            <p>FD, RD, mutual funds, and planning.</p>
                        </button>
                        <button type="button" class="ai-quick-action-card" data-action="Calculate EMI for a loan">
                            <strong>EMI Calculator</strong>
                            <p>Estimate monthly payments quickly.</p>
                        </button>
                    </div>
                </div>

                <footer class="ai-chat-footer">
                    <form id="assistant-form" class="ai-input-form">
                        <div class="ai-input-wrapper">
                            <button type="button" class="ai-input-tool-btn" title="Attach document" aria-label="Attach document">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <path d="M21.44 11.05 12.25 20.24a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 1 1-2.83-2.83l8.49-8.48"/>
                                </svg>
                            </button>
                            <input id="assistant-input" type="text" placeholder="How can I help you today?" autocomplete="off">
                            <button type="submit" class="ai-send-btn" title="Send message">
                                <svg viewBox="0 0 24 24" fill="currentColor"><path d="M16.6915026,12.4744748 L3.50612381,13.2599618 C3.19218622,13.2599618 3.03521743,13.4170592 3.03521743,13.5741566 L1.15159189,20.0151496 C0.8376543,20.8006365 0.99,21.89 1.77946707,22.52 C2.41,22.99 3.50612381,23.1 4.13399899,22.8429026 L21.714504,14.0454487 C22.6563168,13.5741566 23.1272231,12.6315722 22.9702544,11.6889879 L4.13399899,1.16350636 C3.34915502,0.9 2.40734225,0.9 1.77946707,1.4429026 C0.994623095,2.0705983 0.837654326,3.0131826 1.15159189,3.88540137 L3.03521743,10.3264024 C3.03521743,10.4835 3.19218622,10.6405974 3.50612381,10.6405974 L16.6915026,11.4260844 C16.6915026,11.4260844 17.1624089,11.4260844 17.1624089,12.0537801 C17.1624089,12.6814758 16.6915026,12.4744748 16.6915026,12.4744748 Z"/></svg>
                            </button>
                        </div>
                    </form>
                    <div class="assistant-footer-note">🔒 Encrypted by ADYA Secure Banking</div>
                </footer>
            </div>
        </section>
    `;
}

function initAssistant() {
    const root = document.getElementById("assistant-root");
    if (!root) return;

    root.innerHTML = assistantMarkup();
    const launcher = document.getElementById("assistant-launcher");

    // Hover over the launcher should not open the assistant automatically.
    launcher.addEventListener("mouseenter", () => {
        // Keep the assistant non-intrusive and only open on user click.
    });
    launcher.addEventListener("mouseleave", () => {
        clearTimeout(buttonHoverTimer);
    });
    launcher.addEventListener("click", (event) => {
        event.preventDefault();
        event.stopPropagation();
        openAssistant(undefined, true);
    });
    const minimizeButton = document.getElementById("ai-minimize");
    if (minimizeButton) {
        minimizeButton.addEventListener("click", (event) => {
            event.preventDefault();
            event.stopPropagation();
            minimizeAssistant();
        });
    }
    const closeButton = document.getElementById("ai-close");
    if (closeButton) {
        closeButton.addEventListener("click", (event) => {
            event.preventDefault();
            event.stopPropagation();
            closeAssistant();
        });
    }
    document.getElementById("assistant-form").addEventListener("submit", handleChatSubmit);
    setupQuickActionButtons();
    const requestCallbackButton = document.getElementById("assistant-request-callback");
    const specialistHelpButton = document.getElementById("assistant-specialist-help");
    if (requestCallbackButton) {
        requestCallbackButton.addEventListener("click", () => {
            track("assistant_callback_request", {
                element: "request_callback",
                page,
                metadata: { source: "assistant_popup" }
            });
            openAssistant(undefined, true);
            presentLeadCapture("Need a quick callback? Share your contact details and our team will reach out shortly.");
            addMessage("I can have a specialist call you back. Please share your contact details.", "bot");
        });
    }
    if (specialistHelpButton) {
        specialistHelpButton.addEventListener("click", () => {
            track("assistant_specialist_request", {
                element: "talk_to_specialist",
                page,
                metadata: { source: "assistant_popup" }
            });
            openAssistant();
            presentLeadCapture("Our banking specialist is ready to help. Please complete the form and we’ll follow up.");
            addMessage("I’m connecting you with a specialist. Please enter your name, email, and phone.", "bot");
        });
    }
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && isAssistantOpen()) {
            closeAssistant();
        }
    });
    document.querySelectorAll("[data-open-chat], [data-track=\"open-account\"], [data-site-close]").forEach((button) => {
        button.addEventListener("click", (event) => {
            event.preventDefault();
            const target = event.currentTarget;
            if (target.dataset.siteClose !== undefined) {
                handleSiteClose(target);
                return;
            }
            const message = target.dataset.openChat || (target.dataset.track === "open-account" ? "I want to open an account." : "");
            openAssistant(message || undefined, true);
        });
    });
    setupButtonHoverPopup();
    setupMobileMenu();
    setupLoanHoverPopup();
    setupSearchBarTracking();
    setupFormHesitation();
    setupCalculatorEngagement();
    setupProductInterestDetection();
    setupComparisonIntentDetection();
    setupFaqInteractionDetection();
    setupMobileEngagementTriggers();
    setupExitIntentTracking();
    loadChat();
    scheduleWelcomeAssistant();
    schedulePageIntentPopup();
    scheduleDefaultWelcomePopup();

    if ((page.includes("loan") || page.includes("card") || page.includes("credit")) && canShowAssistantPrompt()) {
        setTimeout(() => {
            if (!isAssistantOpen() && canShowAssistantPrompt()) {
                markTriggered('product_interest');
                triggerAssistantEngagement(
                    'product_interest',
                    "Looking for the best loan or credit card offers? I can compare the top banking products for your needs.",
                    false,
                    { pageCategory: inferPageInterest() }
                );
            }
        }, 9000);
    }
}

function setupMobileMenu() {
    const mobileToggle = document.querySelector(".mobile-menu-toggle");
    const nav = document.querySelector(".site-nav");
    if (!mobileToggle || !nav) return;

    mobileToggle.addEventListener("click", () => {
        nav.classList.toggle("mobile-open");
        mobileToggle.classList.toggle("open");
    });
    document.addEventListener("click", (event) => {
        if (!event.target.closest(".site-nav") && !event.target.closest(".mobile-menu-toggle")) {
            nav.classList.remove("mobile-open");
            mobileToggle.classList.remove("open");
        }
    });
}

function handleSiteClose(button) {
    if (!closeAttempted) {
        closeAttempted = true;
        button.textContent = "Close Again";
        openAssistant(undefined, true);
        addMessage("Before you go, can I help with anything regarding your banking, accounts, or services?", "bot");
        return;
    }

    closeAssistant();
    showSiteClosedOverlay();
}

function showSiteClosedOverlay() {
    const overlay = document.createElement("div");
    overlay.className = "site-closed-overlay";
    overlay.innerHTML = `
        <div>
            <strong>Website closed</strong>
            <p>Thanks for visiting NexGen Bank. If you want to return, refresh the page to reopen the site.</p>
        </div>
    `;
    document.body.appendChild(overlay);
    document.body.classList.add("site-closed");
}

function openAssistant(prefillMessage, ignoreCooldown = false) {
    const panel = document.getElementById("assistant-panel");
    const launcher = document.getElementById("assistant-launcher");
    if (!panel || !launcher || isAssistantOpen()) return;
    if (!ignoreCooldown && !canAutoOpenAssistant()) return;

    clearPopupRetryTimer();
    clearProactiveBubble();
    hasOpened = true;
    assistantDismissedUntil = 0;
    clearIdlePopupTimer();
    clearPassiveHoverTimer();
    clearPassiveMovementTimer();
    localStorage.removeItem(DISMISSED_KEY);
    panel.classList.remove("hidden");
    launcher.classList.add("hidden");
    setLauncherNotification(false);
    applyAssistantMinimizedState(false);
    const messagesContainer = document.getElementById("assistant-messages");
    if (messagesContainer && !messagesContainer.children.length) {
        addMessage("Hi 👋 I’m ADYA, your AI Banking Assistant.\nI can help you with loans, cards, accounts, investments, and smart banking guidance.", "bot");
    }
    if (!document.querySelector(".ai-messages-container .ai-message")) {
        resetAssistantSearchView();
    }
    if (prefillMessage) {
        sendChat(prefillMessage);
    }
}

function resetAssistantSearchView() {
    const panel = document.getElementById("assistant-panel");
    const messages = document.getElementById("assistant-messages");
    const backButton = document.getElementById("assistant-minimize");
    if (panel) panel.classList.remove("assistant-results-mode");
    if (messages) messages.innerHTML = "";
    if (backButton) backButton.classList.add("hidden");
}

function setupLoanHoverPopup() {
    const loanTriggers = document.querySelectorAll('a[href*="loan"], button[data-track="explore-loans"], a[data-track="explore-loans"]');
    loanTriggers.forEach((target) => {
        target.addEventListener("mouseenter", () => {
            // Allow loan hover to trigger a non-blocking prompt after the delay.
            if (isAssistantOpen()) return;
            clearTimeout(loanHoverTimer);
            loanHoverTimer = setTimeout(() => {
                triggerAssistantEngagement(
                    "loan_hover",
                    "Can I explain about loans? I can help with EMI, eligibility, and best loan offers.",
                    false,
                    { pageCategory: "loan" }
                );
            }, LOAN_HOVER_DELAY_MS);
        });
        target.addEventListener("mouseleave", () => {
            clearTimeout(loanHoverTimer);
        });
    });
}

function getIntentPopupMessage() {
    if (page.includes("loan")) {
        return "Looking for a home loan? I can help with eligibility, EMI calculations, and fast approvals.";
    }
    if (page.includes("cards") || page.includes("card") || page.includes("credit")) {
        return "Want cashback or travel rewards? I can recommend the best credit card for your spending habits.";
    }
    if (page.includes("invest")) {
        return "Need help choosing investment plans? I can suggest savings, FD, or mutual fund options.";
    }
    return null;
}

function schedulePageIntentPopup() {
    const message = getIntentPopupMessage();
    if (!message || !canTriggerType('product_interest')) return;
    setTimeout(() => {
        if (!isAssistantOpen() && canShowAssistantPrompt()) {
            markTriggered('product_interest');
            triggerAssistantEngagement("product_interest", message, false, { pageCategory: inferPageInterest() });
        }
    }, 15000);
}

function scheduleWelcomeAssistant() {
    if (!canShowAssistantPrompt() || isAssistantOpen()) return;
    const message = repeatedVisits > 1 ?
        "Welcome back! Would you like to continue where you left off?" :
        "Welcome to NextGen Bank 👋 I can help you find loans, credit cards, or investment plans instantly.";
    welcomeAssistantTimer = setTimeout(() => {
        if (!isAssistantOpen() && canShowAssistantPrompt()) {
            triggerAssistantEngagement("repeated_visit", message, false, { pageCategory: inferPageInterest() });
        }
    }, 18000);
}

function scheduleDefaultWelcomePopup() {
    if (isAssistantOpen() || sessionStorage.getItem(INITIAL_POPUP_SESSION_KEY) === "true") return;
    setTimeout(() => {
        if (!isAssistantOpen() && canShowAssistantPrompt()) {
            sessionStorage.setItem(INITIAL_POPUP_SESSION_KEY, "true");
            triggerAssistantEngagement(
                "initial_welcome",
                "👋 Welcome to ABC Bank! I can help you with loans, savings accounts, credit cards, fixed deposits, internet banking, and more.",
                false,
                { pageCategory: inferPageInterest() }
            );
        }
    }, INITIAL_WELCOME_DELAY_MS);
}

function minimizeAssistant() {
    assistantMinimized = true;
    applyAssistantMinimizedState(true);
    const panel = document.getElementById("assistant-panel");
    const launcher = document.getElementById("assistant-launcher");
    if (panel) panel.classList.add("hidden");
    if (launcher) launcher.classList.remove("hidden");
}

function maximizeAssistant() {
    assistantMinimized = false;
    applyAssistantMinimizedState(false);
}

function toggleAssistantMinimize() {
    assistantMinimized = !assistantMinimized;
    applyAssistantMinimizedState(assistantMinimized);
}

function applyAssistantMinimizedState(minimized) {
    const panel = document.getElementById("assistant-panel");
    if (!panel) return;
    const messages = panel.querySelector(".ai-messages-container");
    const suggestions = panel.querySelector(".ai-suggestions-container");
    const quickActions = panel.querySelector(".ai-quick-action-grid, .ai-quick-actions");
    const recommendations = panel.querySelector(".assistant-recommendations");
    const leadSection = panel.querySelector(".ai-lead-form");
    const inputForm = panel.querySelector(".ai-input-form");

    if (minimized) {
        panel.classList.add("minimized");
        messages?.classList.add("hidden");
        suggestions?.classList.add("hidden");
        quickActions?.classList.add("hidden");
        recommendations?.classList.add("hidden");
        leadSection?.classList.add("hidden");
        inputForm?.classList.add("hidden");
    } else {
        panel.classList.remove("minimized");
        messages?.classList.remove("hidden");
        suggestions?.classList.add("hidden");  // Always hide suggestions - keep only chat
        quickActions?.classList.add("hidden");  // Hide quick actions
        recommendations?.classList.add("hidden");  // Hide recommendations
        leadSection?.classList.add("hidden");  // Hide lead section
        inputForm?.classList.remove("hidden");
    }
}


function getPageGreeting(pageName) {
    const lowerPage = (pageName || "").toLowerCase();
    if (lowerPage.includes("loan")) {
        return "Hi 👋 I’m ADYA, your personal loan advisor. I can compare home, personal, and auto loans, explain EMI, documents, and eligibility clearly.";
    }
    if (lowerPage.includes("card") || lowerPage.includes("credit")) {
        return "Hi 👋 I’m ADYA, your credit card specialist. I can recommend the best cashback, travel, and rewards cards for your profile.";
    }
    if (lowerPage.includes("invest")) {
        return "Hi 👋 I’m ADYA, your personal investment guide. I can help with savings, mutual funds, fixed deposits, and long-term planning.";
    }
    return "Hi 👋 I’m ADYA. I can help with accounts, loans, credit cards, investments, fraud protection, and secure banking support.";
}

function presentLeadCapture(reason) {
    const section = document.getElementById("assistant-lead");
    if (!section) return;
    section.classList.remove("hidden");
    const copy = section.querySelector(".ai-lead-copy p");
    if (copy && reason) {
        copy.textContent = reason;
    }
}

async function captureLead(formData) {
    const payload = {
        session_id: sessionId,
        name: formData.name,
        email: formData.email,
        phone: formData.phone,
        interested_product: formData.interested_product || page,
    };

    try {
        const response = await apiFetch("/api/leads", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const data = await response.json();
        addMessage(data.message || "Thanks. A banking specialist will follow up with you shortly.", "bot");
        document.getElementById("assistant-lead").classList.add("hidden");
    } catch (error) {
        console.warn("Lead capture failed", error);
        addMessage("We could not capture your details right now. Please try again shortly.", "bot");
    }
}

function forceOpenAssistant(message) {
    if (isAssistantOpen()) return;
    // Reset dismissed state to allow opening
    assistantDismissedUntil = 0;
    localStorage.removeItem(DISMISSED_KEY);
    clearPopupRetryTimer();
    openAssistant(undefined, true);
    if (message) {
        lastAssistantProductPrompt = message;
        lastAssistantProductTopic = getTopicFromAssistantPrompt(message);
        addMessage(message, "bot");
    }
}

// Expose a global helper so other scripts can open the assistant.
window.openAssistant = openAssistant;
window.forceOpenAssistant = forceOpenAssistant;

function setupQuickActionButtons() {
    document.querySelectorAll(".ai-quick-action-card").forEach((button) => {
        button.addEventListener("click", () => {
            const action = button.dataset.action || button.textContent.trim();
            if (!isAssistantOpen()) {
                openAssistant(undefined, true);
            }
            sendChat(action);
        });
    });
}

function handleAssistantLeadFormSubmit(event) {
    event.preventDefault();
    const form = event.target;
    const data = Object.fromEntries(new FormData(form).entries());
    formSubmitted = true;
    captureLead(data);
    form.reset();
}

function closeAssistant() {
    assistantDismissedUntil = Date.now() + DISMISS_COOLDOWN_MS;
    localStorage.setItem(DISMISSED_KEY, String(assistantDismissedUntil));
    document.getElementById("assistant-panel").classList.add("hidden");
    document.getElementById("assistant-launcher").classList.remove("hidden");
    setLauncherNotification(false);
    clearPopupRetryTimer();
    clearPassiveHoverTimer();
    clearPassiveMovementTimer();
    resetIdlePopupTimer();
    resetIdleActivityTimer();
    schedulePopupRetryAfterDismissal();
}

function setAssistantCooldown() {
    assistantDismissedUntil = Date.now() + DISMISS_COOLDOWN_MS;
    localStorage.setItem(DISMISSED_KEY, String(assistantDismissedUntil));
}

function isAssistantOpen() {
    const panel = document.getElementById("assistant-panel");
    return Boolean(panel && !panel.classList.contains("hidden"));
}

function canAutoOpenAssistant() {
    // Auto-open disabled to respect user control. Assistant opens only on explicit user interaction.
    return false;
}

function canShowAssistantPrompt() {
    if (isAssistantOpen()) return false;
    if (assistantDismissedUntil && Date.now() < assistantDismissedUntil) return false;
    if (bubbleCooldownUntil && Date.now() < bubbleCooldownUntil) return false;
    return true;
}

function dismissAssistantPrompt(duration = POPUP_COOLDOWN_MS) {
    assistantDismissedUntil = Date.now() + duration;
    try {
        localStorage.setItem(DISMISSED_KEY, String(assistantDismissedUntil));
    } catch (e) {
        // Ignore storage failures.
    }
}

function formatTimestamp(date) {
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function scrollMessagesToBottom(container, behavior = 'smooth') {
    if (!container) return;
    requestAnimationFrame(() => {
        container.scrollTo({ top: container.scrollHeight, behavior });
    });
}

function shouldOpenImmediately(eventType, payload = {}) {
    const metadata = payload.metadata || {};
    return Boolean(
        metadata.button_hover_hesitation
        || eventType === "button_hover_hesitation"
        || eventType === "passive_hover"
        || eventType === "exit_intent"
        || metadata.exit_intent
        || eventType === "rapid_scroll"
    );
}

function addMessage(text, role) {
    const messages = document.getElementById("assistant-messages");
    if (!messages) return;
    
    const lastMessage = messages.lastElementChild;
    if (
        lastMessage
        && lastMessage.textContent === text
        && lastMessage.classList.contains(role)
    ) {
        return;
    }
    
    const bubble = document.createElement("div");
    bubble.className = `ai-message ${role}`;
    bubble.innerHTML = `
        <div class="ai-message-content">
            <div class="ai-message-text">${formatResponseText(text)}</div>
            <span class="ai-message-time">${formatTimestamp(new Date())}</span>
        </div>
    `;
    
    messages.appendChild(bubble);
    scrollMessagesToBottom(messages);
    if (role === "bot" && !isAssistantOpen()) {
        setLauncherNotification(true);
    }
    persistChat();
}

function setLauncherNotification(visible) {
    const badge = document.getElementById("ai-unread-badge");
    const tooltip = document.getElementById("ai-launcher-tooltip");
    if (badge) {
        badge.classList.toggle("hidden", !visible);
    }
    if (tooltip) {
        tooltip.classList.toggle("visible", visible);
    }
}

function showTyping() {
    const messages = document.getElementById("assistant-messages");
    if (!messages) return;
    
    const typingBubble = document.createElement("div");
    typingBubble.className = "ai-message bot ai-typing-indicator";
    typingBubble.id = "ai-typing-indicator";
    typingBubble.innerHTML = `
        <div class="ai-typing-dots">
            <span></span>
            <span></span>
            <span></span>
        </div>
        <span class="ai-typing-text">NexGen AI is typing...</span>
    `;
    messages.appendChild(typingBubble);
    scrollMessagesToBottom(messages, 'auto');
}

function hideTyping() {
    const typingIndicator = document.getElementById("ai-typing-indicator");
    if (typingIndicator) {
        typingIndicator.remove();
    }
}

function persistChat() {
    const history = Array.from(document.querySelectorAll(".ai-message:not(.ai-typing-indicator)")).map((node) => ({
        role: node.classList.contains("user") ? "user" : "bot",
        text: node.textContent || ""
    }));
    localStorage.setItem(CHAT_KEY, JSON.stringify(history));
}

function loadChat() {
    const stored = localStorage.getItem(CHAT_KEY);
    if (stored) {
        try {
            const history = JSON.parse(stored);
            const visibleHistory = Array.isArray(history)
                ? history.filter((entry) => (entry.text || "").trim() !== "Voice input failed. Please try again or type your question.")
                : [];
            const messages = document.getElementById("assistant-messages");
            if (messages) {
                messages.innerHTML = "";
                visibleHistory.forEach((entry) => {
                    const bubble = document.createElement("div");
                    bubble.className = `ai-message ${entry.role}`;
                    bubble.innerHTML = `
                        <div class="ai-message-content">
                            <div class="ai-message-text">${escapeHtml(entry.text)}</div>
                            <span class="ai-message-time">${formatTimestamp(new Date())}</span>
                        </div>
                    `;
                    messages.appendChild(bubble);
                });
                if (visibleHistory.length !== history.length) {
                    localStorage.setItem(CHAT_KEY, JSON.stringify(visibleHistory));
                }
                messages.scrollTop = messages.scrollHeight;
            }
        } catch (e) {
            localStorage.removeItem(CHAT_KEY);
        }
    }
}

async function handleChatSubmit(event) {
    event.preventDefault();
    event.stopPropagation();
    const input = document.getElementById("assistant-input");
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    await sendChat(text);
}

async function sendChat(text) {
    openAssistant(undefined, true);
    startAssistantResultView(text);
    const contextualMessage = isAffirmativeReply(text) && lastAssistantProductTopic
        ? getProductExplanationQuery(lastAssistantProductTopic)
        : "";
    const apiMessage = contextualMessage || text;
    if (isGreetingMessage(text)) {
        renderAssistantAnswer({ response: "Welcome to Next Gen Bank. How may I assist you today?\n\nIs there anything else I can help you with today?", sources: [] }, text);
        return;
    }
    showTyping();
    try {
        const response = await apiFetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ session_id: sessionId, message: apiMessage, page, language: "en" })
        });
        const data = await response.json();
        hideTyping();
        renderAssistantAnswer(data, text);
        if (shouldTriggerLeadCapture(text)) {
            presentLeadCapture("Looks like you need specialized help. Share your contact details and our banking specialist will follow up.");
        }
    } catch (error) {
        hideTyping();
        console.warn("Chat API request failed", error);
        const localAnswer = getLocalDemoResponse(apiMessage);
        renderAssistantAnswer({
            response: localAnswer,
        }, text);
        if (shouldTriggerLeadCapture(text)) {
            presentLeadCapture("Looks like you need specialized help. Share your contact details and our banking specialist will follow up.");
        }
    }
}


function startAssistantResultView(query) {
    const panel = document.getElementById("assistant-panel");
    const messages = document.getElementById("assistant-messages");
    const suggestions = document.getElementById("assistant-suggestions");
    const backButton = document.getElementById("assistant-minimize");
    if (panel) panel.classList.add("assistant-results-mode");
    if (messages) {
        messages.innerHTML = "";
        const queryBubble = document.createElement("div");
        queryBubble.className = "assistant-query";
        queryBubble.innerHTML = `<strong>Your Query:</strong><span>${escapeHtml(query)}</span>`;
        messages.appendChild(queryBubble);
    }
    if (suggestions) suggestions.innerHTML = "";
    if (backButton) backButton.classList.remove("hidden");
}

function renderAssistantAnswer(data, query) {
    const messages = document.getElementById("assistant-messages");
    if (!messages) return;

    const responseText = data.response || "I can help with that banking request.";
    const ragListHtml = "";

    const answer = document.createElement("div");
    answer.className = "ai-message bot assistant-rich-answer";

    answer.innerHTML = `
        <div class="ai-message-content">
            <div class="assistant-response-text">${formatResponseText(responseText)}</div>
            ${ragListHtml}
            <div class="assistant-feedback-row">
                <button type="button" class="assistant-feedback-btn" data-feedback="helpful">👍 Helpful</button>
                <button type="button" class="assistant-feedback-btn" data-feedback="not_helpful">👎 Not helpful</button>
            </div>
        </div>
    `;

    messages.appendChild(answer);
    
    // Keep only chat messages - remove followup suggestions and product cards
    
    scrollMessagesToBottom(messages);

    answer.querySelectorAll(".assistant-feedback-btn").forEach((button) => {
        button.addEventListener("click", () => {
            const feedback = button.dataset.feedback;
            addMessage(feedback === "helpful" ? "Glad this helped!" : "Thanks for the feedback — I’ll improve.", "bot");
        });
    });

    persistChat();
}

function buildRelatedResults(data, query) {
    const details = data.source_details || [];
    if (details.length) {
        return details.slice(0, 3).map((item) => ({
            title: sourceTitle(item.source),
            snippet: item.snippet || "Read the matching NexGen Bank knowledge article.",
            action: actionLabel(item.source),
            query: item.source
        }));
    }

    const sources = data.sources || [];
    if (sources.length) {
        return sources.slice(0, 3).map((source) => ({
            title: sourceTitle(source),
            snippet: "Read the matching NexGen Bank knowledge article.",
            action: actionLabel(source),
            query: source
        }));
    }

    return [
        { title: "Savings Account - Open Bank Account Online", snippet: "Open a NexGen Bank savings account and complete your KYC digitally.", action: "Open Instantly", query: "How do I open a savings account?" },
        { title: "Documents Required for Account Opening", snippet: "Find identity, address, and income documents needed for account applications.", action: "Know more", query: "What documents are required to open an account?" },
        { title: "Digital Banking Support", snippet: "Get help with transfers, statements, alerts, and secure online banking.", action: "Get support", query: "How can I get digital banking support?" }
    ];
}

function buildFollowUpSuggestions(query) {
    const normalized = (query || "").toLowerCase();
    if (normalized.includes("document") || normalized.includes("saving") || normalized.includes("account")) {
        return [
            "What is the process or steps to open a Savings Account?",
            "What are the eligibility criteria for opening a Savings Account?"
        ];
    }
    if (normalized.includes("loan")) {
        return ["What documents are required for a loan?", "How is loan eligibility calculated?"];
    }
    if (normalized.includes("card")) {
        return ["Which credit card is best for cashback?", "What documents are required for a credit card?"];
    }
    return ["How do I apply online?", "What documents do I need?"];
}

function sourceTitle(source) {
    const name = (source || "knowledge-base").replace(/\.[^.]+$/, "").replace(/[_-]/g, " ");
    return name.replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function actionLabel(source) {
    const lower = (source || "").toLowerCase();
    if (lower.includes("account") || lower.includes("faq")) return "Open Instantly";
    if (lower.includes("loan")) return "Apply online";
    return "Know more";
}

function formatResponseText(text) {
    return escapeHtml(text)
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
        .replace(/\n/g, "<br>");
}

function escapeHtml(value) {
    const div = document.createElement("div");
    div.textContent = value || "";
    return div.innerHTML;
}

function shouldTriggerLeadCapture(text) {
    return /\b(contact|follow up|follow-up|call me|call back|banking specialist|loan officer|financial advisor|advisor|support rep|customer service|help me with|interested in)\b/i.test(text);
}

function isGreetingMessage(text) {
    return /^(hi|hello|hey|hai|hii|good morning|good afternoon|good evening)\.?$/i.test((text || "").trim());
}

function getLocalDemoResponse(text) {
    const normalized = (text || "").trim().toLowerCase();
    const isLoan = /\b(loan|emi|interest|mortgage|borrow|borrower|repay|tenure)\b/.test(normalized);
    const isCard = /\b(credit card|card|cashback|rewards|annual fee|credit limit|reward points|grace period|billing)\b/.test(normalized);
    const isInvestment = /\b(invest|investment|mutual fund|portfolio|risk|returns|sip|fd|recurring deposit|rd|stocks|bonds)\b/.test(normalized);
    const isFraud = /\b(fraud|scam|unauthori|unauthorized|security|protect|fraudulent|phishing|lost card|stolen card)\b/.test(normalized);
    const isAccount = /\b(account|open account|savings|current account|checking|balance|statement|deposit|withdrawal|transfer|account number)\b/.test(normalized);
    const isEligibility = /\b(eligibility|eligible|income|salary|credit score|cibil|documents|document|kyc|proof)\b/.test(normalized);
    const isApplication = /\b(apply|application|process|processing|approval|status)\b/.test(normalized);
    const isEMI = /\b(emi|installment|monthly payment|repayment|tenure)\b/.test(normalized);
    const isRate = /\b(interest rate|interest|rate|apr)\b/.test(normalized);

    if (/\bhome loan\b/.test(normalized)) {
        if (isEMI) {
            return "A home loan EMI depends on the loan amount, interest rate, and tenure. Longer tenures lower monthly payments, while shorter tenures reduce total interest paid.";
        }
        if (isRate) {
            return "Home loan interest rates are usually lower than unsecured loan rates. Banks decide the rate based on your credit score, income, and the loan-to-value ratio.";
        }
        if (isEligibility) {
            return "Home loan eligibility is based on income, credit record, age, and property value. A stable income and low debt improve approval chances.";
        }
        return "A home loan helps finance your house purchase over a long tenure. Compare interest, EMI, processing fees, and down payment before selecting a lender.";
    }

    if (/\bpersonal loan\b/.test(normalized)) {
        if (isEMI) {
            return "Personal loan EMIs are fixed monthly payments. The EMI amount depends on your loan amount, rate, and chosen tenure.";
        }
        if (isRate) {
            return "Personal loan rates are higher than secured loan rates because these loans are mostly unsecured. Your rate depends on credit score and income.";
        }
        return "A personal loan is useful for emergencies, travel, or healthcare. It can be approved quickly, but compare interest and fees before borrowing.";
    }

    if (/\b(auto loan|car loan)\b/.test(normalized)) {
        if (isEMI) {
            return "Auto loan EMIs depend on the vehicle price, down payment, and interest rate. Paying a larger down payment reduces your monthly EMI.";
        }
        if (isRate) {
            return "Auto loan interest rates vary by lender and car type. Compare offers carefully because a small rate difference changes the total cost significantly.";
        }
        return "An auto loan lets you buy a car with monthly installments. Compare tenure, rate, and the total financed amount to keep payments affordable.";
    }

    if (/\beducation loan\b/.test(normalized)) {
        if (isEMI || /\bmoratorium\b/.test(normalized)) {
            return "Education loans often start EMI repayment after course completion or a short moratorium. The final EMI depends on the borrowed amount, rate, and repayment term.";
        }
        return "Education loans cover tuition and study costs. Many lenders offer flexible repayment and lower rates compared to personal loans.";
    }

    if (isLoan) {
        if (isEMI) {
            return "Loan EMIs are calculated from loan amount, interest rate, and tenure. Shorter tenures mean higher EMIs but less total interest.";
        }
        if (isRate) {
            return "Loan interest rates depend on the product type, your credit score, income, and loan term. Always compare rate offers across banks.";
        }
        if (isEligibility || isApplication) {
            return "Loan eligibility depends on income, credit score, existing debt, and documents. A stronger credit profile usually gets better approval terms.";
        }
        return "Loans let you borrow funds and repay over time. Choose the right product by comparing interest, EMI, tenure, fees, and eligibility for your need.";
    }

    if (isCard) {
        if (/\bcashback|rewards|points|miles\b/.test(normalized)) {
            return "Credit card rewards vary by card. Pick one with cashback or points in categories you spend most on, like groceries, fuel, or travel.";
        }
        if (/\b(annual fee|fee|charges|waive|waived)\b/.test(normalized)) {
            return "Some cards charge an annual fee, but it may be waived if you spend enough. Compare the value of benefits against the fee.";
        }
        if (isEligibility || isApplication) {
            return "Credit card approval is based on income, credit history, and existing debt. Provide ID proof, address proof, and income proof for the application.";
        }
        return "A credit card gives short-term credit and rewards. Choose one that matches your spending profile and offers useful benefits.";
    }

    if (isInvestment) {
        if (/\b(sip|monthly investment|systematic investment)\b/.test(normalized)) {
            return "A SIP helps you invest a fixed amount regularly into mutual funds. It spreads out market timing risk and builds wealth gradually.";
        }
        if (/\b(fd|fixed deposit|recurring deposit|rd)\b/.test(normalized)) {
            return "Fixed deposits and recurring deposits are safer options with guaranteed returns. They are good for predictable savings and short-term goals.";
        }
        return "Investments are chosen based on risk and goals. Use low-risk bank deposits for stability and mutual funds or equity for longer-term growth.";
    }

    if (isFraud) {
        return "If you suspect fraud, block the card or account, change your credentials, and contact the bank immediately. Never share OTPs, PINs, or passwords.";
    }

    if (isAccount) {
        if (/\b(minimum balance|min balance|minimum bal|balance requirement|maintain)\b/.test(normalized)) {
            return "For a NexGen Bank savings account, the minimum balance requirement is Rs. 10,000. If the balance is not maintained, a penalty of Rs. 500 per month may apply.";
        }
        if (/\b(open account|new account)\b/.test(normalized)) {
            return "To open a bank account, provide identity proof and address proof. Choose savings for personal banking or current/checking for regular business transactions.";
        }
        if (/\b(balance|statement|min balance|passbook|transaction)\b/.test(normalized)) {
            return "You can check balance via mobile banking, internet banking, ATM, or by asking the bank for a statement.";
        }
        return "Bank accounts let you deposit, withdraw, transfer, and manage money. Savings accounts earn interest, while current accounts are best for frequent transactions.";
    }

    if (isApplication) {
        return "Application status and documents depend on the product. Ask specifically about the loan status, card approval, or required KYC documents for the fastest help.";
    }

    if (/\b(help|support|assist|question|need help)\b/.test(normalized)) {
        return "I can help with loans, cards, investments, account services, fraud, and product advice. Ask a specific question like 'What is a home loan EMI?' or 'Which credit card has the best cashback?'";
    }

    return "I am running in local demo mode right now. Open this site from the FastAPI server, or add ?api=http://127.0.0.1:8000 to the URL, to connect the full AI service.";
}

async function apiFetch(path, options = {}) {
    if (!API_BASE) {
        throw new Error("API base is not configured for this page origin.");
    }

    const bases = Array.from(new Set([workingApiBase, ...API_FALLBACKS]));
    let lastError;

    for (const base of bases) {
        try {
            const response = await fetch(`${base}${path}`, options);
            if (response.ok) {
                workingApiBase = base;
                return response;
            }
            lastError = new Error(`API returned ${response.status} from ${base}${path}`);
        } catch (error) {
            lastError = error;
        }
    }

    throw lastError || new Error("API unavailable");
}

async function ragSearch(query, top_k = 4) {
    if (!query || !query.trim()) {
        return [];
    }
    try {
        const response = await apiFetch("/api/rag/search", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ query: String(query).trim(), top_k }),
        });
        const data = await response.json();
        return Array.isArray(data.results) ? data.results : [];
    } catch (error) {
        console.debug("RAG search unavailable", error);
        return [];
    }
}

async function track(eventType, extra = {}) {
    const payload = {
        session_id: sessionId,
        page,
        event_type: eventType,
        element: extra.element || null,
        time_spent: Math.round((Date.now() - startedAt) / 1000),
        scroll_depth: maxScroll,
        form_id: extra.form_id || null,
        form_abandoned: Boolean(extra.form_abandoned),
        metadata: Object.assign({}, extra.metadata || {}, {
            page_category: inferPageInterest(),
        }),
    };

    const shouldOpenFromLocalSignal = shouldOpenImmediately(eventType, payload);
    if (shouldOpenFromLocalSignal) {
        maybeOpenFromLocalActivity(eventType, payload);
    }

    try {
        const response = await apiFetch("/api/track", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const data = await response.json();
        console.debug("Tracking stored.", data);
        const trigger = data.trigger || data;
        if (trigger?.should_engage) {
            triggerAssistantEngagement(
                "server_suggest",
                trigger.message || "Need help with your banking journey?",
                false,
                { pageCategory: inferPageInterest() }
            );
        }
    } catch (error) {
        console.debug("Tracking unavailable until FastAPI is running.", error);
    }
}

function clearIdlePopupTimer() {
    if (idlePopupTimer) {
        clearTimeout(idlePopupTimer);
        idlePopupTimer = null;
    }
}

function clearPopupRetryTimer() {
    if (popupRetryTimer) {
        clearTimeout(popupRetryTimer);
        popupRetryTimer = null;
    }
}

function clearIdleActivityTimer() {
    if (activityIdleTimer) {
        clearTimeout(activityIdleTimer);
        activityIdleTimer = null;
    }
}

function clearPassiveHoverTimer() {
    if (passiveHoverTimer) {
        clearTimeout(passiveHoverTimer);
        passiveHoverTimer = null;
    }
    lastHoverTarget = null;
}

function clearPassiveMovementTimer() {
    if (passiveMovementTimer) {
        clearTimeout(passiveMovementTimer);
        passiveMovementTimer = null;
    }
}

function schedulePopupRetryAfterDismissal(exitIntent = false) {
    clearPopupRetryTimer();
    const delay = Math.max(1000, assistantDismissedUntil - Date.now() + 500);
    if (delay <= 0) return;
    popupRetryTimer = setTimeout(() => {
        popupRetryTimer = null;
        if (!isAssistantOpen()) {
            requestPopup(exitIntent);
        }
    }, delay);
}

function getPlainHoverTarget(target) {
    if (!(target instanceof Element)) return document.body;
    if (target === document.documentElement) return document.body;
    if (target.closest("#assistant-root")) return null;
    if (target.closest("button, a, input, select, textarea, form, [role='button']")) return null;
    return target.closest("section, main, body") || document.body;
}

function describePlainHoverTarget(target) {
    if (!target || target === document.body) return "this page";
    const heading = target.querySelector("h1, h2, h3, .eyebrow");
    return heading ? heading.textContent.trim().slice(0, 60) : "this section";
}

function startPassiveHoverTimer(plainHoverTarget) {
    if (isAssistantOpen()) {
        clearPassiveHoverTimer();
        return;
    }

    if (lastHoverTarget === plainHoverTarget && passiveHoverTimer) return;

    clearPassiveHoverTimer();
    lastHoverTarget = plainHoverTarget;
    passiveHoverTimer = setTimeout(() => {
        track("passive_hover", {
            element: describePlainHoverTarget(plainHoverTarget),
            metadata: { passive_hover: true }
        });
    }, PASSIVE_HOVER_DELAY_MS);
}

function schedulePassiveHoverOpen(event) {
    const plainHoverTarget = getPlainHoverTarget(event.target);
    if (!plainHoverTarget) {
        clearPassiveHoverTimer();
        return;
    }

    startPassiveHoverTimer(plainHoverTarget);
}

function resetIdlePopupTimer() {
    clearIdlePopupTimer();
    if (isAssistantOpen()) return;

    idlePopupTimer = setTimeout(() => {
        requestPopup(false);
    }, getIdleDelayMs());
}

function resetIdleActivityTimer() {
    clearIdleActivityTimer();
    if (isAssistantOpen()) return;

    activityIdleTimer = setTimeout(() => {
        track("idle_activity", { metadata: { idle: true } });
        requestPopup(false);
    }, getIdleDelayMs() + 15000);
}

function maybeOpenFromLocalActivity(eventType, payload = {}) {
    if (!(canShowAssistantPrompt() || TEST_BYPASS_HOVER_POPUP) || isAssistantOpen()) return;

    const metadata = payload.metadata || {};
    const reasons = {
        button_hover_hesitation: Boolean(metadata.button_hover_hesitation),
        popup_timer: eventType === "popup_timer",
        exit_intent: Boolean(metadata.exit_intent),
        rapid_scroll: eventType === "rapid_scroll",
        passive_hover: eventType === "passive_hover",
        passive_movement: eventType === "passive_movement",
        idle: eventType === "idle_time",
    };

    if (!reasons.button_hover_hesitation && !reasons.popup_timer && !reasons.exit_intent && !reasons.rapid_scroll && !reasons.passive_hover && !reasons.passive_movement && !reasons.idle) return;

    const message = localEngagementMessage(reasons, payload);
    triggerAssistantEngagement(eventType, message, false, { pageCategory: inferPageInterest() });
}

function localEngagementMessage(reasons, payload = {}) {
    if (reasons.button_hover_hesitation) {
        if (payload.element) {
            return `What are you exploring around "${payload.element}"? I can compare options and help you pick the best fit.`;
        }
        return "What are you exploring? I can explain the options and help you choose the best fit.";
    }
    if (reasons.passive_hover) {
        return "Need any help? I can assist with loans, cards, investments, or account options.";
    }
    if (reasons.passive_movement) {
        return "Can I help you find something? I can suggest products based on what you’re viewing.";
    }
    if (reasons.idle) {
        return "Need any help? I’m here to answer questions and recommend products based on your interest.";
    }
    if (reasons.rapid_scroll) {
        return "I noticed you’re scrolling quickly. Can I help you find the right banking solution?";
    }
    if (reasons.popup_timer) {
        return "Do you want recommendations based on your interest? I can help with loans, credit cards, and investments.";
    }
    return "I’m here to help you find the right banking solution.";
}

function setupTracking() {
    track("page_visit", { metadata: { repeated_visits: repeatedVisits } });

    document.addEventListener("click", (event) => {
        if (event.target.closest("#assistant-root")) return;
        const target = event.target.closest("[data-track], button, a");
        if (!target) return;
        clearTimeout(buttonHoverTimer);
        resetIdlePopupTimer();
        resetIdleActivityTimer();
        clickCount += 1;

        const label = target.dataset.track || target.textContent.trim().slice(0, 60);
        track("click", { element: label });

        if (recordHighIntentClick(target)) {
            triggerAssistantEngagement("high_intent", null, true, { pageCategory: inferPageInterest() });
        }

        recordNegativeEngagement(target);
        recordProductNavigationFromClick(target);
    });

    window.addEventListener("scroll", () => {
        hasScrolled = true;
        resetIdlePopupTimer();
        resetIdleActivityTimer();

        const now = Date.now();
        const currentScrollY = window.scrollY;
        const scrollDistance = Math.abs(currentScrollY - lastScrollY);
        
        // Track scroll times and distances for rapid scroll detection
        scrollTimes.push(now);
        scrollDistances.push(scrollDistance);
        
        // Keep only recent scrolls within the window
        scrollTimes = scrollTimes.filter(time => now - time <= RAPID_SCROLL_WINDOW_MS);
        scrollDistances = scrollDistances.slice(-scrollTimes.length); // Keep in sync with times
        
        lastScrollY = currentScrollY;
        
        // Check if rapid scrolling occurred (only if not already triggered in this session)
        if (!rapidScrollTriggered && scrollTimes.length >= RAPID_SCROLL_EVENTS_MIN) {
            const avgScrollSpeed = scrollDistances.reduce((a, b) => a + b, 0) / scrollDistances.length;
            
            // Only trigger if average scroll distance per event exceeds threshold (indicates fast scrolling)
            console.debug && console.debug('rapidScrollCheck', { avgScrollSpeed, threshold: RAPID_SCROLL_SPEED_THRESHOLD, events: scrollTimes.length });
            if (avgScrollSpeed >= RAPID_SCROLL_SPEED_THRESHOLD) {
                rapidScrollTriggered = true;
                console.debug && console.debug('rapid scroll detected, opening assistant');
                maybeOpenFromLocalActivity('rapid_scroll');
                scrollTimes = [];
                scrollDistances = [];
            }
        }

        const scrollable = document.documentElement.scrollHeight - window.innerHeight;
        if (scrollable > 0) {
            maxScroll = Math.max(maxScroll, Math.round((currentScrollY / scrollable) * 100));
            if (maxScroll >= 90 && !scrollTriggerSent) {
                scrollTriggerSent = true;
                track("scroll_depth");
            }
        }
    }, { passive: true });

    document.querySelectorAll("button, a").forEach((control) => {
        if (control.closest("#assistant-root")) return;

        control.addEventListener("mouseenter", () => {
            clearTimeout(buttonHoverTimer);
            clearTimeout(buttonHoverPopupTimer);
            const popupMessage = getButtonHoverPopupMessage(control);
            if (popupMessage && (canShowAssistantPrompt() || TEST_BYPASS_HOVER_POPUP) && !isAssistantOpen()) {
                buttonHoverPopupTimer = setTimeout(() => {
                    if ((canShowAssistantPrompt() || TEST_BYPASS_HOVER_POPUP) && !isAssistantOpen()) {
                        triggerAssistantEngagement(
                            'button_hover_hesitation',
                            popupMessage,
                            false,
                            { pageCategory: inferPageInterest() }
                        );
                    }
                }, BUTTON_HOVER_DELAY_MS);
            }
            buttonHoverTimer = setTimeout(() => {
                track("button_hover_hesitation", {
                    element: control.dataset.track || control.textContent.trim().slice(0, 60),
                    metadata: { button_hover_hesitation: true }
                });
            }, BUTTON_HOVER_DELAY_MS);
        });

        control.addEventListener("mouseleave", () => {
            clearTimeout(buttonHoverTimer);
            clearTimeout(buttonHoverPopupTimer);
        });
    });

    document.addEventListener("mousemove", (event) => {
        const now = Date.now();
        const deltaY = lastMouseY - event.clientY;
        const elapsed = Math.max(1, now - lastMouseMoveAt);
        const upwardVelocity = deltaY / elapsed;
        lastMouseY = event.clientY;
        lastMouseMoveAt = now;

        if (
            event.clientY <= EXIT_TOP_ZONE_PX
            && deltaY > 24
            && upwardVelocity >= EXIT_UPWARD_VELOCITY_THRESHOLD
            && !isAssistantOpen()
            && canShowAssistantPrompt()
            && canTriggerType('exit_intent')
        ) {
            markTriggered('exit_intent');
            triggerAssistantEngagement('exit_intent', 'Before you go, can I help you find the best banking option for your needs?', false, { pageCategory: inferPageInterest() });
        }

        if (now - lastMouseMove < MOUSE_MOVE_THROTTLE_MS) return;
        lastMouseMove = now;
        resetIdlePopupTimer();
        resetIdleActivityTimer();
        schedulePassiveHoverOpen(event);
        track("mouse_move", { metadata: { x: event.clientX, y: event.clientY } });
    });

    document.addEventListener("pointerover", schedulePassiveHoverOpen);

    document.querySelectorAll("main > section").forEach((section) => {
        section.addEventListener("pointerenter", (event) => {
            if (event.pointerType === "touch") return;
            const hoveredElement = document.elementFromPoint(event.clientX, event.clientY);
            const plainHoverTarget = getPlainHoverTarget(hoveredElement);
            if (plainHoverTarget === section) {
                startPassiveHoverTimer(section);
            }
        });

        section.addEventListener("pointerleave", () => {
            if (lastHoverTarget === section) {
                clearPassiveHoverTimer();
            }
        });
    });

    document.addEventListener("pointerdown", () => {
        clearPassiveHoverTimer();
    });

    setInterval(() => {
        track("time_spent", { metadata: { repeated_page_visits: repeatedVisits } });
    }, 10000);

    document.addEventListener("mouseleave", (event) => {
        if (event.clientY < 0 && !isAssistantOpen() && canShowAssistantPrompt() && canTriggerType('exit_intent')) {
            markTriggered('exit_intent');
            track("exit_intent", { metadata: { exit_intent: true } });
            triggerAssistantEngagement("exit_intent", null, false, { pageCategory: inferPageInterest() });
        }
    });

    setInterval(reserveLongSessionEngagement, 10000);
    resetIdlePopupTimer();
    resetIdleActivityTimer();

    const assistantLeadForm = document.getElementById("assistant-lead-form");
    if (assistantLeadForm) {
        assistantLeadForm.addEventListener("input", () => {
            formTouched = true;
            clearTimeout(formHelpTimer);
            formHelpTimer = setTimeout(() => {
                if (!formSubmitted) {
                    track("form_hesitation", {
                        form_id: assistantLeadForm.dataset.formId || "assistant-lead-form",
                        form_abandoned: true
                    });
                }
            }, 8000);
        });
        assistantLeadForm.addEventListener("submit", handleAssistantLeadFormSubmit);
    }

    window.addEventListener("beforeunload", () => {
        if (API_BASE && formTouched && !formSubmitted) {
            const beaconPayload = JSON.stringify({
                session_id: sessionId,
                page,
                event_type: "form_abandon",
                time_spent: Math.round((Date.now() - startedAt) / 1000),
                scroll_depth: maxScroll,
                form_abandoned: true,
                metadata: {}
            });
            if (navigator.sendBeacon) {
                navigator.sendBeacon(`${API_BASE}/api/track`, new Blob([beaconPayload], { type: "application/json" }));
            }
        }
    });
}

async function requestPopup(exitIntent) {
    const payload = {
        session_id: sessionId,
        page,
        page_category: inferPageInterest(),
        time_spent: Math.round((Date.now() - startedAt) / 1000),
        scroll_depth: maxScroll,
        repeated_page_visits: repeatedVisits,
        form_abandoned: formTouched && !formSubmitted,
        exit_intent: exitIntent,
        recent_events: []
    };

    if (!API_BASE) {
        maybeOpenFromLocalActivity("popup_timer", {
            time_spent: payload.time_spent,
            scroll_depth: payload.scroll_depth,
            form_abandoned: payload.form_abandoned,
            metadata: {
                exit_intent: payload.exit_intent,
                repeated_page_visits: payload.repeated_page_visits
            }
        });
        return;
    }

    try {
        const response = await apiFetch("/api/popup-trigger", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const data = await response.json();
        if (data.should_engage) {
            triggerAssistantEngagement("popup_timer", data.message || null, false, { pageCategory: inferPageInterest() });
        }
    } catch (error) {
        console.debug("Popup trigger unavailable until backend is running.", error);
        maybeOpenFromLocalActivity("popup_timer", {
            time_spent: payload.time_spent,
            scroll_depth: payload.scroll_depth,
            form_abandoned: payload.form_abandoned,
            metadata: {
                exit_intent: payload.exit_intent,
                repeated_page_visits: payload.repeated_page_visits
            }
        });
    }
}

initAssistant();
setupTracking();
