/**
 * Modern Chat Window Component
 * RAG-powered chatbot interface with document references
 */

import React, { useState, useRef, useEffect } from 'react';
import '../styles/chat-window.css';

export const ChatWindow = ({ isOpen, onClose, userId, sessionId }) => {
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'assistant',
      content: "Hi! I'm ADYA, your AI banking assistant. How can I help you today?",
      timestamp: new Date(),
      sources: []
    }
  ]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [showSources, setShowSources] = useState(false);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    if (isOpen) {
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  }, [isOpen]);

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    const userMessage = {
      id: `msg_${Date.now()}`,
      role: 'user',
      content: inputValue,
      timestamp: new Date(),
      sources: []
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputValue('');
    setIsLoading(true);

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: userId,
          session_id: sessionId,
          message: inputValue,
          conversation_history: messages
        })
      });

      const data = await response.json();

      const assistantMessage = {
        id: data.message_id,
        role: 'assistant',
        content: data.response,
        timestamp: new Date(),
        sources: data.sources || [],
        confidence: data.confidence
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      const errorMessage = {
        id: `msg_error_${Date.now()}`,
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again later.',
        timestamp: new Date(),
        sources: []
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="chat-window-container">
      {/* Header */}
      <div className="chat-header">
        <div className="chat-header-content">
          <h2 className="chat-title">ADYA Assistant</h2>
          <p className="chat-subtitle">Your AI Banking Advisor</p>
        </div>
        <button className="chat-close-btn" onClick={onClose} aria-label="Close chat">
          ✕
        </button>
      </div>

      {/* Messages Container */}
      <div className="chat-messages">
        {messages.map((msg) => (
          <div key={msg.id} className={`chat-message ${msg.role}`}>
            <div className="message-avatar">
              {msg.role === 'assistant' ? (
                <div className="avatar-ai">A</div>
              ) : (
                <div className="avatar-user">Y</div>
              )}
            </div>

            <div className="message-content">
              <p className="message-text">{msg.content}</p>

              {/* Sources for assistant messages */}
              {msg.sources && msg.sources.length > 0 && (
                <div className="message-sources">
                  <details className="sources-details">
                    <summary className="sources-summary">
                      📚 Sources ({msg.sources.length})
                    </summary>
                    <div className="sources-list">
                      {msg.sources.map((source, idx) => (
                        <div key={idx} className="source-item">
                          <span className="source-name">{source.document_name}</span>
                          <span className="source-relevance">
                            {(source.relevance_score * 100).toFixed(0)}% match
                          </span>
                          <p className="source-excerpt">{source.excerpt}</p>
                        </div>
                      ))}
                    </div>
                  </details>
                </div>
              )}

              <span className="message-timestamp">
                {msg.timestamp.toLocaleTimeString([], {
                  hour: '2-digit',
                  minute: '2-digit'
                })}
              </span>
            </div>
          </div>
        ))}

        {/* Loading indicator */}
        {isLoading && (
          <div className="chat-message assistant">
            <div className="message-avatar">
              <div className="avatar-ai">A</div>
            </div>
            <div className="message-content">
              <div className="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Form */}
      <form className="chat-input-form" onSubmit={handleSendMessage}>
        <input
          ref={inputRef}
          type="text"
          className="chat-input"
          placeholder="Ask about loans, cards, accounts..."
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          disabled={isLoading}
          maxLength={500}
        />
        <button
          type="submit"
          className="chat-send-btn"
          disabled={!inputValue.trim() || isLoading}
          aria-label="Send message"
        >
          <svg viewBox="0 0 24 24" fill="currentColor">
            <path d="M16.6915026,12.4744748 L3.50612381,13.2599618 C3.19218622,13.2599618 3.03521743,13.4170592 3.03521743,13.5741566 L1.15159189,20.0151496 C0.8376543,20.8006365 0.99,21.89 1.77946707,22.52 C2.41,22.99 3.50612381,23.1 4.13399899,22.8429026 L21.714504,14.0454487 C22.6563168,13.5741566 23.1272231,12.6315722 22.9702544,11.6889879 L4.13399899,1.16027309 C3.34915502,0.9031757 2.40734225,1.01346812 1.77946707,1.4847602 C0.994623095,2.11383504 0.837654326,3.20745691 1.15159189,3.99294372 L3.03521743,10.4339467 C3.03521743,10.5910441 3.34915502,10.7481414 3.50612381,10.7481414 L16.6915026,11.5336283 C16.6915026,11.5336283 17.1624089,11.5336283 17.1624089,12.0048204 C17.1624089,12.4744748 16.6915026,12.4744748 16.6915026,12.4744748 Z" />
          </svg>
        </button>
      </form>
    </div>
  );
};

export default ChatWindow;
