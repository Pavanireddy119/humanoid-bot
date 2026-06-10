/**
 * AI Intent Prediction Engine
 * Analyzes user behavior and predicts their banking needs
 */

class IntentPredictor {
  constructor(behaviorTracker) {
    this.tracker = behaviorTracker;
    this.intents = {
      LOAN: 'Looking for personal loan',
      HOME_LOAN: 'Looking for home loan',
      CREDIT_CARD: 'Looking for credit card',
      SAVINGS_ACCOUNT: 'Looking for savings account',
      FIXED_DEPOSIT: 'Looking for fixed deposit',
      INVESTMENTS: 'Looking for investments',
      NETBANKING: 'Looking for internet banking help',
      CUSTOMER_SUPPORT: 'Looking for customer support',
      COMPARING_PRODUCTS: 'Comparing products',
      CONFUSED_USER: 'Confused user',
      FRUSTRATED_USER: 'Frustrated user',
      ABOUT_TO_LEAVE: 'About to leave website'
    };

    this.keywords = {
      LOAN: ['loan', 'borrow', 'lending', 'emi', 'personal loan', 'quick loan'],
      HOME_LOAN: ['home', 'mortgage', 'property', 'home loan', 'housing'],
      CREDIT_CARD: ['card', 'credit', 'cashback', 'rewards', 'visa', 'mastercard'],
      SAVINGS_ACCOUNT: ['savings', 'account', 'open account', 'deposit'],
      FIXED_DEPOSIT: ['fd', 'fixed', 'deposit', 'interest', 'maturity'],
      INVESTMENTS: ['invest', 'mutual fund', 'stocks', 'portfolio', 'growth'],
      NETBANKING: ['banking', 'login', 'app', 'transfer', 'payment'],
      CUSTOMER_SUPPORT: ['support', 'help', 'contact', 'complaint', 'service']
    };
  }

  /**
   * Main intent prediction function
   */
  predict() {
    const behavior = this.tracker.behavior;
    const summary = this.tracker.getSummary();

    // Check for exit intent
    if (this.isExitIntent(behavior)) {
      return {
        predicted_intent: this.intents.ABOUT_TO_LEAVE,
        confidence: 0.9,
        reason: 'User is moving towards browser edge or about to leave'
      };
    }

    // Check for frustrated user
    if (this.isFrustratedUser(summary)) {
      return {
        predicted_intent: this.intents.FRUSTRATED_USER,
        confidence: this.calculateFrustrationConfidence(summary),
        reason: 'Multiple rage clicks and rapid interactions detected'
      };
    }

    // Predict intent based on page activity
    const pageIntent = this.predictByPageActivity(summary);
    if (pageIntent) {
      return pageIntent;
    }

    // Predict intent based on element interactions
    const interactionIntent = this.predictByElementInteraction(summary);
    if (interactionIntent) {
      return interactionIntent;
    }

    // Default: general assistance
    return {
      predicted_intent: 'General inquiry',
      confidence: 0.3,
      reason: 'Insufficient behavioral data for specific intent prediction'
    };
  }

  /**
   * Check if user is about to leave
   */
  isExitIntent(behavior) {
    const exitBehavior = behavior.exitIntent;
    const scrollBehavior = behavior.scroll;

    // Mouse moving to top edge
    if (exitBehavior.isDetected && exitBehavior.topEdgeApproaches > 3) {
      return true;
    }

    // Scrolling to top rapidly
    if (scrollBehavior.direction === 'up' && scrollBehavior.speed > 5) {
      return true;
    }

    // Idle for extended period with low engagement
    const idleRatio = behavior.session.idleTime / 
      (behavior.session.idleTime + behavior.session.activeTime + 1);
    if (idleRatio > 0.7) {
      return true;
    }

    return false;
  }

  /**
   * Detect frustrated user behavior
   */
  isFrustratedUser(summary) {
    const rageClicks = summary.recentRageClicks.length;
    const clicks = summary.totalClicks;
    const timeOnPage = summary.timeSpentOnPage;

    // High click ratio with low time spent = frustration
    const clickRatio = timeOnPage > 0 ? clicks / (timeOnPage / 60) : 0;
    const hasRageClicks = rageClicks > 0;

    return hasRageClicks || clickRatio > 10;
  }

  /**
   * Calculate frustration confidence
   */
  calculateFrustrationConfidence(summary) {
    const rageClicks = summary.recentRageClicks.length;
    const baseConfidence = Math.min(0.5 + (rageClicks * 0.1), 0.95);
    return parseFloat(baseConfidence.toFixed(2));
  }

