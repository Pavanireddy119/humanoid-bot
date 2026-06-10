/**
 * User Behavior Tracking System
 * Tracks mouse, click, scroll, page, and session activity
 * to enable intelligent AI assistant triggering
 */

class BehaviorTracker {
  constructor() {
    this.behavior = {
      mouse: {
        position: { x: 0, y: 0 },
        movementCount: 0,
        movements: [],
        hoverElements: {}
      },
      click: {
        totalClicks: 0,
        clickedElements: {},
        rageClicksDetected: [],
        lastClickTime: 0,
        clickTimestamps: []
      },
      scroll: {
        percentage: 0,
        speed: 0,
        direction: 'none', // 'up', 'down'
        lastScrollTime: 0,
        lastScrollY: 0
      },
      page: {
        currentPage: this.getCurrentPage(),
        timeSpent: 0,
        navigationPath: [this.getCurrentPage()],
        isReturningVisit: this.isReturningVisit()
      },
      session: {
        idleTime: 0,
        activeTime: 0,
        startTime: Date.now(),
        lastActivityTime: Date.now()
      },
      elements: {
        visibleSections: [],
        hoveredElements: [],
        hoverDurations: {}
      },
      exitIntent: {
        topEdgeApproaches: 0,
        lastDetected: null,
        isDetected: false
      }
    };

    this.hoverTracker = new Map();
    this.idleThreshold = 30000; // 30 seconds
    this.init();
  }

  init() {
    this.setupMouseTracking();
    this.setupClickTracking();
    this.setupScrollTracking();
    this.setupPageTracking();
    this.setupExitIntentDetection();
    this.setupSectionVisibilityTracking();
    this.startSessionTracking();
  }

  // ==================== MOUSE TRACKING ====================
  setupMouseTracking() {
    document.addEventListener('mousemove', (e) => {
      this.behavior.mouse.position = { x: e.clientX, y: e.clientY };
      this.behavior.mouse.movementCount++;
      
      // Record movement for velocity calculation
      this.behavior.mouse.movements.push({
        x: e.clientX,
        y: e.clientY,
        time: Date.now()
      });

      // Keep only last 10 movements
      if (this.behavior.mouse.movements.length > 10) {
        this.behavior.mouse.movements.shift();
      }

      this.updateLastActivityTime();
    });

    // Hover duration tracking
    document.addEventListener('mouseenter', (e) => {
      if (e.target.dataset && e.target.dataset.trackHover !== 'false') {
        const elementId = e.target.id || e.target.className;
        const hoverStart = Date.now();
        this.hoverTracker.set(elementId, hoverStart);
        
        if (!this.behavior.elements.hoveredElements.includes(elementId)) {
          this.behavior.elements.hoveredElements.push(elementId);
        }
      }
    }, true);

    document.addEventListener('mouseleave', (e) => {
      if (e.target.dataset && e.target.dataset.trackHover !== 'false') {
        const elementId = e.target.id || e.target.className;
        if (this.hoverTracker.has(elementId)) {
          const duration = Date.now() - this.hoverTracker.get(elementId);
          
          if (!this.behavior.elements.hoverDurations[elementId]) {
            this.behavior.elements.hoverDurations[elementId] = [];
          }
          this.behavior.elements.hoverDurations[elementId].push(duration);
          
          this.hoverTracker.delete(elementId);
        }
      }
    }, true);
  }

  // ==================== CLICK TRACKING ====================
  setupClickTracking() {
    document.addEventListener('click', (e) => {
      const elementId = e.target.id || e.target.className;
      const now = Date.now();

      this.behavior.click.totalClicks++;
      this.behavior.click.clickTimestamps.push(now);

      // Keep only last 10 click timestamps
      if (this.behavior.click.clickTimestamps.length > 10) {
        this.behavior.click.clickTimestamps.shift();
      }

      // Track element clicks
      if (!this.behavior.click.clickedElements[elementId]) {
        this.behavior.click.clickedElements[elementId] = 0;
      }
      this.behavior.click.clickedElements[elementId]++;

      // Detect rage clicks (3+ clicks in 2 seconds)
      const recentClicks = this.behavior.click.clickTimestamps.filter(
        t => now - t < 2000
      );
      if (recentClicks.length >= 3) {
        this.recordRageClick(elementId, now);
      }

      this.behavior.click.lastClickTime = now;
      this.updateLastActivityTime();
    });
  }

  recordRageClick(elementId, timestamp) {
    this.behavior.click.rageClicksDetected.push({
      element: elementId,
      timestamp: timestamp,
      count: this.behavior.click.clickTimestamps.filter(
        t => timestamp - t < 2000
      ).length
    });

    // Keep only last 10 rage click events
    if (this.behavior.click.rageClicksDetected.length > 10) {
      this.behavior.click.rageClicksDetected.shift();
    }
  }

  // ==================== SCROLL TRACKING ====================
  setupScrollTracking() {
    let lastScrollTime = 0;
    let lastScrollY = 0;

    window.addEventListener('scroll', () => {
      const now = Date.now();
      const currentScrollY = window.scrollY;
      const scrollDelta = currentScrollY - lastScrollY;

      // Calculate scroll percentage
      const docHeight = document.documentElement.scrollHeight - window.innerHeight;
      this.behavior.scroll.percentage = docHeight > 0 ? (currentScrollY / docHeight) * 100 : 0;

      // Calculate scroll speed
      const timeDelta = now - lastScrollTime;
      if (timeDelta > 0) {
        this.behavior.scroll.speed = Math.abs(scrollDelta) / timeDelta; // pixels per ms
      }

      // Detect scroll direction
      this.behavior.scroll.direction = scrollDelta > 0 ? 'down' : 'up';

      lastScrollTime = now;
      lastScrollY = currentScrollY;
      this.behavior.scroll.lastScrollTime = now;

      this.updateLastActivityTime();
    });
  }

