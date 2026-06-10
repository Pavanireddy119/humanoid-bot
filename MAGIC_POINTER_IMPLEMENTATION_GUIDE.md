# Magic Pointer AI Banking Assistant - Implementation Guide

## 📋 Quick Start

### Backend Setup

```bash
# 1. Install dependencies
cd backend
pip install -r requirements.txt

# Add new requirements:
pip install pydantic-settings python-dotenv

# 2. Initialize database
python -c "from magic_pointer_database import init_db; init_db()"

# 3. Update main.py with Magic Pointer routes
# See MAGIC_POINTER_INTEGRATION_GUIDE.md

# 4. Run server
uvicorn main:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend

# Create components directory if it doesn't exist
mkdir -p components styles

# Components are provided as JSX files
# Copy all component files to frontend/components/
# Copy all style files to frontend/styles/

# The app will be served at http://localhost:8000
```

## 🏗️ Architecture Overview

### Component Hierarchy

```
App
├── MagicPointerProvider
│   ├── BehaviorTracker (background)
│   ├── AIBubble (floating button)
│   ├── ChatWindow (chat interface)
│   └── SuggestionCard (contextual suggestions)
```

### Data Flow

```
User Activity
  ↓
BehaviorTracker (frontend)
  ↓
/api/track-activity (POST)
  ↓
Activity Processing Engine
  ↓
Magic Pointer Suggestion Engine
  ↓
/api/suggestions (response)
  ↓
Frontend Displays Suggestion Card
```

## 🎯 Key Features

### 1. Behavior Tracking

The system tracks:
- **Page Views**: Which products/pages user visits
- **Time Spent**: Duration on each page
- **Scroll Depth**: How far user scrolls
- **Button Clicks**: What actions user takes
- **Form Interactions**: Form field focus/blur
- **Navigation Path**: Sequence of user journey

**Tracked in**: `ActivityLog` table
**Flushed**: Every 5 seconds to backend
**Storage**: localStorage for session ID, sessionStorage for temp data

### 2. Magic Pointer Suggestion Engine

**Rules that trigger suggestions:**

1. **Extended Page Viewing (15s+)**
   - Triggered when user stays on product page > 15 seconds
   - Shows contextual help for that product
   - Examples: Eligibility check, EMI calculator buttons

2. **Action Click Help**
   - Triggered when user clicks CTA buttons (Apply, Open Account)
   - Shows help resources (documents, guides, chat)
   - High urgency (scores 0.92+)

3. **Personalized Recommendation**
   - Triggered based on browsing history
   - Uses inferred banking needs
   - Shows relevant products

4. **Re-engagement**
   - Triggered for returning users after gap
   - Shows "Welcome back" with new products/offers
   - Only for users away > 7 days

5. **Multi-Product Exploration**
   - Triggered when user views 2+ different products
   - Shows comparison tools
   - Indicates active product research

### 3. RAG Chatbot

- **Embedding**: OpenAI API
- **Vector DB**: ChromaDB
- **LLM**: OpenAI GPT-4 or OpenRouter
- **Sources**: Banking knowledge documents
- **Features**:
  - Contextual document retrieval
  - Source attribution
  - Relevance scoring
  - Follow-up suggestions

### 4. Personalization

Based on:
- Products viewed
- Time spent on each page
- Scroll depth patterns
- Click patterns
- Inferred banking needs
- Session engagement

## 📊 Database Schema

### Main Tables