  /**
   * Predict intent based on current page
   */
  predictByPageActivity(summary) {
    const page = summary.currentPage.toLowerCase();
    const timeOnPage = summary.timeSpentOnPage;

    // Define page-to-intent mappings
    const pageIntentMap = {
      'loans': { intent: this.intents.LOAN, minTime: 15 },
      'home-loan': { intent: this.intents.HOME_LOAN, minTime: 20 },
      'personal-loan': { intent: this.intents.LOAN, minTime: 15 },
      'cards': { intent: this.intents.CREDIT_CARD, minTime: 10 },
      'credit-card': { intent: this.intents.CREDIT_CARD, minTime: 10 },
      'savings': { intent: this.intents.SAVINGS_ACCOUNT, minTime: 15 },
      'deposits': { intent: this.intents.FIXED_DEPOSIT, minTime: 15 },
      'investments': { intent: this.intents.INVESTMENTS, minTime: 15 },
      'netbanking': { intent: this.intents.NETBANKING, minTime: 10 },
      'support': { intent: this.intents.CUSTOMER_SUPPORT, minTime: 5 }
    };

    // Check if current page matches any intent
    for (const [pageName, mapping] of Object.entries(pageIntentMap)) {
      if (page.includes(pageName) && timeOnPage >= mapping.minTime) {
        return {
          predicted_intent: mapping.intent,
          confidence: Math.min(0.5 + (timeOnPage / 60), 0.95),
          reason: `User spent ${timeOnPage}s on ${page}`
        };
      }
    }

    return null;
  }

  /**
   * Predict intent based on element interactions
   */
  predictByElementInteraction(summary) {
    const hoveredElements = summary.hoveredElements;
    
    // Map elements to intents
    const elementIntentMap = {
      'loan-section': this.intents.LOAN,
      'credit-card-section': this.intents.CREDIT_CARD,
      'savings-section': this.intents.SAVINGS_ACCOUNT,
      'deposit-section': this.intents.FIXED_DEPOSIT,
      'investment-section': this.intents.INVESTMENTS
    };

    for (const element of hoveredElements) {
      for (const [selector, intent] of Object.entries(elementIntentMap)) {
        if (element.includes(selector)) {
          // Check hover duration
          const hoverTime = this.tracker.getTotalHoverTime(element);
          if (hoverTime >= 10) {
            return {
              predicted_intent: intent,
              confidence: Math.min(0.5 + (hoverTime / 30), 0.85),
              reason: `User hovered on ${element} for ${hoverTime}s`
            };
          }
        }
      }
    }

    return null;
  }

  /**
   * Predict if user is comparing products
   */
  isComparingProducts(summary) {
    const visibleSections = summary.visibleSections.length;
    const navigationPath = summary.navigationPath;

    // User viewing multiple product sections
    if (visibleSections >= 2) {
      return {
        predicted_intent: this.intents.COMPARING_PRODUCTS,
        confidence: 0.7,
        reason: `User viewing ${visibleSections} product sections`
      };
    }

    // User navigating between multiple product pages
    const productPages = navigationPath.filter(p => 
      ['loans', 'cards', 'savings', 'deposits', 'investments'].some(prod => p.includes(prod))
    );
    if (productPages.length >= 2) {
      return {
        predicted_intent: this.intents.COMPARING_PRODUCTS,
        confidence: 0.75,
        reason: 'User navigating between multiple product pages'
      };
    }

    return null;
  }

  /**
   * Get behavioral insights
   */
  getInsights() {
    const behavior = this.tracker.behavior;
    const summary = this.tracker.getSummary();

    return {
      engagement_level: this.calculateEngagementLevel(summary),
      frustration_signals: this.calculateFrustrationSignals(summary),
      interest_areas: this.identifyInterestAreas(summary),
      navigation_pattern: summary.navigationPath,
      session_duration: summary.activeTime,
      interaction_intensity: this.calculateInteractionIntensity(summary)
    };
  }

  calculateEngagementLevel(summary) {
    const timeWeight = Math.min(summary.activeTime / 300, 1); // 5 min = high
    const clickWeight = Math.min(summary.totalClicks / 50, 1); // 50 clicks = high
    const hoverWeight = summary.hoveredElements.length / 10; // 10 elements = high

    const engagement = (timeWeight + clickWeight + hoverWeight) / 3;
    return Math.round(engagement * 100);
  }

  calculateFrustrationSignals(summary) {
    const signals = [];
    
    if (summary.recentRageClicks.length > 0) {
      signals.push('Rage clicks detected');
    }

    if (summary.scrollPercentage === 0 || summary.scrollPercentage === 100) {
      signals.push('Erratic scrolling');
    }

    if (summary.totalClicks > 20 && summary.timeSpentOnPage < 30) {
      signals.push('High click-to-time ratio');
    }

    return signals;
  }

  identifyInterestAreas(summary) {
    const areas = {};
    
    summary.visibleSections.forEach(section => {
      if (section.includes('loan')) areas.loans = true;
      if (section.includes('card')) areas.cards = true;
      if (section.includes('savings')) areas.savings = true;
      if (section.includes('invest')) areas.investments = true;
    });

    return Object.keys(areas);
  }

  calculateInteractionIntensity(summary) {
    const clicks = summary.totalClicks;
    const timeSeconds = summary.activeTime;
    
    if (timeSeconds === 0) return 0;
    
    const intensity = clicks / (timeSeconds / 60); // clicks per minute
    return Math.min(Math.round(intensity), 100);
  }
}

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
  module.exports = IntentPredictor;
}
