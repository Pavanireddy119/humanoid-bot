/**
 * Behavior Tracker Component
 * Tracks user activity (clicks, scrolls, time spent, etc.)
 * Runs in background on all pages
 */

import React, { useEffect, useRef } from 'react';

// Generate unique session ID on first load
const getOrCreateSessionId = () => {
  let sessionId = sessionStorage.getItem('adya_session_id');
  if (!sessionId) {
    sessionId = `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    sessionStorage.setItem('adya_session_id', sessionId);
  }
  return sessionId;
};

// Generate unique user ID (or retrieve from localStorage)
const getOrCreateUserId = () => {
  let userId = localStorage.getItem('adya_user_id');
  if (!userId) {
    userId = `user_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    localStorage.setItem('adya_user_id', userId);
  }
  return userId;
};

export const BehaviorTracker = ({ onSuggestion, onActivityTracked }) => {
  const userId = useRef(getOrCreateUserId()).current;
  const sessionId = useRef(getOrCreateSessionId()).current;
  const activityQueue = useRef([]);
  const pageStartTime = useRef(Date.now());
  const isTracking = useRef(true);
  const lastScrollDepth = useRef(0);
  const currentPage = useRef(getCurrentPage());
  const currentProduct = useRef(null);

  // Determine current page from URL or data attribute
  function getCurrentPage() {
    const pageAttr = document.body.getAttribute('data-page');
    if (pageAttr) return pageAttr;
    
    const path = window.location.pathname.toLowerCase();
    if (path.includes('loans')) return 'loans';
    if (path.includes('cards')) return 'cards';
    if (path.includes('investments')) return 'investments';
    if (path.includes('support')) return 'support';
    return 'home';
  }

  // Track activity event
  const trackActivity = (eventType, metadata = {}) => {
    if (!isTracking.current) return;

    const activity = {
      user_id: userId,
      session_id: sessionId,
      event_type: eventType,
      page: currentPage.current,
      product_type: currentProduct.current,
      timestamp: new Date().toISOString(),
      duration: Math.floor((Date.now() - pageStartTime.current) / 1000),
      metadata
    };

    activityQueue.current.push(activity);
    onActivityTracked?.(activity);

    // Send to backend if queue is getting full
    if (activityQueue.current.length >= 5) {
      flushActivityQueue();
    }
  };

  // Send queued activities to backend
  const flushActivityQueue = async () => {
    if (activityQueue.current.length === 0) return;

    try {
      const response = await fetch('/api/track-activity', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          activities: activityQueue.current
        })
      });

      if (response.ok) {
        // Check for suggestions
        const data = await response.json();
        if (data.suggestion) {
          onSuggestion?.(data.suggestion);
        }
        activityQueue.current = [];
      }
    } catch (error) {
      console.error('Error tracking activity:', error);
    }
  };

  // Track page visit
  useEffect(() => {
    trackActivity('page_visit', {
      page_title: document.title
    });

    return () => {
      trackActivity('time_spent', {
        duration: Math.floor((Date.now() - pageStartTime.current) / 1000)
      });
      flushActivityQueue();
    };
  }, []);

  // Track click events
  useEffect(() => {
    const handleClick = (e) => {
      const target = e.target;
      const buttonName = target.textContent || target.getAttribute('aria-label') || target.className;
      
      // Track product clicks
      const productAttr = target.closest('[data-product]')?.getAttribute('data-product');
      if (productAttr) {
        currentProduct.current = productAttr;
      }

      trackActivity('button_click', {
        button_name: buttonName,
        element_id: target.id,
        element_class: target.className
      });
    };

    document.addEventListener('click', handleClick, true);
    return () => document.removeEventListener('click', handleClick, true);
  }, []);

  // Track scroll depth
  useEffect(() => {
    const handleScroll = () => {
      const scrollHeight = document.documentElement.scrollHeight - window.innerHeight;
      const scrolled = window.scrollY;
      const scrollDepth = scrollHeight > 0 ? (scrolled / scrollHeight) * 100 : 0;

      // Only track significant scroll changes (5% increments)
      if (scrollDepth - lastScrollDepth.current >= 5) {
        lastScrollDepth.current = scrollDepth;
        trackActivity('scroll', {
          scroll_depth: (scrollDepth / 100).toFixed(2)
        });
      }
    };

    let scrollTimeout;
    const handleScrollThrottled = () => {
      clearTimeout(scrollTimeout);
      scrollTimeout = setTimeout(handleScroll, 200);
    };

    window.addEventListener('scroll', handleScrollThrottled);
    return () => {
      window.removeEventListener('scroll', handleScrollThrottled);
      clearTimeout(scrollTimeout);
    };
  }, []);

  // Track form interactions
  useEffect(() => {
    const handleFormInteraction = (e) => {
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT') {
        trackActivity('form_interact', {
          field_name: e.target.name,
          field_type: e.target.type
        });
      }
    };

    document.addEventListener('focus', handleFormInteraction, true);
    return () => document.removeEventListener('focus', handleFormInteraction, true);
  }, []);

  // Periodically flush activity queue
  useEffect(() => {
    const interval = setInterval(() => {
      flushActivityQueue();
    }, 5000); // Flush every 5 seconds

    return () => clearInterval(interval);
  }, []);

  // Flush remaining activities before unload
  useEffect(() => {
    const handleBeforeUnload = () => {
      // Synchronous flush for before unload
      if (activityQueue.current.length > 0) {
        navigator.sendBeacon('/api/track-activity', JSON.stringify({
          activities: activityQueue.current
        }));
      }
    };

    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, []);

  // Return null - this is a tracking component
  return null;
};

// Export user and session ID for other components
export const useADYAContext = () => ({
  userId: getOrCreateUserId(),
  sessionId: getOrCreateSessionId()
});

export default BehaviorTracker;
