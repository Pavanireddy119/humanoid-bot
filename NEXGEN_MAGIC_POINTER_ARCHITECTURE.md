# NexGen Bank - Magic Pointer AI Assistant Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         USER BROWSER / FRONTEND                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                               │
│  ┌──────────────────┐    ┌──────────────────┐    ┌─────────────────────┐   │
│  │  Page Content    │    │  Behavior        │    │  Magic Pointer      │   │
│  │  (Banking Site)  │───▶│  Tracker         │───▶│  Suggestion Card    │   │
│  └──────────────────┘    └──────────────────┘    └─────────────────────┘   │
│                                                           │                   │
│                                                           ▼                   │
│                                                    ┌──────────────────┐     │
│                                                    │ Floating AI       │     │
│                                                    │ Suggestion Card   │     │
│                                                    │ (Glassmorphism)   │     │
│                                                    └──────────────────┘     │
│                                                           │                   │
│                           Click Suggestion               │                   │
│                           or AI Icon                      ▼                   │
│                                                    ┌──────────────────┐     │
│                                                    │ Chat Window      │     │
│                                                    │ (Slide from      │     │
│                                                    │  Right with      │     │
│                                                    │  Animation)      │     │
│                                                    └──────────────────┘     │
│                                                           │                   │
└───────────────────────────────────────────────────────────┼───────────────────┘
                                                            │
                        ┌───────────────────────────────────┼─────────────────────────┐
                        │                                   │                         │
                        ▼                                   ▼                         ▼
        ┌──────────────────────────────────────────────────────────────────────────────────┐
        │                           FastAPI BACKEND                                         │
        ├──────────────────────────────────────────────────────────────────────────────────┤
        │                                                                                    │
        │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐   │
        │  │  Activity    │  │  Magic       │  │  RAG Chatbot │  │  Personalization │   │
        │  │  Tracking    │  │  Pointer     │  │  Engine      │  │  Recommendation  │   │
        │  │  Engine      │  │  Suggestion  │  │              │  │  Engine          │   │
        │  │              │  │  Engine      │  │              │  │                  │   │
        │  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────────┘   │
        │         │                  │                │                  │                │
        │         └──────────────────┼────────────────┼──────────────────┘                │
        │                            │                │                                   │
        │                            ▼                ▼                                   │
        │                    ┌────────────────────────────────┐                          │
        │                    │   API Endpoints                │                          │
        │                    │ /track-activity                │                          │
        │                    │ /get-suggestion                │                          │
        │                    │ /chat                          │                          │
        │                    │ /page-summary                  │                          │
        │                    │ /recommendations               │                          │
        │                    │ /rag-search                    │                          │
        │                    └────────────────────────────────┘                          │
        │                            │                                                    │
        └────────────────────────────┼────────────────────────────────────────────────────┘
                                     │
        ┌────────────────────────────┼────────────────────────────────────────────────────┐
        │                            ▼                                                    │
        │  ┌─────────────────────────────────────────────────────────────────────────┐   │
        │  │                         DATABASE LAYER                                  │   │
        │  ├─────────────────────────────────────────────────────────────────────────┤   │
        │  │                                                                         │   │
        │  │  SQLite/PostgreSQL          ChromaDB Vector Database                   │   │
        │  │  ├── Users                  ├── Page Embeddings                        │   │
        │  │  ├── Activity Logs          ├── Product Embeddings                    │   │
        │  │  ├── Chat History           ├── FAQ Embeddings                         │   │
        │  │  ├── Recommendations        ├── Policy Embeddings                     │   │
        │  │  ├── Behavior Patterns      └── Loan Document Embeddings             │   │
        │  │  └── User Profiles                                                    │   │
        │  │                                                                         │   │
        │  └─────────────────────────────────────────────────────────────────────────┘   │
        │                                                                                   │
        └───────────────────────────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. **Frontend Architecture**

#### Behavior Tracking System
- **Activity Tracker**: Monitors user interactions (clicks, scrolls, time on page)
- **Page Context Detector**: Identifies current page/product being viewed
- **Session Manager**: Manages user session and activity history
- **Storage Layer**: localStorage/sessionStorage for temporary data

#### Magic Pointer System
- **Suggestion Engine**: Decides when to show suggestions
- **Suggestion Card Component**: Beautiful floating card with glassmorphism
- **Chat Trigger**: Opens chat window on demand
- **Animation System**: Smooth transitions and effects