```sql
-- Users: Core user information
CREATE TABLE users (
  id INTEGER PRIMARY KEY,
  user_id STRING UNIQUE,
  first_visit_date DATETIME,
  last_visit_date DATETIME,
  email STRING,
  engagement_score FLOAT,
  ...
)

-- ActivityLog: User actions
CREATE TABLE activity_logs (
  id INTEGER PRIMARY KEY,
  user_id STRING,
  session_id STRING,
  event_type STRING,
  page STRING,
  product_type STRING,
  duration INTEGER,
  metadata JSON,
  timestamp DATETIME,
  ...
)

-- Suggestions: Shown suggestions
CREATE TABLE suggestions (
  id INTEGER PRIMARY KEY,
  suggestion_id STRING,
  user_id STRING,
  suggestion_type STRING,
  content JSON,
  confidence_score FLOAT,
  triggered_by STRING,
  shown_at DATETIME,
  user_action STRING,
  ...
)

-- Chats: Chat history
CREATE TABLE chats (
  id INTEGER PRIMARY KEY,
  chat_id STRING,
  user_id STRING,
  session_id STRING,
  message TEXT,
  response TEXT,
  sources JSON,
  ...
)

-- Recommendations: Personalized recommendations
CREATE TABLE recommendations (
  id INTEGER PRIMARY KEY,
  recommendation_id STRING,
  user_id STRING,
  product_type STRING,
  confidence FLOAT,
  ...
)
```

## 🔌 API Endpoints

### Activity Tracking

```
POST /api/track-activity
Content-Type: application/json

{
  "activities": [
    {
      "user_id": "user_123",
      "session_id": "session_456",
      "event_type": "page_visit",
      "page": "loans",
      "product_type": "home_loan",
      "timestamp": "2024-06-03T10:30:00Z",
      "metadata": { "page_title": "Home Loans" }
    }
  ]
}

Response:
{
  "status": "success",
  "activities_logged": 1,
  "suggestion": { /* Suggestion object if generated */ }
}
```

### Chat

```
POST /api/chat
Content-Type: application/json

{
  "user_id": "user_123",
  "session_id": "session_456",
  "message": "What documents do I need for home loan?"
}

Response:
{
  "message_id": "msg_123",
  "response": "For a home loan you typically need...",
  "sources": [
    {
      "document_id": "doc_1",
      "document_name": "Home Loan Requirements",
      "relevance_score": 0.95,
      "excerpt": "..."
    }
  ],
  "confidence": 0.87
}
```

### Suggestions

```
GET /api/suggestions/{user_id}

Response:
{
  "user_id": "user_123",
  "suggestions": [ /* Array of suggestions */ ],
  "count": 1
}

POST /api/suggestion-feedback
{
  "suggestion_id": "sugg_789",
  "user_id": "user_123",
  "action": "clicked",
  "action_id": "check_eligibility"
}
```

### User Profile

```
GET /api/user-profile/{user_id}

Response:
{
  "user_id": "user_123",
  "profile": {
    "total_sessions": 5,
    "pages_visited": ["home", "loans", "cards"],
    "products_explored": ["home_loan", "credit_card"],
    "engagement_score": 75.5,
    "banking_needs": ["Loan_Interested", "Credit_Card_Interested"],
    "is_first_time_visitor": false,
    "days_since_last_visit": 3
  }
}
```

### Recommendations

```
POST /api/recommendations
{
  "user_id": "user_123",
  "context": { /* Personalization context */ },
  "max_recommendations": 3
}

Response:
{
  "recommendations": [
    {
      "product_type": "home_loan",
      "product_name": "NexGen Home Loans",
      "reason": "You've shown strong interest in home loans",
      "confidence": 0.92,
      "features": ["Competitive rates", "Fast approval"],
      "cta_text": "Check Eligibility",
      "cta_action": "check_eligibility"
    }
  ]
}
```

## 🎨 UI Components

### SuggestionCard
- Floating card with glassmorphism design
- Animated entrance (slide-up, pop-in, fade-in)
- Action buttons
- Confidence indicator
- Auto-dismiss after timeout
- Manual close button

### AIBubble
- Fixed floating button (bottom-right)
- Gradient background (indigo-purple)
- Animated rings for notification
- Notification badge
- Tooltip on hover
- Click to open/close chat

### ChatWindow
- Slide-in animation from right
- Message history with avatars
- Source attribution for RAG responses
- Typing indicator
- Input field with send button
- Responsive design (mobile-friendly)

