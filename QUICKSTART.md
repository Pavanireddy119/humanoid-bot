# Quick Start Guide

## Getting Started in 5 Minutes

### Step 1: Clone/Download Project
```bash
cd bank_project
```

### Step 2: Setup Backend

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate

# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Configure Environment (Optional)

Create `.env` file in backend directory:
```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key (optional):
```
OPENAI_API_KEY=sk-your-key-here
```

### Step 4: Start Backend Server

```bash
python main.py
```

Output should show:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### Step 5: Open Frontend

In another terminal, go to frontend directory:

```bash
cd frontend

# Option 1: Python
python -m http.server 8080

# Option 2: Live Server (if you have it)
# Just open index.html in browser
```

Then open your browser:
```
http://localhost:8080
```

### Step 6: Test the Bot

1. **Open the website** in your browser
2. **Move mouse to the top** - You should see an exit intent popup
3. **Wait for 40+ seconds** without moving mouse - You should get an inactivity greeting
4. **Click chat button** (💬) to open the chatbot
5. **Type a message** like "I need investment options"
6. **Bot should respond** with helpful information
7. **Fill the lead form** when it appears

## Testing APIs with cURL

### Health Check
```bash
curl http://localhost:8000/health
```

### Send Chat Message
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test_user_1",
    "message": "What are your investment plans?"
  }'
```

### Save Lead
```bash
curl -X POST http://localhost:8000/save-lead \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john@example.com",
    "name": "John Doe",
    "phone": "+91 98765 43210",
    "interest": "Investment Plans",
    "message": "Interested in high yield"
  }'
```

### Get All Leads
```bash
curl http://localhost:8000/leads
```

### Get Statistics
```bash
curl http://localhost:8000/admin/statistics
```

## Expected Behavior

### Scenario 1: Inactivity Engagement
1. User lands on page
2. Waits 40+ seconds without moving mouse
3. Bot automatically opens with greeting
4. User can start conversation

### Scenario 2: Exit Intent
1. User moves mouse to top of page
2. Special offer popup appears
3. User can either take offer or dismiss
4. Can still access chat

### Scenario 3: Lead Capture
1. User asks question in chat
2. After 2+ conversation rounds, lead form appears
3. User fills form and submits
4. Lead is saved to database

### Scenario 4: Recommendations
1. User types question about products
2. Bot analyzes intent
3. Recommends relevant products
4. Shows product details and features

## Customization Quick Tips

### Change Engagement Timing
File: `backend/agents/behavior_agent.py`
```python
self.inactivity_threshold = 40  # Change from 40 to desired seconds
```

### Change Bot Message
File: `backend/agents/decision_agent.py`
```python
templates = {
    EngagementStrategy.GREETING: "Your custom message here"
}
```

### Add New Products
File: `backend/agents/recommendation_agent.py`
```python
self.products = {
    "new_product": {
        "name": "Product Name",
        "description": "...",
        "price": "...",
    }
}
```

### Customize Website
File: `frontend/index.html`
- Change company name
- Add your services
- Update pricing

File: `frontend/style.css`
- Change colors in `:root` section
- Update fonts
- Modify layout

## Database

Database automatically created at: `backend/database.db`

View tables:
```bash
# Using SQLite CLI
sqlite3 backend/database.db

# Inside sqlite3:
.tables
SELECT * FROM leads;
SELECT * FROM conversations;
```

## Troubleshooting

### Issue: "Address already in use"
**Solution**: Change port in `main.py`:
```python
uvicorn.run(app, host="0.0.0.0", port=8001)  # Use 8001 instead
```

### Issue: "ModuleNotFoundError"
**Solution**: Make sure virtual environment is activated:
```bash
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate      # Windows
```

### Issue: API not responding
**Solution**: Check if backend is running:
```bash
curl http://localhost:8000/health
```

### Issue: OpenAI API Error
**Solution**: 
- Check API key is set correctly
- Verify account has credits
- Check rate limits
- Fallback to template responses (enabled by default)

## Production Deployment

### For Render:
```bash
# Create account on render.com
# Connect GitHub repository
# Environment variables: OPENAI_API_KEY
# Start command: pip install -r requirements.txt && python main.py
```

### For Railway:
```bash
# Create account on railway.app
# Connect repository
# Set OPENAI_API_KEY in variables
# Deploy
```

### For Local Server:
```bash
# Install supervisor or PM2
# Configure to run uvicorn
# Set up reverse proxy (nginx)
# Use HTTPS with Let's Encrypt
```

## Next Steps

1. ✅ Backend running
2. ✅ Frontend loaded
3. ✅ Chat working
4. ✅ Leads saving

Now:
- [ ] Add your company branding
- [ ] Add your products/services
- [ ] Set OpenAI API key
- [ ] Customize engagement messages
- [ ] Test all scenarios
- [ ] Deploy to production

## Support

For issues:
1. Check console errors (F12 in browser)
2. Check backend logs
3. Check database state
4. Review README.md

## Quick Reference

| Component | Purpose | Technology |
|-----------|---------|------------|
| Frontend | Website + Chat Widget | HTML, CSS, JS |
| Backend | API Server | FastAPI, Python |
| Database | Data Storage | SQLite |
| AI | Conversations | OpenAI GPT |
| Agents | Decision Logic | Python Classes |

## Key Files

| File | Purpose |
|------|---------|
| `main.py` | FastAPI app & endpoints |
| `langgraph_flow.py` | Workflow orchestration |
| `agents/*.py` | AI agent implementations |
| `index.html` | Website structure |
| `style.css` | Styling |
| `script.js` | Frontend logic |

---

**🎉 You're all set! Happy deploying!**
