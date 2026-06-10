/**
 * Magic Pointer Trigger System
 * Intelligently decides when to show assistant trigger message
 * Based on user behavior and intent prediction
 */

class MagicPointerTrigger {
  constructor(behaviorTracker, intentPredictor) {
    this.tracker = behaviorTracker;
    this.predictor = intentPredictor;
    this.triggeredIntents = new Set(); // Track shown intents to avoid repetition
    this.lastTriggerTime = 0;
    this.minTriggerInterval = 60000; // 60 seconds minimum between triggers
    this.triggerConfidenceThreshold = 0.6;
    this.activeScenarios = [];
  }

  /**
   * Check if trigger message should be shown
   */
  shouldTrigger() {
    // Don't trigger too frequently
    if (Date.now() - this.lastTriggerTime < this.minTriggerInterval) {
      return null;
    }

    const behavior = this.tracker.behavior;
    const summary = this.tracker.getSummary();

    // Check each scenario
    const scenarios = [
      this.checkLoanScenario(behavior, summary),
      this.checkCardScenario(behavior, summary),
      this.checkExitIntentScenario(behavior, summary),
      this.checkRageClickScenario(behavior, summary),
      this.checkLongEngagementScenario(behavior, summary),
      this.checkConfusedUserScenario(behavior, summary)
    ];

    // Filter valid scenarios
    const validScenarios = scenarios.filter(s => s !== null);
    
    if (validScenarios.length === 0) {
      return null;
    }

    // Sort by confidence and return highest
    validScenarios.sort((a, b) => b.confidence - a.confidence);
    const topScenario = validScenarios[0];

    if (topScenario.confidence >= this.triggerConfidenceThreshold) {
      // Avoid showing same intent twice
      if (this.triggeredIntents.has(topScenario.trigger_type)) {
        return null;
      }

      this.lastTriggerTime = Date.now();
      this.triggeredIntents.add(topScenario.trigger_type);
      return topScenario;
    }

    return null;
  }

  /**
   * Scenario 1: User spending time on loan page
   */
  checkLoanScenario(behavior, summary) {
    const page = summary.currentPage.toLowerCase();
    const timeSpent = summary.timeSpentOnPage;

    if ((page.includes('loan') || page.includes('loans')) && timeSpent >= 30) {
      return {
        trigger_type: 'LOAN_PAGE',
        confidence: Math.min(0.9 + (timeSpent - 30) / 100, 0.99),
        message: "I noticed you're exploring loan options. Would you like me to help calculate EMI, check eligibility, or compare loan products?",
        action: 'open_chat_with_context',
        context: 'loan_inquiry'
      };
    }

    return null;
  }

  /**
   * Scenario 2: User hovering on credit card section
   */
  checkCardScenario(behavior, summary) {
    const hoveredElements = summary.hoveredElements;
    
    for (const element of hoveredElements) {
      if (element.includes('card')) {
        const hoverTime = this.tracker.getTotalHoverTime(element);
        
        if (hoverTime >= 10) {
          return {
            trigger_type: 'CARD_HOVER',
            confidence: Math.min(0.85 + (hoverTime - 10) / 50, 0.95),
            message: "Looking for the right credit card? I can help compare cashback, rewards, travel benefits, and fees.",
            action: 'open_chat_with_context',
            context: 'credit_card_inquiry'
          };
        }
      }
    }

    return null;
  }

  /**
   * Scenario 3: Exit intent detected
   */
  checkExitIntentScenario(behavior, summary) {
    if (summary.exitIntentDetected && behavior.exitIntent.topEdgeApproaches >= 2) {
      return {
        trigger_type: 'EXIT_INTENT',
        confidence: 0.92,
        message: "Before you leave, I can quickly answer any questions about loans, accounts, cards, or investments. Just ask!",
        action: 'open_chat',
        context: 'exit_intent'
      };
    }

    return null;
  }

  /**
   * Scenario 4: Rage clicks detected
   */
  checkRageClickScenario(behavior, summary) {
    const rageClicks = summary.recentRageClicks;

    if (rageClicks.length > 0) {
      const recentRages = rageClicks.filter(
        rc => Date.now() - rc.timestamp < 30000
      );

      if (recentRages.length > 0) {
        return {
          trigger_type: 'RAGE_CLICK',
          confidence: 0.88,
          message: "It looks like you're having trouble finding something. How can I help you navigate our banking products?",
          action: 'open_chat',
          context: 'user_struggling'
        };
      }
    }

    return null;
  }

  /**
   * Scenario 5: Extended engagement with low clarity
   */
  checkLongEngagementScenario(behavior, summary) {
    const timeSpent = summary.timeSpentOnPage;
    const clicks = summary.totalClicks;

    // User spent long time but high click-to-time ratio = confusion
    if (timeSpent >= 45 && clicks > 15) {
      const clickRatio = clicks / (timeSpent / 60);

      if (clickRatio > 10) {
        return {
          trigger_type: 'CONFUSED_USER',
          confidence: Math.min(0.75 + (clickRatio - 10) / 20, 0.90),
          message: "I see you've been exploring. Can I help explain our products or guide you to what you need?",
          action: 'open_chat',
          context: 'product_guidance'
        };
      }
    }

    return null;
  }

  /**
   * Scenario 6: User viewing multiple product sections
   */
  checkConfusedUserScenario(behavior, summary) {
    const visibleSections = summary.visibleSections.length;
    const navigationPath = summary.navigationPath;

    // Visiting multiple unrelated pages
    if (navigationPath.length >= 4) {
      const uniquePages = new Set(navigationPath).size;
      
      if (uniquePages >= 3) {
        return {
          trigger_type: 'COMPARING_PRODUCTS',
          confidence: 0.70,
          message: "Comparing different banking products? I can help you find the best option based on your needs.",
          action: 'open_chat_with_context',
          context: 'product_comparison'
        };
      }
    }

    return null;
  }

  /**
   * Get trigger message to display
   */
  getTriggerMessage() {
    const trigger = this.shouldTrigger();
    if (!trigger) return null;

    return {
      ...trigger,
      timestamp: Date.now()
    };
  }

  /**
   * Reset triggered intents (call on page change or session reset)
   */
  resetTriggers() {
    this.triggeredIntents.clear();
    this.lastTriggerTime = 0;
  }

  /**
   * Check if specific trigger was already shown
   */
  wasTriggerShown(triggerType) {
    return this.triggeredIntents.has(triggerType);
  }

  /**
   * Allow retriggering of specific intent after delay
   */
  allowRetrigger(triggerType) {
    this.triggeredIntents.delete(triggerType);
  }

  /**
   * Get all possible scenarios for debugging
   */
  getAllPossibleTriggers() {
    const behavior = this.tracker.behavior;
    const summary = this.tracker.getSummary();

    return {
      loan_scenario: this.checkLoanScenario(behavior, summary),
      card_scenario: this.checkCardScenario(behavior, summary),
      exit_intent_scenario: this.checkExitIntentScenario(behavior, summary),
      rage_click_scenario: this.checkRageClickScenario(behavior, summary),
      long_engagement_scenario: this.checkLongEngagementScenario(behavior, summary),
      confused_user_scenario: this.checkConfusedUserScenario(behavior, summary)
    };
  }
}

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
  module.exports = MagicPointerTrigger;
}