### BehaviorTracker
- Invisible component (no UI)
- Runs in background
- Tracks all user interactions
- Batches activity events
- Sends to backend via API

## 🔒 Security & Privacy

### Data Protection
- All activity stored in database
- User IDs are anonymized by default
- Encryption recommended for production
- HTTPS/WSS for all communications

### Rate Limiting
- Add rate limits on API endpoints
- Batch activity tracking (5 events per request)
- Suggestion caching (1 minute per user)

### User Consent
- Show privacy notice on first visit
- Allow opt-out of tracking
- Clear data retention policy (90 days recommended)

## 📈 Monitoring & Analytics

### Key Metrics

```python
# Suggestion Performance
- Suggestions shown: Count of suggestions displayed
- Click-through rate: % of suggestions clicked
- Dismissal rate: % of suggestions dismissed
- Conversion rate: Leads from suggestions

# Chat Performance
- Messages sent: Total user messages
- Average response time: Time to generate response
- User satisfaction: Ratings/feedback
- Accuracy: % of questions answered correctly

# User Engagement
- Session count: Total user sessions
- Average session duration: Time spent per session
- Pages per session: Number of pages visited
- Conversion rate: Users who apply for products
```

### Analytics Dashboard

Track in database:
```python
# Monthly metrics
{
  "month": "2024-06",
  "total_users": 1000,
  "total_sessions": 5000,
  "avg_session_duration": 180,
  "suggestion_ctr": 0.35,
  "chat_messages": 2500,
  "conversions": 45
}
```

## 🚀 Deployment

### Environment Variables

```bash
# .env
DATABASE_URL=postgresql://user:password@localhost/nexgen_bank
OPENAI_API_KEY=sk-xxx...
OPENROUTER_API_KEY=sk-or-xxx...
ENVIRONMENT=production
LOG_LEVEL=INFO
```

### Docker Deployment

```dockerfile
FROM python:3.10

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Production Checklist

- [ ] Use PostgreSQL instead of SQLite
- [ ] Enable HTTPS/WSS
- [ ] Setup database backups
- [ ] Configure rate limiting
- [ ] Setup logging and monitoring
- [ ] Enable CORS properly (restrict origins)
- [ ] Setup health checks
- [ ] Configure auto-scaling
- [ ] Setup error tracking (Sentry)
- [ ] Enable caching (Redis)
- [ ] Setup CDN for static assets
- [ ] Configure database indexes
- [ ] Setup alert thresholds

## 🔄 Upgrade Path

### From Version 1.0 to 2.1 (Magic Pointer)

1. **Database Migration**
   ```bash
   python -c "from magic_pointer_database import init_db; init_db()"
   ```

2. **Backend Update**
   - Update main.py with magic_pointer_router
   - Install new dependencies

3. **Frontend Update**
   - Add React components
   - Add CSS stylesheets
   - Wrap App with MagicPointerProvider

4. **Knowledge Base Update**
   - Add banking documents to backend/documents/
   - Re-index ChromaDB

5. **Testing**
   - Test on different pages
   - Verify suggestions trigger correctly
   - Test RAG chatbot responses
   - Check mobile responsiveness

## 📚 Additional Resources

- [Architecture Document](./NEXGEN_MAGIC_POINTER_ARCHITECTURE.md)
- [Integration Guide](./MAGIC_POINTER_INTEGRATION_GUIDE.md)
- [API Reference](./MAGIC_POINTER_API_REFERENCE.md)
- [Component Documentation](./frontend/components/README.md)

## 🤝 Support

For issues or questions:
1. Check existing documentation
2. Review code comments
3. Check error logs
4. Test with sample data
5. Verify API connectivity

## 📝 Version History

- **v2.1.0**: Magic Pointer AI Assistant (current)
- **v2.0.0**: RAG Chatbot with LangGraph
- **v1.0.0**: Initial AI Banking Bot
