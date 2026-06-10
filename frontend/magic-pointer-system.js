/**
 * AI Magic Pointer Assistant POC
 * Proactive page understanding without opening the full chatbot.
 */

(function () {
  const SESSION_KEY = "nexgen_bank_session_id";
  const JOURNEY_KEY = "nexgen_magic_pointer_journey";
  const DEFAULT_API_BASE = "http://127.0.0.1:8000";
  const API_BASES = [
    window.location.origin && window.location.protocol !== "file:" ? window.location.origin : "",
    DEFAULT_API_BASE,
    "http://localhost:8000",
    "http://127.0.0.1:8001",
    "http://localhost:8001",
  ].filter(Boolean);

  class MagicPointerSystem {
    constructor() {
      this.sessionId = this.getSessionId();
      this.page = this.getPageName();
      this.panel = null;
      this.suggestion = null;
      this.pageData = null;
      this.hoverTimer = null;
      this.hoveredTarget = null;
      this.hoverRequestId = 0;
      this.behaviorTracker = null;
      this.workingApiBase = API_BASES[0];
      this.startedAt = Date.now();
      this.maxScroll = 0;
      this.journey = this.updateJourney(this.page);
      this.boundClickHandler = this.handleDocumentClick.bind(this);
      this.boundScrollHandler = this.handleScroll.bind(this);
    }

    init() {
      try {
        if (typeof BehaviorTracker === "function") {
          this.behaviorTracker = new BehaviorTracker();
        }
      } catch (error) {
        console.debug("Behavior tracker unavailable", error);
      }

      document.addEventListener("click", this.boundClickHandler);
      window.addEventListener("scroll", this.boundScrollHandler, { passive: true });
      this.track("page_visit", { journey: this.journey });
      this.setupContextTargets();
      window.setInterval(() => this.refreshJourneyRecommendation(), 12000);
    }

    getSessionId() {
      let id = localStorage.getItem(SESSION_KEY);
      if (!id) {
        id = window.crypto && window.crypto.randomUUID
          ? window.crypto.randomUUID()
          : `session-${Date.now()}-${Math.random().toString(16).slice(2)}`;
        localStorage.setItem(SESSION_KEY, id);
      }
      return id;
    }

    getPageName() {
      const explicit = document.body?.dataset?.page;
      if (explicit) return explicit.replace(".html", "");
      const page = window.location.pathname.split("/").pop() || "home";
      return page.replace(".html", "") || "home";
    }

    readJourney() {
      try {
        const stored = JSON.parse(localStorage.getItem(JOURNEY_KEY) || "[]");
        return Array.isArray(stored) ? stored : [];
      } catch (error) {
        return [];
      }
    }

    updateJourney(page) {
      const journey = this.readJourney();
      const event = { page, at: Date.now() };
      const compact = journey
        .concat(event)
        .filter((item) => item && Date.now() - Number(item.at || 0) < 30 * 60 * 1000)
        .slice(-12);
      localStorage.setItem(JOURNEY_KEY, JSON.stringify(compact));
      return compact;
    }

    collectPageText() {
      const main = document.querySelector("main") || document.body;
      return (main.innerText || "").replace(/\s+/g, " ").trim().slice(0, 6000);
    }

    getPageTitle() {
      return document.querySelector("h1")?.textContent?.trim() || document.title || this.page;
    }

    async apiFetch(path, options = {}) {
      const bases = Array.from(new Set([this.workingApiBase, ...API_BASES]));
      let lastError;
      for (const base of bases) {
        try {
          const response = await fetch(`${base}${path}`, options);
          if (response.ok) {
            this.workingApiBase = base;
            return response;
          }
          lastError = new Error(`API returned ${response.status}`);
        } catch (error) {
          lastError = error;
        }
      }
      throw lastError || new Error("API unavailable");
    }

    async understandPage() {
      const payload = {
        session_id: this.sessionId,
        page: this.page,
        page_title: this.getPageTitle(),
        page_text: this.collectPageText(),
        url: window.location.href,
        navigation_path: this.journey.map((item) => item.page),
      };

      try {
        const response = await this.apiFetch("/api/page-understanding", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        return await response.json();
      } catch (error) {
        console.debug("Page understanding API unavailable; using local demo content", error);
        return this.localUnderstanding();
      }
    }

    localUnderstanding() {
      const profiles = {
        loans: {
          topic: "Loans",
          summary: "This page compares home, personal, and auto loans by EMI, tenure, fees, repayment comfort, eligibility, and FAQs.",
          highlights: [
            ["Interest Rate", "Home and personal loan rates vary by credit score, income, and tenure."],
            ["Loan Amount", "Loan amount depends on product type, income, obligations, and repayment capacity."],
            ["Eligibility", "Income, employment history, age, and credit profile are key factors."],
            ["Processing Fee", "Fees vary by loan type and are usually charged as a percentage of amount."],
          ],
          insight: "A personal loan fits urgent unsecured needs; a home loan fits long-term property funding.",
          actions: ["Explain Loan Eligibility", "Required Documents", "Calculate EMI", "Ask AI"],
        },
        cards: {
          topic: "Credit Cards",
          summary: "This page helps compare cashback, travel, and premium cards by rewards, benefits, fees, and eligibility.",
          highlights: [
            ["Rewards", "Cashback cards are useful for frequent online shopping and daily spends."],
            ["Travel", "Travel cards focus on points, lounge access, and trip benefits."],
            ["Eligibility", "Stable income and healthy credit score are usually required."],
            ["Fees", "Annual fees depend on card tier and may be waived by spends."],
          ],
          insight: "The Rewards Credit Card may fit users who frequently shop online.",
          actions: ["Compare Cards", "Explain Rewards", "Check Eligibility", "Ask AI"],
        },
        investments: {
          topic: "Investments",
          summary: "This page explains savings, deposits, mutual funds, risk level, returns, and planning horizon.",
          highlights: [
            ["FD", "Fixed deposits suit predictable, lower-risk returns."],
            ["RD", "Recurring deposits help build a disciplined monthly savings habit."],
            ["Mutual Funds", "Mutual funds are market-linked and better for longer horizons."],
            ["Planning", "Choose products by goal, risk tolerance, and liquidity needs."],
          ],
          insight: "FDs suit conservative customers; mutual funds suit longer-term growth goals.",
          actions: ["Compare FD vs RD", "Explain Risk", "Plan Investment", "Ask AI"],
        },
        accounts: {
          topic: "Account Opening",
          summary: "This page compares savings, current, and premium accounts with benefits, eligibility, documents, and KYC steps.",
          highlights: [
            ["Savings Account", "Personal banking with deposits, payments, and interest earnings."],
            ["Current Account", "Frequent business transactions and cash-flow management."],
            ["Premium Account", "Preferential service, enhanced limits, and relationship benefits."],
            ["KYC", "Identity proof, address proof, PAN, photograph, and verification are typically required."],
          ],
          insight: "Choose based on transaction frequency, balance comfort, and the service benefits you need.",
          actions: ["Required Documents", "KYC Guide", "Account Comparison", "Chat with ADYA"],
        },
        home: {
          topic: "Digital Banking",
          summary: "This page introduces accounts, loans, cards, investments, support, and AI-powered product discovery.",
          highlights: [
            ["Services", "Savings accounts, loans, credit cards, investments, and support."],
            ["Support", "24/7 AI guidance and proactive product recommendations."],
            ["Security", "Fraud monitoring, alerts, and secure digital banking messaging."],
            ["Next Step", "Explore loans, compare cards, or open an account."],
          ],
          insight: "This page is best for users still deciding which banking product they need.",
          actions: ["Explore Loans", "Compare Cards", "Open Account", "Ask AI"],
        },
      };
      const profile = profiles[this.page] || profiles.home;
      return {
        page: this.page,
        topic: profile.topic,
        summary: profile.summary,
        highlights: profile.highlights.map(([label, value]) => ({ label, value })),
        insight: profile.insight,
        actions: profile.actions,
        intent: profile.topic,
        message: `I see you are exploring ${profile.topic}. I can summarize key details, explain eligibility, list documents, or answer a question.`,
      };
    }

    async showPageAssistant() {
      const data = this.pageData || await this.understandPage();
      this.pageData = data;
      this.closeSuggestion();
      this.renderPanel(data);
      this.track("magic_pointer_impression", { topic: data.topic, intent: data.intent });
    }

    setupContextTargets() {
      const candidates = document.querySelectorAll(
        "button, a[href], [role='button'], input[type='button'], input[type='submit'], [data-track], .product-card, .feature-card, .faq-question, article, section[data-product-section], .comparison-table > div"
      );
      candidates.forEach((target) => {
        if (target.closest("#assistant-root, .mp-assistant, .mp-suggestion")) return;
        target.addEventListener("pointerenter", (event) => {
          if (event.pointerType === "touch") return;
          window.clearTimeout(this.hoverTimer);
          this.hoveredTarget = target;
          const requestId = ++this.hoverRequestId;
          this.hoverTimer = window.setTimeout(() => this.showSuggestion(target, requestId), 350);
        });
        target.addEventListener("pointerleave", () => {
          window.clearTimeout(this.hoverTimer);
          if (this.hoveredTarget === target) {
            this.hoveredTarget = null;
          }
        });
      });
    }

    getElementLabel(target) {
      return [
        target.getAttribute("aria-label"),
        target.dataset.magicLabel,
        target.value,
        target.textContent,
      ].find((value) => value && value.trim())?.replace(/\s+/g, " ").trim() || "This action";
    }

    getElementSummary(target, label) {
      const explicit = target.dataset.magicSummary;
      if (explicit) return explicit.trim();

      const faqAnswer = target.classList.contains("faq-question")
        ? target.nextElementSibling?.textContent?.replace(/\s+/g, " ").trim()
        : "";
      if (faqAnswer) return faqAnswer;

      const card = target.closest(".product-card, article, .feature-card");
      if (card) {
        const description = card.querySelector("p, small")?.textContent?.replace(/\s+/g, " ").trim();
        if (description) return description;
      }

      const context = [
        label,
        target.dataset.track,
        target.dataset.openChat,
        target.getAttribute("href"),
        target.getAttribute("type"),
      ].filter(Boolean).join(" ").toLowerCase();

      const summaries = [
        [/calculate.*emi|emi.*calculate/, "Opens the EMI calculator to estimate monthly loan payments from amount, rate, and tenure."],
        [/compare.*account/, "Compares savings, current, and premium accounts so you can choose the right account type."],
        [/open.*account|account.*apply/, "Starts the account-opening journey and guides you through account selection and KYC."],
        [/start.*application|form.*submit|continue/, "Submits the entered details and continues to the next application step."],
        [/ask adya|get.*recommend|chat|plan with/, "Opens ADYA with this page's context for a focused banking answer."],
        [/compare.*card|card.*benefit/, "Compares card rewards, fees, eligibility, and benefits."],
        [/risk.*profile/, "Helps identify an investment approach based on your goals, time horizon, and risk comfort."],
        [/consult/, "Opens guided help for choosing a suitable banking or investment option."],
        [/explore.*loan|loan/, "Opens loan options, eligibility guidance, document requirements, and EMI details."],
        [/credit.*card|compare.*card/, "Opens credit card options including cashback, travel, and premium benefits."],
        [/invest|deposit/, "Opens savings and investment options such as FD, RD, and mutual funds."],
        [/support|help/, "Opens customer support information and guided assistance."],
        [/close/, "Closes the current page or panel."],
        [/products/, "Shows the available banking product categories."],
        [/home/, "Returns to the NexGen Bank home page."],
      ];
      const matched = summaries.find(([pattern]) => pattern.test(context));
      if (matched) return matched[1];

      const href = target.getAttribute("href");
      if (href && href !== "#") return `Opens ${label} so you can review the related banking information.`;
      return `Selects ${label} and continues with that action.`;
    }

    async showSuggestion(target, requestId) {
      if (this.panel || target.closest("#assistant-root, .mp-assistant, .mp-suggestion")) return;
      this.pageData = this.pageData || await this.understandPage();
      if (requestId !== this.hoverRequestId || this.hoveredTarget !== target) return;
      const data = this.pageData;
      const label = this.getElementLabel(target);
      const summary = this.getElementSummary(target, label);
      this.closeSuggestion();
      const suggestion = document.createElement("aside");
      suggestion.className = "mp-suggestion";
      suggestion.setAttribute("aria-label", `${label} summary`);
      suggestion.innerHTML = `
        <button type="button" class="mp-suggestion-main" data-mp-expand>
          <span class="mp-suggestion-icon">AI</span>
          <span>
            <strong>${this.escape(label)}</strong>
            <small>${this.escape(summary)}</small>
          </span>
        </button>
        <button type="button" class="mp-suggestion-close" data-mp-dismiss aria-label="Dismiss">x</button>
      `;
      suggestion.querySelector("[data-mp-expand]").addEventListener("click", () => this.showPageAssistant());
      suggestion.querySelector("[data-mp-dismiss]").addEventListener("click", () => this.closeSuggestion());
      document.body.appendChild(suggestion);
      this.suggestion = suggestion;
      this.track("magic_pointer_suggestion", {
        hovered_element: label,
        summary,
        selected_product: data.topic,
      });
      this.storeContext(label, data);
    }

    closeSuggestion() {
      if (this.suggestion) {
        this.suggestion.remove();
        this.suggestion = null;
      }
    }

    async storeContext(hoveredElement, data) {
      try {
        await this.apiFetch("/context", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            session_id: this.sessionId,
            currentPage: this.page,
            hoveredElement,
            selectedProduct: data.topic,
            timeSpent: Math.round((Date.now() - this.startedAt) / 1000),
            scrollDepth: this.maxScroll,
            userIntent: data.intent,
            navigationPath: this.journey.map((item) => item.page),
          }),
        });
      } catch (error) {
        console.debug("Context storage unavailable", error);
      }
    }

    renderPanel(data) {
      this.closePanel();
      const panel = document.createElement("section");
      panel.className = "mp-assistant";
      panel.setAttribute("aria-label", "AI Magic Pointer Assistant");
      panel.innerHTML = `
        <div class="mp-header">
          <div class="mp-avatar">AI</div>
          <div>
            <p class="mp-kicker">Magic Pointer</p>
            <h2>${this.escape(data.topic || "Banking Assistant")}</h2>
          </div>
          <button class="mp-icon-btn" type="button" data-mp-close aria-label="Close">x</button>
        </div>
        <p class="mp-message">${this.escape(data.message || "I can help with this page.")}</p>
        <div class="mp-section">
          <span>AI Summary</span>
          <p>${this.escape(data.summary || "")}</p>
        </div>
        <div class="mp-highlights">
          ${(data.highlights || []).slice(0, 4).map((item) => `
            <div class="mp-highlight">
              <strong>${this.escape(item.label)}</strong>
              <p>${this.escape(item.value)}</p>
            </div>
          `).join("")}
        </div>
        <div class="mp-insight">
          <span>Smart Insight</span>
          <p>${this.escape(data.insight || "I can suggest the next best step based on this page.")}</p>
        </div>
        <div class="mp-actions">
          ${(data.actions || ["Ask AI"]).map((action) => `
            <button type="button" data-mp-action="${this.escape(action)}">${this.escape(action)}</button>
          `).join("")}
        </div>
      `;

      panel.querySelector("[data-mp-close]").addEventListener("click", () => this.closePanel());
      panel.querySelectorAll("[data-mp-action]").forEach((button) => {
        button.addEventListener("click", () => this.handleAction(button.dataset.mpAction || "Ask AI", data));
      });

      document.body.appendChild(panel);
      this.panel = panel;
    }

    closePanel() {
      if (this.panel) {
        this.panel.remove();
        this.panel = null;
      }
    }

    handleAction(action, data) {
      this.track("magic_pointer_action", { action, topic: data.topic });
      const normalized = action.toLowerCase();
      if (normalized.includes("explore loans")) {
        window.location.href = "loans.html";
        return;
      }
      if (normalized.includes("compare cards")) {
        window.location.href = "cards.html";
        return;
      }
      if (normalized.includes("open account")) {
        window.location.href = "accounts.html";
        return;
      }
      if (normalized.includes("calculate emi")) {
        this.renderEmiCalculator();
        return;
      }

      let prompt = action;
      if (normalized.includes("eligibility")) prompt = `Explain ${data.topic} eligibility in simple terms.`;
      if (normalized.includes("documents")) prompt = `What documents are required for ${data.topic}?`;
      if (normalized.includes("emi")) prompt = "Help me calculate EMI and explain what affects the monthly payment.";
      if (normalized.includes("open account")) prompt = "Help me open a savings account and explain required KYC documents.";
      if (normalized.includes("risk")) prompt = "Explain investment risk and suitable options for my goals.";

      this.openChat(prompt);
      this.closePanel();
    }

    renderEmiCalculator() {
      if (!this.panel) return;
      const content = this.panel.querySelector(".mp-actions");
      content.innerHTML = `
        <form class="mp-emi-form">
          <label>Loan amount<input name="principal" type="number" min="10000" value="2500000" required></label>
          <label>Annual rate (%)<input name="rate" type="number" min="0.1" step="0.1" value="8.5" required></label>
          <label>Tenure (years)<input name="years" type="number" min="1" max="40" value="20" required></label>
          <button type="submit">Calculate EMI</button>
          <output class="mp-emi-result">Enter your values to estimate the monthly EMI.</output>
        </form>
      `;
      const form = content.querySelector("form");
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        const values = new FormData(form);
        const principal = Number(values.get("principal"));
        const monthlyRate = Number(values.get("rate")) / 1200;
        const months = Number(values.get("years")) * 12;
        const emi = monthlyRate
          ? principal * monthlyRate * Math.pow(1 + monthlyRate, months) / (Math.pow(1 + monthlyRate, months) - 1)
          : principal / months;
        form.querySelector("output").textContent = `Estimated monthly EMI: Rs. ${Math.round(emi).toLocaleString("en-IN")}`;
      });
    }

    openChat(prompt) {
      if (typeof window.openAssistant === "function") {
        window.openAssistant(prompt, true);
        return;
      }
      const launcher = document.querySelector("#assistant-launcher, .ai-launcher-wrapper, .ai-launcher-circular");
      if (launcher) launcher.click();
    }

    refreshJourneyRecommendation() {
      const journey = this.readJourney();
      const path = journey.map((item) => item.page).join(" ");
      const loanIntent = /(loan|emi|faq)/i.test(path) && (path.match(/loan|emi|faq/gi) || []).length >= 3;
      const cardIntent = /(card|credit|reward)/i.test(path) && (path.match(/card|credit|reward/gi) || []).length >= 2;
      const investmentIntent = /(invest|fd|deposit)/i.test(path) && (path.match(/invest|fd|deposit/gi) || []).length >= 2;
      if (!this.panel || !(loanIntent || cardIntent || investmentIntent)) return;

      const topic = loanIntent ? "Home Loans" : cardIntent ? "Credit Cards" : "Investments";
      const message = `Based on your browsing activity, ${topic} seem most relevant to you. Would you like a quick summary of eligibility and required documents?`;
      const messageNode = this.panel.querySelector(".mp-message");
      if (messageNode && messageNode.textContent !== message) {
        messageNode.textContent = message;
      }
    }

    handleDocumentClick(event) {
      const target = event.target.closest("button, a, [data-track]");
      if (!target || target.closest(".mp-assistant")) return;
      const label = [
        target.dataset.track,
        target.textContent,
        target.getAttribute("href"),
      ].filter(Boolean).join(" ").toLowerCase();

      if (/emi|calculator/.test(label)) this.updateJourney("emi-calculator");
      if (/faq|question|documents|required/.test(label)) this.updateJourney(`${this.page}-faq`);
      if (/loan|card|invest|deposit|reward/.test(label)) this.updateJourney(label.slice(0, 50));
      this.track("magic_pointer_observed_click", { label: label.slice(0, 80) });
    }

    handleScroll() {
      const scrollable = document.documentElement.scrollHeight - window.innerHeight;
      if (scrollable <= 0) return;
      this.maxScroll = Math.max(this.maxScroll, Math.round((window.scrollY / scrollable) * 100));
    }

    async track(eventType, metadata = {}) {
      try {
        await this.apiFetch("/api/track", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            session_id: this.sessionId,
            page: this.page,
            event_type: eventType,
            time_spent: Math.round((Date.now() - this.startedAt) / 1000),
            scroll_depth: this.maxScroll,
            metadata: Object.assign({ page_category: this.page }, metadata),
          }),
        });
      } catch (error) {
        console.debug("Magic pointer tracking unavailable", error);
      }
    }

    escape(value) {
      return String(value || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
    }
  }

  window.MagicPointerSystem = MagicPointerSystem;
  window.magicPointerSystem = null;

  document.addEventListener("DOMContentLoaded", () => {
    window.magicPointerSystem = new MagicPointerSystem();
    window.magicPointerSystem.init();
  });
})();
