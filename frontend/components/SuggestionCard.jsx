/**
 * Magic Pointer Suggestion Card Component
 * Beautiful floating suggestion card with glassmorphism design
 */

import React, { useState, useEffect } from 'react';
import '../styles/magic-pointer-suggestions.css';

export const SuggestionCard = ({ suggestion, onAction, onDismiss }) => {
  const [visible, setVisible] = useState(true);
  const [fadeOut, setFadeOut] = useState(false);

  useEffect(() => {
    if (suggestion.expires_in_seconds) {
      const timer = setTimeout(() => {
        handleDismiss();
      }, suggestion.expires_in_seconds * 1000);
      return () => clearTimeout(timer);
    }
  }, [suggestion]);

  const handleDismiss = () => {
    setFadeOut(true);
    setTimeout(() => {
      setVisible(false);
      onDismiss?.(suggestion.suggestion_id);
    }, 300);
  };

  const handleAction = (action) => {
    onAction?.(suggestion.suggestion_id, action.action_id);
    handleDismiss();
  };

  if (!visible) return null;

  return (
    <div
      className={`magic-suggestion-card ${suggestion.show_animation} ${
        fadeOut ? 'fade-out' : ''
      }`}
      role="dialog"
      aria-label="AI Assistant Suggestion"
    >
      {/* Close button */}
      {suggestion.dismissible && (
        <button
          className="suggestion-close-btn"
          onClick={handleDismiss}
          aria-label="Dismiss suggestion"
        >
          ✕
        </button>
      )}

      {/* Card content */}
      <div className="suggestion-header">
        <span className="suggestion-emoji">{suggestion.content.emoji}</span>
        <h3 className="suggestion-title">{suggestion.content.title}</h3>
      </div>

      <p className="suggestion-description">
        {suggestion.content.description}
      </p>

      {/* Action buttons */}
      <div className="suggestion-actions">
        {suggestion.content.actions.map((action) => (
          <button
            key={action.action_id}
            className={`suggestion-action-btn ${
              action.action_id === 'dismiss' ? 'secondary' : ''
            }`}
            onClick={() => handleAction(action)}
          >
            {action.icon && <span className="action-icon">{action.icon}</span>}
            {action.label}
          </button>
        ))}
      </div>

      {/* Confidence indicator */}
      <div className="suggestion-confidence">
        <span className="confidence-text">
          {(suggestion.confidence_score * 100).toFixed(0)}% relevant
        </span>
        <div className="confidence-bar">
          <div
            className="confidence-fill"
            style={{ width: `${suggestion.confidence_score * 100}%` }}
          />
        </div>
      </div>

      {/* Powered by ADYA */}
      <div className="suggestion-footer">
        <span className="powered-by">Powered by ADYA</span>
      </div>
    </div>
  );
};

export default SuggestionCard;
