# Humanoid Engagement Bot - Complete Implementation Guide

## Overview

The Humanoid Engagement Bot is a fully functional AI-powered popup assistant for the NexGen Bank website. It appears based on user activity (clicks, page visits, time spent) and interacts with users in real-time to provide guidance, support, and personalized recommendations.

## Key Features

### 1. **Intelligent Behavior Tracking**
- **Mouse Movement**: Tracks cursor activity to detect engagement
- **Scroll Depth**: Monitors how far users scroll on pages
- **Time Spent**: Measures session duration on each page
- **Exit Intent**: Detects when users are about to leave
- **Page Navigation**: Tracks which sections users visit

### 2. **Smart Engagement Triggers**
The bot appears automatically when:
- User spends >5 seconds on the site with activity
- User scrolls >50% of a page
- User shows exit intent (mouse moving to close button)
- User clicks on the launcher button manually

### 3. **AI-Powered Conversations**
- **Natural Language Processing**: Uses OpenRouter (GPT-4) for human-like responses
- **Context Awareness**: Remembers conversation history
- **Banking Expertise**: Knowledgeable about all bank products
- **Personality**: Friendly, professional, and helpful tone

### 4. **Product Recommendations**
- Analyzes user behavior to suggest relevant products
- Provides personalized recommendations based on browsing patterns
- Explains features, benefits, and eligibility criteria

### 5. **Lead Capture**
- Collects user information when interest is detected
- Saves leads to database for follow-up
- Qualifies leads based on conversation content

## Technical Architecture

### Frontend Components

#### **HTML Structure** (`frontend/index.html`)
```html
<!-- Chatbot Container -->
<div id="chatbot-container" class="chatbot-container hidden">
    <!-- Header with bot avatar and status -->
    <!-- Chat messages area -->
    <!-- Input field with send button -->
</div>

<!-- Launcher Button -->
<div id="chatbot-launcher" class="chatbot-launcher">
    <div class="launcher-avatar">🤖</div>
    <div class="launcher-text">Hi, I'm Ava. Need help?</div>
</div>
```

#### **CSS Styling** (`frontend/style.css`)
- **Glassmorphism Design**: Modern, translucent UI with blur effects
- **Smooth Animations**: Fade-in, slide-up, typing effects
- **Responsive Layout**: Works on all screen sizes
- **Premium Aesthetics**: Gold accents, dark theme, professional look

#### **JavaScript Logic** (`frontend/script.js`)
- **Activity Tracking**: Monitors user interactions
- **Behavior Analysis**: Sends data to backend for AI processing
- **Chat Management**: Handles message sending/receiving
- **State Management**: Maintains session and conversation history

### Backend Components

#### **FastAPI Server** (`backend/main.py`)
- **`/chat`**: Main conversation endpoint
- **`/analyze-behavior`**: Behavior analysis and engagement decision
- **`/capture-lead`**: Lead information storage
- **`/exit-decision`**: Conversation termination

#### **LangGraph Workflow** (`backend/langgraph_flow.py`)
```
User Behavior → Analyze → Decide Engagement → Converse → Recommend → Qualify → Exit
```

#### **AI Agents** (`backend/agents/`)
1. **Behavior Agent**: Processes user activity data
2. **Decision Agent**: Determines if/when to engage
3. **Conversation Agent**: Generates natural language responses
4. **Recommendation Agent**: Suggests relevant products
5. **Qualification Agent**: Assesses lead quality
6. **Exit Agent**: Manages conversation endings

## How It Works

### User Journey Example

1. **User visits the website**
   - Timer starts tracking session duration
   - Activity listeners are attached

2. **User scrolls through credit cards section**
   - Scroll depth increases
   - Bot detects high engagement (scroll > 50%)

3. **After 5 seconds of activity**
   - Backend analyzes behavior
   - Decision: "Should engage with credit card offer"
   - Bot appears with message: "I see you're interested in our credit cards! Can I help you compare features?"

4. **User asks about cashback rates**
   - Message sent to `/chat` endpoint
   - Conversation agent generates response
   - Bot explains: "Our Obsidian Card offers unlimited 3% cashback worldwide..."

5. **User shows interest in applying**
   - Qualification agent detects high intent
   - Lead agent prepares to capture information
   - Bot asks: "Would you like me to help you start an application?"

6. **User provides email**
   - Lead captured and saved to database
   - Bot provides next steps
   - Conversation ends professionally

## Configuration

### Environment Variables (`.env`)
```env
OPENROUTER_API_KEY=your_api_key_here
OPENROUTER_API_BASE=https://openrouter.ai/api/v1
```

### Engagement Thresholds

In `frontend/script.js`:
```javascript
const ACTIVITY_TRIGGER_DELAY_MS = 5000; // Wait 5 seconds before engaging
```

In `backend/agents/banking_decision_agent.py`:
```python
# Engagement score thresholds
if engagement_score >= 80:  # High confidence engagement
    return get_high_engagement_response(behavior_data)
```

