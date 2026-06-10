# Magic Pointer System - API Reference

## Global Access

The Magic Pointer System is available globally once initialized:

```javascript
window.magicPointerSystem  // Main system instance
```

## System Methods

### Initialization & Lifecycle

#### `init()`
Initialize the entire Magic Pointer System.

```javascript
window.magicPointerSystem.init();

// Returns: Promise<void>
// Side effects: Starts behavior tracking and trigger monitoring
```

**Usage:**
```javascript
// Auto-called on DOMContentLoaded
// Can be called manually for re-initialization
window.magicPointerSystem.init();
```

---

#### `enable()`
Start trigger monitoring (resume after disable).

```javascript
window.magicPointerSystem.enable();
```

**Usage:**
```javascript
// Resume after disabling
window.magicPointerSystem.enable();
```

---

#### `disable()`
Stop all trigger monitoring and close any open messages.

```javascript
window.magicPointerSystem.disable();
```

**Usage:**
```javascript
// Disable during form submission
window.magicPointerSystem.disable();
form.submit();
```

---

#### `reset()`
Reset all behavior tracking and triggered intents.

```javascript
window.magicPointerSystem.reset();
```

**Usage:**
```javascript
// Reset on page change or new session
window.magicPointerSystem.reset();
```

---

### Data Access Methods

#### `getBehaviorSummary()`
Get current behavior tracking data.

```javascript
const summary = window.magicPointerSystem.getBehaviorSummary();

// Returns:
{
  mouseVelocity: 250.5,              // pixels per second
  scrollPercentage: 45.2,            // 0-100
  scrollDirection: 'down',           // 'up' | 'down' | 'none'
  totalClicks: 8,                    // total on page
  recentRageClicks: [                // last 30s
    { element: 'button', timestamp: 1234567890, count: 3 }
  ],
  currentPage: 'loans',              // page name
  timeSpentOnPage: 42,               // seconds
  idleTime: 5,                       // seconds
  activeTime: 37,                    // seconds
  visibleSections: ['loan-hero', 'comparison-table'],
  exitIntentDetected: false,         // at top edge
  navigationPath: ['home', 'loans'], // pages visited
  hoveredElements: ['loan-card-1', 'loan-card-2']
}
```

**Usage:**
```javascript
const behavior = window.magicPointerSystem.getBehaviorSummary();

if (behavior.totalClicks > 20) {
  console.log('High engagement');
}

if (behavior.scrollPercentage > 80) {
  console.log('User read most of page');
}
```

---

#### `getCurrentIntent()`
Get AI-predicted intent of current user.

```javascript
const intent = window.magicPointerSystem.getCurrentIntent();

// Returns:
{
  predicted_intent: "Looking for personal loan",
  confidence: 0.92,                  // 0.0 - 1.0
  reason: "User spent 42s on loan page"
}
```

**Possible Intents:**
- `Looking for personal loan`
- `Looking for home loan`
- `Looking for credit card`
- `Looking for savings account`
- `Looking for fixed deposit`
- `Looking for investments`
- `Looking for internet banking help`
- `Looking for customer support`
- `Comparing products`
- `Confused user`
- `Frustrated user`
- `About to leave website`

**Usage:**
```javascript
const intent = window.magicPointerSystem.getCurrentIntent();

if (intent.confidence > 0.8) {
  if (intent.predicted_intent.includes('loan')) {
    showLoanPromotion();
  }
}
```

---

#### `getInsights()`
Get behavioral insights and analytics.

```javascript
const insights = window.magicPointerSystem.getInsights();

// Returns:
{
  engagement_level: 75,              // 0-100, higher = more engaged
  frustration_signals: [
    'Rage clicks detected',
    'High click-to-time ratio'
  ],
  interest_areas: ['loans', 'cards'], // Products viewed
  navigation_pattern: ['home', 'loans', 'cards', 'loans'],
  session_duration: 180,             // seconds
  interaction_intensity: 12          // clicks per minute
}
```

**Usage:**
```javascript
const insights = window.magicPointerSystem.getInsights();

// Check overall engagement
const highEngagement = insights.engagement_level > 70;

// Check if product interested in
const interestedInLoans = insights.interest_areas.includes('loans');

// Check frustration
const userFrustrated = insights.frustration_signals.length > 0;
```

---

### Debug Methods

#### `debugLogBehavior()`
Log detailed behavior analysis to console.

```javascript
window.magicPointerSystem.debugLogBehavior();

// Logs to console:
// - Behavior Summary
// - Current Intent
// - Insights
// - All Possible Triggers
```