  // ==================== PAGE TRACKING ====================
  setupPageTracking() {
    window.addEventListener('hashchange', () => {
      const newPage = this.getCurrentPage();
      if (newPage !== this.behavior.page.currentPage) {
        this.behavior.page.navigationPath.push(newPage);
        this.behavior.page.currentPage = newPage;
        this.behavior.page.timeSpent = 0;
      }
    });

    // Track page visibility changes
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        // User left page
      } else {
        // User returned
        this.updateLastActivityTime();
      }
    });
  }

  getCurrentPage() {
    // Extract page name from URL
    const path = window.location.pathname;
    const pageName = path.split('/').pop() || 'home';
    return pageName;
  }

  isReturningVisit() {
    const stored = sessionStorage.getItem('visitCount');
    const count = (parseInt(stored) || 0) + 1;
    sessionStorage.setItem('visitCount', count);
    return count > 1;
  }

  // ==================== EXIT INTENT DETECTION ====================
  setupExitIntentDetection() {
    document.addEventListener('mousemove', (e) => {
      // Detect mouse movement to top edge (exit intent)
      if (e.clientY < 10) {
        this.behavior.exitIntent.topEdgeApproaches++;
        this.behavior.exitIntent.lastDetected = Date.now();
        this.behavior.exitIntent.isDetected = true;
      } else if (e.clientY > 50) {
        this.behavior.exitIntent.isDetected = false;
      }
    });

    // Detect leaving through back button or tab close
    window.addEventListener('beforeunload', () => {
      this.behavior.exitIntent.isDetected = true;
      this.behavior.exitIntent.lastDetected = Date.now();
    });
  }

  // ==================== SECTION VISIBILITY TRACKING ====================
  setupSectionVisibilityTracking() {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          if (!this.behavior.elements.visibleSections.includes(entry.target.id)) {
            this.behavior.elements.visibleSections.push(entry.target.id);
          }
        } else {
          this.behavior.elements.visibleSections = 
            this.behavior.elements.visibleSections.filter(id => id !== entry.target.id);
        }
      });
    });

    // Observe product sections
    document.querySelectorAll('[data-product-section]').forEach(section => {
      observer.observe(section);
    });
  }

  // ==================== SESSION TRACKING ====================
  startSessionTracking() {
    setInterval(() => {
      const now = Date.now();
      const timeSinceLastActivity = now - this.behavior.session.lastActivityTime;

      if (timeSinceLastActivity > this.idleThreshold) {
        this.behavior.session.idleTime += 1000;
      } else {
        this.behavior.session.activeTime += 1000;
      }

      // Update page time spent
      this.behavior.page.timeSpent += 1000;
    }, 1000);
  }

  updateLastActivityTime() {
    this.behavior.session.lastActivityTime = Date.now();
  }

  // ==================== UTILITY METHODS ====================

  /**
   * Get hover duration for a specific element in seconds
   */
  getHoverDuration(elementId) {
    const durations = this.behavior.elements.hoverDurations[elementId] || [];
    if (durations.length === 0) return 0;
    const avgDuration = durations.reduce((a, b) => a + b) / durations.length;
    return Math.round(avgDuration / 1000);
  }

  /**
   * Get total time hovering on an element in seconds
   */
  getTotalHoverTime(elementId) {
    const durations = this.behavior.elements.hoverDurations[elementId] || [];
    const totalMs = durations.reduce((a, b) => a + b, 0);
    return Math.round(totalMs / 1000);
  }

  /**
   * Check if element was hovered longer than threshold (in seconds)
   */
  isElementHoveredLongerThan(elementId, thresholdSeconds) {
    return this.getTotalHoverTime(elementId) > thresholdSeconds;
  }

  /**
   * Get recent rage clicks
   */
  getRecentRageClicks(withinMs = 30000) {
    const now = Date.now();
    return this.behavior.click.rageClicksDetected.filter(
      rc => now - rc.timestamp < withinMs
    );
  }

  /**
   * Get mouse velocity (pixels per second)
   */
  getMouseVelocity() {
    if (this.behavior.mouse.movements.length < 2) return 0;
    const recent = this.behavior.mouse.movements.slice(-2);
    const dx = recent[1].x - recent[0].x;
    const dy = recent[1].y - recent[0].y;
    const distance = Math.sqrt(dx * dx + dy * dy);
    const timeMs = recent[1].time - recent[0].time;
    return timeMs > 0 ? distance / (timeMs / 1000) : 0;
  }

  /**
   * Get detailed behavior summary
   */
  getSummary() {
    return {
      mouseVelocity: this.getMouseVelocity(),
      scrollPercentage: this.behavior.scroll.percentage,
      scrollDirection: this.behavior.scroll.direction,
      totalClicks: this.behavior.click.totalClicks,
      recentRageClicks: this.getRecentRageClicks(),
      currentPage: this.behavior.page.currentPage,
      timeSpentOnPage: Math.round(this.behavior.page.timeSpent / 1000),
      idleTime: Math.round(this.behavior.session.idleTime / 1000),
      activeTime: Math.round(this.behavior.session.activeTime / 1000),
      visibleSections: this.behavior.elements.visibleSections,
      exitIntentDetected: this.behavior.exitIntent.isDetected,
      navigationPath: this.behavior.page.navigationPath,
      hoveredElements: this.behavior.elements.hoveredElements
    };
  }

  /**
   * Reset behavior tracking
   */
  reset() {
    this.behavior.session.idleTime = 0;
    this.behavior.session.activeTime = 0;
    this.behavior.click.totalClicks = 0;
  }
}

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
  module.exports = BehaviorTracker;
}