#### RAG Chat Interface
- **Chat Component**: Modern chat UI with message history
- **Input Handler**: Message input and submission
- **Response Renderer**: Display AI responses with formatting
- **Document Reference**: Show which documents were used

#### AI Assistant UI
- **Floating Bubble**: Always-visible AI icon
- **Suggestion Card**: Contextual suggestion display
- **Chat Window**: Full conversation interface
- **Typing Indicator**: Show when AI is thinking

### 2. **Backend Architecture**

#### Activity Processing Pipeline
```
Activity Event
  ↓
Normalize & Validate
  ↓
Enrich with Context
  ↓
Store in DB
  ↓
Trigger Suggestion Engine
  ↓
Generate Suggestion (if applicable)
  ↓
Return to Frontend
```

#### Magic Pointer Suggestion Engine
- **Rules Engine**: Behavioral triggers (time spent, pages viewed, actions)
- **Context Analyzer**: Understanding user intent from activity
- **Suggestion Generator**: Create contextual suggestions
- **Confidence Scorer**: Determine if suggestion should be shown

#### RAG Chatbot Pipeline
```
User Question
  ↓
Embedding Model (OpenAI)
  ↓
Vector Search (ChromaDB)
  ↓
Retrieve Top Documents
  ↓
LLM Processing (OpenAI/OpenRouter)
  ↓
Response Generation
  ↓
Return with Source References
```

#### Personalization Engine
- **User Profile**: Accumulated from browsing behavior
- **Pattern Recognition**: Identify user banking needs
- **Recommendation Generator**: Suggest relevant products
- **Learning System**: Improve suggestions over time

### 3. **Data Models**

#### Activity Log
```python
{
    user_id: str,
    event_type: str,  # page_visit, button_click, scroll, time_spent
    page: str,        # home, loans, cards, investments
    product_type: str,  # home_loan, credit_card, etc.
    timestamp: datetime,
    metadata: dict,   # Additional context
    duration: int,    # Time spent in seconds
    context: str      # Page title, button name, etc.
}
```

#### User Behavior Profile
```python
{
    user_id: str,
    total_sessions: int,
    pages_visited: list,
    products_explored: list,
    last_activity: datetime,
    engagement_score: float,
    banking_needs: list,  # Inferred needs
    preferences: dict
}
```

#### Suggestion
```python
{
    id: str,
    user_id: str,
    suggestion_type: str,  # help_offer, product_recommendation, etc.
    title: str,
    description: str,
    actions: list,  # Action buttons
    confidence: float,
    triggered_by: str,  # The rule that triggered it
    shown_at: datetime,
    interaction: str  # clicked, ignored, dismissed
}
```

## Behavior Triggers

### Trigger 1: Extended Page Viewing
**Condition**: User on specific product page > 15 seconds
**Action**: Show contextual help suggestion

### Trigger 2: Product Exploration Pattern
**Condition**: User viewed loan EMI calculator + eligibility checker
**Action**: Show pre-approval offer

### Trigger 3: Multi-Product Navigation
**Condition**: User browsed 3+ products in session
**Action**: Show personalized recommendations

### Trigger 4: Call-to-Action Interaction
**Condition**: User clicked on action button (Open Account, Apply Now)
**Action**: Show help options for that action

### Trigger 5: Document Navigation
**Condition**: User viewing documents/FAQs section
**Action**: Show RAG chatbot for Q&A

### Trigger 6: Engagement Milestone
**Condition**: First time on site OR returning after 7+ days
**Action**: Show welcome/re-engagement suggestion

## Technical Stack

### Frontend
- **Framework**: React 18+ with Hooks
- **Styling**: Tailwind CSS + Custom CSS
- **Animations**: Framer Motion
- **State Management**: React Context + localStorage
- **HTTP Client**: Axios

### Backend
- **Framework**: FastAPI 0.104+
- **Database**: SQLite/PostgreSQL with SQLAlchemy
- **Vector DB**: ChromaDB for embeddings
- **LLM**: OpenAI GPT-4 or OpenRouter
- **Task Queue**: Optional - Celery for async tasks
- **Async**: aiosqlite for non-blocking DB calls