**Usage:**
```javascript
// In browser console, for troubleshooting
window.magicPointerSystem.debugLogBehavior();
```

---

#### `debugGetAllTriggers()`
Get all possible trigger conditions and their values.

```javascript
const triggers = window.magicPointerSystem.debugGetAllTriggers();

// Returns:
{
  loan_scenario: null,               // null if not triggered
  card_scenario: {
    trigger_type: 'CARD_HOVER',
    confidence: 0.88,
    message: "Looking for the right credit card?...",
    action: 'open_chat_with_context',
    context: 'credit_card_inquiry'
  },
  exit_intent_scenario: null,
  rage_click_scenario: null,
  long_engagement_scenario: null,
  confused_user_scenario: null
}
```

**Usage:**
```javascript
// See why a trigger appeared or didn't
const triggers = window.magicPointerSystem.debugGetAllTriggers();
console.log(triggers);

// Check specific trigger
if (triggers.loan_scenario) {
  console.log('Loan trigger ready:', triggers.loan_scenario);
}
```

---

### Property Access

#### `isInitialized`
Check if system is running.

```javascript
const isRunning = window.magicPointerSystem.isInitialized;
// Returns: boolean
```

**Usage:**
```javascript
if (!window.magicPointerSystem.isInitialized) {
  console.log('System not initialized');
}
```

---

#### `behaviorTracker`
Direct access to behavior tracker instance.

```javascript
const tracker = window.magicPointerSystem.behaviorTracker;

// Methods available:
tracker.getSummary()                    // Get current behavior
tracker.getMouseVelocity()              // Get mouse speed
tracker.getTotalHoverTime(elementId)    // Get hover duration
tracker.getRecentRageClicks(timeMs)     // Get recent rage clicks
```

---

#### `intentPredictor`
Direct access to intent predictor instance.

```javascript
const predictor = window.magicPointerSystem.intentPredictor;

// Methods available:
predictor.predict()                     // Get intent prediction
predictor.getInsights()                 // Get insights
predictor.isComparingProducts()         // Check if comparing
```

---

#### `triggerSystem`
Direct access to trigger system instance.

```javascript
const triggers = window.magicPointerSystem.triggerSystem;

// Methods available:
triggers.shouldTrigger()                // Check if should trigger
triggers.getTriggerMessage()            // Get trigger details
triggers.resetTriggers()                // Reset shown triggers
```

---

## BehaviorTracker Methods

Direct use (if needed):

```javascript
const tracker = window.magicPointerSystem.behaviorTracker;
```

### Key Methods

#### `getSummary()`
Get snapshot of current behavior.

```javascript
tracker.getSummary();
// Returns: object with all behavior metrics
```

---

#### `getTotalHoverTime(elementId)`
Get total time hovering on element.

```javascript
const hoverMs = tracker.getTotalHoverTime('loan-card-1');
const hoverSeconds = hoverMs / 1000;
```

---

#### `getMouseVelocity()`
Get current mouse speed.

```javascript
const velocityPxPerSec = tracker.getMouseVelocity();
// Returns: number (0 = stationary)
```

---

#### `getRecentRageClicks(withinMs)`
Get rage click events within time window.

```javascript
const rageClicks = tracker.getRecentRageClicks(30000); // last 30s
// Returns: array of rage click events
```

---

## IntentPredictor Methods

Direct use (if needed):

```javascript
const predictor = window.magicPointerSystem.intentPredictor;
```

### Key Methods

#### `predict()`
Get current intent prediction.

```javascript
const intent = predictor.predict();
// Returns: { predicted_intent, confidence, reason }
```

---

#### `getInsights()`
Get behavioral insights.

```javascript
const insights = predictor.getInsights();
// Returns: { engagement_level, frustration_signals, ... }
```

---

## Event Hooks

### Hook Into Trigger Display

```javascript
const originalShow = window.magicPointerSystem.showTriggerMessage;

window.magicPointerSystem.showTriggerMessage = function(trigger) {
  console.log('Trigger about to show:', trigger);
  
  // Send analytics
  gtag('event', 'trigger_impression', {
    trigger_type: trigger.trigger_type,
    confidence: trigger.confidence
  });
  
  // Call original
  originalShow.call(this, trigger);
};
```

---

### Hook Into Trigger Action

```javascript
const originalAction = window.magicPointerSystem.handleTriggerAction;

window.magicPointerSystem.handleTriggerAction = function(trigger) {
  console.log('User clicked trigger:', trigger);
  
  // Track conversion
  gtag('event', 'trigger_click', {
    trigger_type: trigger.trigger_type
  });
  
  // Call original
  originalAction.call(this, trigger);
};
```

