/**
 * Floating AI Assistant Bubble Component
 * Always-visible AI icon that can be clicked to open chat
 */

import React, { useState, useEffect } from 'react';
import '../styles/ai-bubble.css';

export const AIBubble = ({
  onClick,
  hasNotification = false,
  isChatOpen = false,
  unreadCount = 0
}) => {
  const [animate, setAnimate] = useState(false);

  useEffect(() => {
    if (hasNotification) {
      setAnimate(true);
      const timer = setTimeout(() => setAnimate(false), 1000);
      return () => clearTimeout(timer);
    }
  }, [hasNotification]);

  return (
    <button
      className={`ai-bubble-button ${animate ? 'pulse' : ''} ${
        isChatOpen ? 'open' : ''
      }`}
      onClick={onClick}
      aria-label="Open AI Assistant"
      title="AI Assistant - ADYA"
    >
      <div className="bubble-content">
        <svg className="bubble-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M13 10V3L4 14h7v7l9-11h-7z"
          />
        </svg>

        {/* Notification badge */}
        {unreadCount > 0 && (
          <div className="notification-badge">
            <span className="badge-text">
              {unreadCount > 9 ? '9+' : unreadCount}
            </span>
          </div>
        )}
      </div>

      {/* Tooltip */}
      <div className="bubble-tooltip">
        {isChatOpen ? 'Close Chat' : 'Talk to ADYA'}
      </div>

      {/* Animated rings */}
      <div className="bubble-ring ring-1"></div>
      <div className="bubble-ring ring-2"></div>
    </button>
  );
};

export default AIBubble;