### Infrastructure
- **Frontend Hosting**: Static file serving from FastAPI
- **Backend Hosting**: Docker + Cloud deployment ready
- **Vector DB**: Embedded ChromaDB (can scale to server)
- **Embedding Model**: OpenAI API (can switch to local)

## API Endpoints

```
POST   /api/track-activity           - Log user activity
GET    /api/suggestions/{user_id}    - Get contextual suggestions
POST   /api/chat                     - Send chat message
GET    /api/page-summary             - Get AI summary of current page
GET    /api/recommendations          - Get personalized recommendations
POST   /api/rag-search               - Search knowledge base
GET    /api/user-profile             - Get user behavior profile
POST   /api/initialize-session       - Start new user session
GET    /api/conversation-history     - Get chat history
POST   /api/feedback                 - Store user feedback
GET    /api/documents                - List available documents
```

## Data Flow Scenarios

### Scenario 1: User Visits Home Loans Page

```
1. User navigates to Home Loans page
   └─▶ Frontend loads loans.html
   
2. Behavior Tracker activates
   └─▶ Logs: page_visit event
   
3. Backend receives activity
   └─▶ Stores in activity_logs table
   └─▶ Updates user_profiles with loans engagement
   
4. Magic Pointer engine checks triggers
   └─▶ Checks: time_on_page > 15 seconds
   └─▶ Checks: is_first_visit_to_products
   
5. After 15 seconds, engine generates suggestion
   └─▶ Creates suggestion card
   └─▶ Sends contextual buttons (Eligibility, EMI, Docs)
   
6. Suggestion displays on screen
   └─▶ Floating card with glassmorphism
   └─▶ Smooth animation from bottom
```

### Scenario 2: User Clicks EMI Calculator + Eligibility + Applies

```
1. User clicks "EMI Calculator" → logs event
2. User clicks "Check Eligibility" → logs event
3. User clicks "Apply Now" button → logs event
4. Backend detects pattern:
   - Viewed page
   - Clicked calculator
   - Checked eligibility
   └─▶ High intent to apply
5. Magic Pointer shows:
   "Ready to apply? I can help with documents and process."
   Buttons: [Documents, Process Guide, Chat]
```

### Scenario 3: User Asks RAG Chatbot Question

```
1. User opens chat window
2. User types: "What documents do I need for home loan?"
3. Frontend sends to backend
4. Backend:
   a. Embeds question using OpenAI API
   b. Searches ChromaDB for similar documents
   c. Retrieves top 3-5 relevant documents
   d. Passes to LLM with context
   e. LLM generates contextual answer
   f. Returns answer + source references
5. Chat displays answer with "Sources" section
```

## Installation & Setup

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Initialize database
python -c "from database import init_db; init_db()"

# Run server
uvicorn main:app --reload --port 8000
```

### Frontend Setup
```bash
cd frontend
# Served by FastAPI static files mount
# Access at http://localhost:8000
```

## Performance Considerations

1. **Activity Tracking**: Batch requests every 5 seconds to reduce API calls
2. **Suggestion Generation**: Cache suggestions for 1 minute per user
3. **RAG Search**: Cache embeddings and use efficient vector search
4. **Database**: Use indexes on frequently queried columns
5. **Frontend**: Lazy load components, use Web Workers for tracking

## Security & Privacy

1. **User Data**: Store activities in user-scoped records
2. **Encryption**: Use HTTPS/WSS for all communications
3. **Rate Limiting**: Implement rate limits on API endpoints
4. **Data Retention**: Archive old activity logs (>90 days)
5. **User Consent**: Show privacy notice before tracking

## Monitoring & Analytics

1. **Suggestion Performance**: Track suggestion shown/clicked/dismissed rates
2. **Chat Performance**: Monitor RAG accuracy and response times
3. **User Engagement**: Track session duration and feature usage
4. **System Health**: Monitor API response times and error rates
5. **A/B Testing**: Test different suggestion strategies

## Future Enhancements

1. **Multi-language Support**: Localize suggestions and responses
2. **Voice Interaction**: Add voice input/output to chat
3. **Mobile App**: Native mobile version with offline support
4. **Advanced Analytics**: Deep learning for user intent prediction
5. **Integration**: Connect with actual banking backend
6. **ML Personalization**: Use collaborative filtering for recommendations
7. **Sentiment Analysis**: Detect user frustration and escalate
8. **Predictive Triggers**: Use ML to predict user needs before they search