---

## Configuration Access

### Change Trigger Frequency

```javascript
window.magicPointerSystem.triggerSystem.minTriggerInterval = 120000;
// Minimum 120 seconds between triggers
```

---

### Change Confidence Threshold

```javascript
window.magicPointerSystem.triggerSystem.triggerConfidenceThreshold = 0.75;
// Only trigger if confidence > 75%
```

---

### Change Idle Threshold

```javascript
window.magicPointerSystem.behaviorTracker.idleThreshold = 45000;
// Consider user idle after 45 seconds of inactivity
```

---

## Complete Example: Custom Analytics Integration

```javascript
// Hook system to send all events to custom analytics
class MagicPointerAnalytics {
  constructor(system) {
    this.system = system;
    this.hookTriggerDisplay();
    this.hookTriggerAction();
    this.hookIntentChange();
  }

  hookTriggerDisplay() {
    const original = this.system.showTriggerMessage;
    this.system.showTriggerMessage = (trigger) => {
      // Send to analytics backend
      fetch('/api/analytics/trigger-impression', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          trigger_type: trigger.trigger_type,
          confidence: trigger.confidence,
          timestamp: Date.now()
        })
      });
      original.call(this.system, trigger);
    };
  }

  hookTriggerAction() {
    const original = this.system.handleTriggerAction;
    this.system.handleTriggerAction = (trigger) => {
      fetch('/api/analytics/trigger-click', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          trigger_type: trigger.trigger_type,
          timestamp: Date.now()
        })
      });
      original.call(this.system, trigger);
    };
  }

  hookIntentChange() {
    setInterval(() => {
      const intent = this.system.getCurrentIntent();
      if (intent && intent.confidence > 0.8) {
        fetch('/api/analytics/intent-detected', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            intent: intent.predicted_intent,
            confidence: intent.confidence,
            timestamp: Date.now()
          })
        });
      }
    }, 30000); // Check every 30 seconds
  }
}

// Initialize analytics tracking
new MagicPointerAnalytics(window.magicPointerSystem);
```

---

## Complete Example: Custom Trigger Scenario

```javascript
// Add a new trigger scenario for abandoned forms

class FormAbandonmentTrigger {
  constructor(system) {
    this.system = system;
    this.formStartTime = null;
    this.formElement = null;
    this.setupFormTracking();
  }

  setupFormTracking() {
    document.addEventListener('focusin', (e) => {
      if (e.target.form) {
        this.formElement = e.target.form;
        this.formStartTime = Date.now();
      }
    });

    document.addEventListener('focusout', (e) => {
      if (e.target.form) {
        const timeInForm = Date.now() - this.formStartTime;
        if (timeInForm > 15000) { // 15 seconds in form
          this.checkForAbandonment();
        }
      }
    });
  }

  checkForAbandonment() {
    // Check if user is idle
    const behavior = this.system.getBehaviorSummary();
    const idleTime = behavior.idleTime;

    if (idleTime > 30) { // User idle 30+ seconds while in form
      const trigger = {
        trigger_type: 'FORM_ABANDONMENT',
        confidence: 0.85,
        message: "Need help completing this form? Our assistant can guide you.",
        action: 'open_chat_with_context',
        context: 'form_help'
      };

      // Create custom message or hook into system
      console.log('Form abandonment detected:', trigger);
    }
  }
}

// Initialize form tracking
new FormAbandonmentTrigger(window.magicPointerSystem);
```

---

## Error Handling

```javascript
// Safe method calls with error handling
try {
  const intent = window.magicPointerSystem.getCurrentIntent();
  if (intent) {
    console.log('Intent:', intent);
  }
} catch (error) {
  console.error('Failed to get intent:', error);
}

// Check if system is ready before accessing
if (window.magicPointerSystem && window.magicPointerSystem.isInitialized) {
  const behavior = window.magicPointerSystem.getBehaviorSummary();
}
```

---

## Performance Considerations

- System uses event delegation for performance
- Behavior tracking is event-driven (no polling)
- Intent analysis runs every 5 seconds
- Trigger checking every 5 seconds
- Memory footprint: ~4-5 MB

---

## Version Information

- **Version**: 1.0
- **Last Updated**: June 2026
- **Browser Support**: Chrome, Firefox, Safari, Edge (iOS 13+)

---

For detailed implementation guide, see: `MAGIC_POINTER_GUIDE.md`  
For quick start, see: `MAGIC_POINTER_QUICKSTART.md`
