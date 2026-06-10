# ⚡ Magic Pointer - Quick Reference Guide

**Fast lookup for common tasks and commands**

---

## 🚀 Quick Start Commands

### Backend Setup (3 commands)
```bash
# 1. Copy backend modules
cp magic_pointer_*.py backend/

# 2. Install dependencies
pip install -r REQUIREMENTS_UPDATED.txt

# 3. Run server
uvicorn backend.main:app --reload --port 8000
```

### Frontend Setup (2 commands)
```bash
# 1. Copy React components and styles
cp frontend/components/*.jsx your_project/components/
cp frontend/styles/*.css your_project/styles/

# 2. Start React development server
npm start
```

---

## 📝 Core Configuration

### Environment Variables (.env)
```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/nexgen

# API Keys
OPENAI_API_KEY=sk-...
OPENROUTER_API_KEY=sk-or-...

# Settings
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=INFO

# Frontend
REACT_APP_API_URL=http://localhost:8000
```

### Update main.py
```python
# Add imports
from backend.magic_pointer_routes import router as magic_pointer_router
from backend.magic_pointer_database import init_db as init_magic_db

# Add router (after app creation)
app.include_router(magic_pointer_router)

# Add database initialization
init_magic_db()
```

### Update App.jsx
```jsx
import { MagicPointerProvider } from './components/MagicPointerProvider';
import './styles/magic-pointer.css';

<MagicPointerProvider apiBaseUrl="http://localhost:8000">
  <YourApp />
</MagicPointerProvider>
```

### Mark Pages
```jsx
// On home page
<div data-page="home">...</div>

// On loans page
<div data-page="loans">...</div>

// On cards page
<div data-page="cards">...</div>

// On investments page
<div data-page="investments">...</div>
```

### Mark Product Buttons
```jsx
// Credit card button
<button data-product="credit_card">Apply Now</button>

// Home loan button
<button data-product="home_loan">Apply Now</button>

// Savings account button
<button data-product="savings_account">Open Account</button>
```

---

## 🔌 API Quick Reference

### Track Activity
```bash
POST /api/track-activity
Content-Type: application/json

{
  "user_id": "user123",
  "session_id": "session456",
  "event_type": "page_view",
  "page": "loans",
  "duration": 15
}

Response:
{
  "status": "success",
  "suggestion": {
    "id": "sug123",
    "title": "Need Help with Home Loans?",
    "confidence": 0.92
  }
}
```

### Chat
```bash
POST /api/chat
{
  "user_id": "user123",
  "session_id": "session456",
  "message": "What documents do I need for a home loan?",
  "conversation_history": [...]
}

Response:
{
  "response": "For a home loan, you typically need...",
  "sources": [
    {
      "document": "loan_requirements.txt",
      "relevance": 0.95
    }
  ]
}
```

### Get User Profile
```bash
GET /api/user-profile/user123

Response:
{
  "user_id": "user123",
  "engagement_score": 0.78,
  "inferred_interests": ["home_loans", "savings"],
  "session_count": 5,
  "total_duration": 450
}
```

### Get Recommendations
```bash
POST /api/recommendations
{
  "user_id": "user123",
  "session_id": "session456"
}

Response:
{
  "recommendations": [
    {
      "product": "home_loan",
      "reason": "Based on browsing history",
      "confidence": 0.87
    }
  ]
}
```

---

## 📊 Behavioral Triggers

| Trigger | Condition | Confidence | Time |
|---------|-----------|-----------|------|
| Page Viewing | > 15s on product | 0.92 | Auto |
| Button Click | Click "Apply" | 0.95 | Immediate |
| Recommendation | Based on history | 0.78 | Auto |
| Re-engagement | 7+ days return | 0.80 | On visit |
| Comparison | 2+ products | 0.75 | Auto |

---

## 🗄️ Database Queries

### Get Active Users
```sql
SELECT COUNT(DISTINCT user_id) as active_users
FROM activity_logs
WHERE timestamp > NOW() - INTERVAL 1 DAY;
```

### Get Top Products
```sql
SELECT product_type, COUNT(*) as views
FROM activity_logs
WHERE event_type = 'view'
GROUP BY product_type
ORDER BY views DESC;
```

### Get Suggestion Performance
```sql
SELECT 
  suggestion_id,
  COUNT(*) as shown,
  SUM(CASE WHEN user_action = 'clicked' THEN 1 ELSE 0 END) as clicked
FROM suggestions
GROUP BY suggestion_id;
```

---

## 🎯 Component Props

### MagicPointerProvider
```jsx
<MagicPointerProvider 
  apiBaseUrl="http://localhost:8000"
  enableTracking={true}
  trackingInterval={5000}
  suggestionTimeout={30000}
>
  {children}
</MagicPointerProvider>
```

### BehaviorTracker
```jsx
<BehaviorTracker 
  trackingEnabled={true}
  batchSize={5}
  flushInterval={5000}
  onActivityLog={(event) => {}}
/>
```

### AIBubble
```jsx
<AIBubble 
  onClick={handleOpen}
  hasNotification={true}
  isChatOpen={false}
  unreadCount={2}
/>
```

### ChatWindow
```jsx
<ChatWindow 
  isOpen={true}
  onClose={handleClose}
  userId="user123"
  sessionId="session456"
/>
```

### SuggestionCard
```jsx
<SuggestionCard 
  suggestion={suggestionData}
  onAction={handleAction}
  onDismiss={handleDismiss}
/>
```

---

## 🎨 CSS Customization

### Primary Colors
```css
--primary-color: #6366f1;      /* Indigo */
--secondary-color: #10b981;    /* Emerald */
--accent-color: #f59e0b;       /* Amber */
```

