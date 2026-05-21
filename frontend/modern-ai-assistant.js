/**
 * Modern NexGen AI Assistant - Visual Enhancements
 * Premium Banking Chatbot UI Styling
 * 
 * NOTE: This script provides visual enhancements only.
 * The core assistant functionality is handled by script.js.
 * This prevents conflicts and duplicate popups.
 */

// Prevent multiple initializations
(function() {
    if (window._modernAssistantLoaded) return;
    window._modernAssistantLoaded = true;

    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initModernEnhancements);
    } else {
        initModernEnhancements();
    }

    function initModernEnhancements() {
        // Only setup the search widget - no duplicate assistant creation
        setupSearchWidget();
        
        // Add visual enhancements to existing assistant elements
        enhanceExistingAssistant();
        
        console.log('Modern AI Assistant: Visual enhancements applied');
    }

    /**
     * Setup AI Search Widget in Hero Section
     */
    function setupSearchWidget() {
        const searchInput = document.querySelector('.ai-search-input');
        const sendBtn = document.querySelector('.ai-search-send-btn');
        const voiceBtn = document.querySelector('.ai-search-icon-btn');
        
        if (searchInput) {
            // Focus effect
            searchInput.addEventListener('focus', () => {
                searchInput.parentElement.classList.add('focused');
            });
            
            searchInput.addEventListener('blur', () => {
                searchInput.parentElement.classList.remove('focused');
            });
            
            // Submit on Enter - uses existing sendChat function from script.js
            searchInput.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    const query = searchInput.value.trim();
                    if (query) {
                        searchInput.value = '';
                        // Use existing sendChat function from script.js if available
                        if (typeof sendChat === 'function') {
                            sendChat(query);
                        }
                    }
                }
            });
        }
        
        if (sendBtn) {
            sendBtn.addEventListener('click', () => {
                if (searchInput && searchInput.value.trim()) {
                    const query = searchInput.value.trim();
                    searchInput.value = '';
                    if (typeof sendChat === 'function') {
                        sendChat(query);
                    }
                }
            });
        }
        
        if (voiceBtn) {
            voiceBtn.addEventListener('click', () => {
                initiateVoiceSearch();
            });
        }
    }

    /**
     * Voice search functionality
     */
    function initiateVoiceSearch() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        
        if (!SpeechRecognition) {
            alert("Voice input is not supported in your browser.");
            return;
        }
        
        const recognition = new SpeechRecognition();
        recognition.continuous = false;
        recognition.interimResults = true;
        recognition.lang = 'en-US';
        
        const searchInput = document.querySelector('.ai-search-input');
        const voiceBtn = document.querySelector('.ai-search-icon-btn');
        
        voiceBtn?.classList.add('listening');
        
        recognition.onresult = (event) => {
            let transcript = '';
            for (let i = event.resultIndex; i < event.results.length; i++) {
                transcript += event.results[i][0].transcript;
            }
            if (searchInput) searchInput.value = transcript;
        };
        
        recognition.onerror = (event) => {
            console.error("Voice error:", event.error);
        };
        
        recognition.onend = () => {
            voiceBtn?.classList.remove('listening');
        };
        
        recognition.start();
    }

    /**
     * Add visual enhancements to existing assistant elements
     * Works with elements created by script.js
     */
    function enhanceExistingAssistant() {
        // Add modern styling classes to existing elements if they exist
        const launcher = document.getElementById('assistant-launcher');
        if (launcher && !launcher.classList.contains('modern-launcher')) {
            launcher.classList.add('modern-launcher');
        }
        
        const panel = document.getElementById('assistant-panel');
        if (panel && !panel.classList.contains('modern-panel')) {
            panel.classList.add('modern-panel');
        }
    }

    // Add enhanced CSS styles
    const style = document.createElement("style");
    style.textContent = `
        /* Enhanced launcher styling */
        .ai-launcher.modern-launcher {
            transition: all 0.3s ease;
        }
        
        .ai-launcher.modern-launcher:hover {
            transform: translateY(-3px) scale(1.02);
        }
        
        /* Enhanced panel styling */
        .ai-chat-panel.modern-panel {
            border-radius: 20px;
            overflow: hidden;
        }
        
        /* Search widget focused state */
        .ai-search-input-wrapper.focused {
            border-color: #3B82F6 !important;
            box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.1);
        }
        
        /* Listening animation */
        .ai-input-icon-btn.listening,
        .ai-search-icon-btn.listening {
            animation: pulse 1s infinite;
            background: rgba(59, 130, 246, 0.1);
            color: #3B82F6;
        }

        @keyframes pulse {
            0%, 100% { transform: scale(1); }
            50% { transform: scale(1.1); }
        }
        
        /* Smooth transitions for all interactive elements */
        .ai-launcher,
        .ai-chat-panel,
        .ai-suggestion-chip,
        .ai-quick-action-card,
        .ai-send-btn {
            transition: all 0.25s ease;
        }
        
        /* Enhanced message animations */
        .ai-message {
            animation: messageSlideIn 0.3s ease-out;
        }
        
        @keyframes messageSlideIn {
            from {
                opacity: 0;
                transform: translateY(10px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
    `;
    document.head.appendChild(style);
})();