### Bot Personality

In `backend/agents/conversation_agent.py`:
```python
system_prompt = """You are Ava, a humanoid banking engagement assistant...
- Friendly yet professional
- Knowledgeable about all banking products
- Patient and helpful
- Uses emojis occasionally
"""
```

## Testing the Bot

### Manual Testing Steps

1. **Start the backend server**:
   ```bash
   python backend/main.py
   ```
   Server runs at `http://localhost:8000`

2. **Open the website**:
   - Navigate to `http://localhost:8000` in your browser
   - The bot launcher should appear in bottom-right corner

3. **Test automatic engagement**:
   - Scroll down the page
   - Move your mouse around
   - Wait 5-10 seconds
   - Bot should appear automatically

4. **Test manual activation**:
   - Click the launcher button
   - Chat window should open

5. **Test conversation**:
   - Type: "Tell me about your credit cards"
   - Bot should respond with card details
   - Ask follow-up questions

6. **Test exit intent**:
   - Move mouse quickly to top of browser
   - Bot should detect exit intent and show special offer

### Expected Behaviors

✅ **Bot appears after user activity**
✅ **Messages have typing animation**
✅ **Responses are contextually relevant**
✅ **Bot remembers conversation history**
✅ **Product recommendations are personalized**
✅ **Lead capture works when interest is shown**

## Customization Options

### Change Bot Appearance

**Avatar**: Edit `frontend/index.html`
```html
<div class="launcher-avatar">🤖</div> <!-- Change emoji or use image -->
```

**Colors**: Edit `frontend/style.css`
```css
:root {
    --primary: #0a192f;      /* Main background */
    --accent: #ffd700;       /* Gold accent color */
    --text-main: #ccd6f6;    /* Text color */
}
```

### Modify Engagement Logic

**Trigger timing**: Edit `ACTIVITY_TRIGGER_DELAY_MS` in `script.js`

**Decision rules**: Edit `calculate_engagement_score()` in `banking_decision_agent.py`

**Messages**: Edit `get_high_engagement_response()` in `banking_decision_agent.py`

### Add New Products

Edit `backend/agents/recommendation_agent.py`:
```python
products = {
    "new_product": {
        "name": "Product Name",
        "description": "Description",
        "benefits": ["Benefit 1", "Benefit 2"]
    }
}
```

## Troubleshooting

### Bot doesn't appear automatically
- Check if JavaScript is enabled
- Verify `script.js` is loaded
- Check browser console for errors
- Ensure backend server is running

### API errors in console
- Verify `.env` file has valid API key
- Check network connectivity
- Ensure CORS is properly configured

### Slow responses
- Check API rate limits
- Consider using faster model (GPT-3.5-turbo)
- Implement response caching

### Styling issues
- Clear browser cache
- Check CSS file is loaded
- Verify no conflicting styles

## Deployment

### Quick Deploy Options

1. **Render.com**:
   - Connect GitHub repository
   - Set environment variables
   - Deploy automatically

2. **Railway.app**:
   - One-click deployment
   - Automatic database setup
   - Easy scaling

3. **Vercel** (Frontend only):
   - Deploy frontend to Vercel
   - Point to backend API
   - Global CDN

### Production Considerations

- **Use environment variables** for API keys
- **Enable HTTPS** for security
- **Implement rate limiting** to prevent abuse
- **Add monitoring** for errors and performance
- **Set up logging** for debugging
- **Use production database** (PostgreSQL instead of SQLite)

## Performance Metrics

### Key Metrics to Track

1. **Engagement Rate**: % of visitors who interact with bot
2. **Conversion Rate**: % of bot conversations that become leads
3. **Response Time**: Average time for bot to respond
4. **User Satisfaction**: Collect feedback ratings
5. **Drop-off Points**: Where users stop engaging

### Analytics Integration

Add tracking to measure:
```javascript
// In frontend/script.js
function trackBotInteraction(event, data) {
    // Send to analytics service
    gtag('event', 'bot_interaction', {
        'event_category': 'engagement',
        'event_label': event,
        'value': data
    });
}
```

## Future Enhancements

1. **Voice Input**: Add speech-to-text capability
2. **Multi-language Support**: Support multiple languages
3. **Sentiment Analysis**: Detect user emotions
4. **CRM Integration**: Connect to Salesforce/HubSpot
5. **A/B Testing**: Test different engagement strategies
6. **Mobile App**: Native mobile applications
7. **Advanced Analytics**: Real-time dashboard
8. **Human Handoff**: Transfer to human agents when needed

## Support & Resources

- **Documentation**: See `README.md` for detailed API docs
- **Quick Start**: See `QUICKSTART.md` for setup guide
- **API Reference**: See `backend/models.py` for data structures
- **Configuration**: See `CONFIGURATION.md` for settings

## License

MIT License - Feel free to use and modify for your projects.

---

**Built with ❤️ using FastAPI, LangGraph, and OpenAI**