### Shadow & Blur
```css
--shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.05);
--shadow-lg: 0 10px 15px rgba(0, 0, 0, 0.1);
--blur-sm: blur(4px);
--blur-md: blur(10px);
```

### Animations
```css
--transition-fast: 150ms cubic-bezier(0.4, 0, 0.2, 1);
--transition-normal: 300ms cubic-bezier(0.4, 0, 0.2, 1);
--transition-slow: 500ms cubic-bezier(0.4, 0, 0.2, 1);
```

---

## 🔍 Testing Checklist

### Activity Tracking
- [ ] Navigate to loans page
- [ ] Wait 15+ seconds
- [ ] Open browser console
- [ ] See /api/track-activity calls
- [ ] Check suggestion appears

### Chat
- [ ] Click on suggestion "Open Chat"
- [ ] Type message
- [ ] Get response
- [ ] See source documents
- [ ] Test multi-turn conversation

### Personalization
- [ ] Visit multiple pages
- [ ] Check user profile API
- [ ] Verify engagement score
- [ ] Test recommendations

### Mobile
- [ ] Test on mobile browser
- [ ] Check responsive layout
- [ ] Verify touch interactions
- [ ] Test animations

### Performance
- [ ] Check Network tab
- [ ] Verify < 200ms API latency
- [ ] Check Memory usage
- [ ] Verify 60fps animations

---

## 🐛 Debugging Tips

### Suggestions Not Appearing?
```javascript
// Check console
const user_id = localStorage.getItem('magic_pointer_user_id');
console.log('User ID:', user_id);

// Check API response
fetch('/api/track-activity', {...})
  .then(r => r.json())
  .then(data => console.log('Response:', data));
```

### Chat Not Working?
```bash
# Check backend running
curl http://localhost:8000/api/health

# Check API response
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test","message":"hello"}'
```

### CSS Not Loading?
```bash
# Check file paths
# In browser DevTools:
# - Network tab
# - Filter by .css
# - See if files load
```

---

## 📦 Docker Quick Commands

### Build
```bash
docker build -t nexgen/backend:latest .
```

### Run
```bash
docker run -p 8000:8000 \
  -e DATABASE_URL=postgresql://... \
  -e OPENAI_API_KEY=sk-... \
  nexgen/backend:latest
```

### Compose
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Stop services
docker-compose down
```

---

## 🚀 Deployment Quick Commands

### Production URLs
```bash
# Frontend
https://nexgen-bank.com

# Backend API
https://api.nexgen-bank.com/api

# WebSocket
wss://api.nexgen-bank.com/ws
```

### Kubernetes
```bash
# Deploy
kubectl apply -f backend-deployment.yaml

# Scale
kubectl scale deployment nexgen-backend --replicas=5

# Logs
kubectl logs -f deployment/nexgen-backend

# Status
kubectl get pods
```

---

## 📈 Monitoring Commands

### View Metrics
```bash
# Prometheus endpoint
curl http://localhost:9090

# Grafana dashboard
http://localhost:3000

# Check health
curl http://localhost:8000/api/health
```

### Database Backups
```bash
# Backup PostgreSQL
pg_dump -U user -d nexgen > backup.sql

# Restore
psql -U user -d nexgen < backup.sql

# Backup ChromaDB
tar -czf chromadb_backup.tar.gz backend/chroma_store/
```

---

## 🔑 Environment Presets

### Development
```bash
ENVIRONMENT=development
DEBUG=true
DATABASE_URL=sqlite:///./magic_pointer.db
LOG_LEVEL=DEBUG
```

### Staging
```bash
ENVIRONMENT=staging
DEBUG=false
DATABASE_URL=postgresql://...
LOG_LEVEL=INFO
```

### Production
```bash
ENVIRONMENT=production
DEBUG=false
DATABASE_URL=postgresql://...
LOG_LEVEL=WARNING
RATE_LIMIT_ENABLED=true
```

---

## 📞 Common Issues & Fixes

| Issue | Solution |
|-------|----------|
| CORS errors | Check CORS_ORIGINS in .env |
| Database error | Verify DATABASE_URL and connection |
| Suggestions not showing | Wait 15s on page, check console |
| Chat empty | Verify documents in documents/ folder |
| API 500 error | Check server logs with `docker logs` |
| Slow response | Check database indexes, add caching |

---

## 🎯 Performance Targets

- API latency: < 200ms ✅
- Suggestion latency: < 100ms ✅
- Chat response: < 2s ✅
- Frontend bundle: < 150KB ✅
- Memory usage: < 200MB ✅

---

## 📚 File Quick Links

| Document | Purpose |
|----------|---------|
| [MAGIC_POINTER_COMPLETE_SUMMARY.md](./MAGIC_POINTER_COMPLETE_SUMMARY.md) | Full overview |
| [NEXGEN_MAGIC_POINTER_ARCHITECTURE.md](./NEXGEN_MAGIC_POINTER_ARCHITECTURE.md) | Architecture |
| [MAGIC_POINTER_IMPLEMENTATION_GUIDE.md](./MAGIC_POINTER_IMPLEMENTATION_GUIDE.md) | Setup guide |
| [MAGIC_POINTER_DEPLOYMENT_GUIDE.md](./MAGIC_POINTER_DEPLOYMENT_GUIDE.md) | Deployment |
| [MAGIC_POINTER_DELIVERABLES_INDEX.md](./MAGIC_POINTER_DELIVERABLES_INDEX.md) | File index |

---

**Quick Reference v1.0** | Last Updated: 2024
