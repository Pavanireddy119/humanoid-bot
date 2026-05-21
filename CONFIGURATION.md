# Configuration Guide

## Customizing the Bot

This guide explains how to customize various aspects of the Humanoid Engagement Bot.

## 1. Website Customization

### Change Company Info

Edit `frontend/index.html`:

```html
<div class="logo">
    <h1>🏦 Your Company Name</h1>
</div>
```

### Add/Remove Services

Edit services section in `index.html`:

```html
<div class="service-card">
    <h3>🆕 Your Service</h3>
    <p>Description of your service</p>
</div>
```

### Update Pricing

Edit pricing section:

```html
<div class="pricing-card">
    <h3>Your Plan Name</h3>
    <p class="price">₹999<span>/month</span></p>
    <ul>
        <li>✓ Feature 1</li>
        <li>✓ Feature 2</li>
    </ul>
</div>
```

## 2. Bot Behavior Configuration

### Engagement Timing

File: `backend/agents/behavior_agent.py`

```python
class BehaviorMonitoringAgent:
    def __init__(self):
        # Show greeting after this many seconds
        self.inactivity_threshold = 40  # seconds
        
        # Exit intent detection sensitivity
        self.exit_intent_threshold = 5  # pixels from top
```

### Decision Logic

File: `backend/agents/decision_agent.py`

```python
class DecisionAgent:
    def __init__(self):
        # Minimum engagement score to trigger (0-100)
        self.engagement_threshold = 40
        
        # Max times bot will try to engage per session
        self.max_engagement_attempts = 3
```

### Conversation Length

File: `backend/agents/conversation_agent.py`

```python
class ConversationAgent:
    def __init__(self):
        # Store last N messages in history
        self.max_history_length = 10
```

## 3. Message Customization

### Greeting Messages

File: `backend/agents/decision_agent.py`

```python
templates = {
    EngagementStrategy.GREETING: "Hi! How can we help you today?",
    EngagementStrategy.HELP_OFFER: "Looks like you might need help. Want to chat?",
    EngagementStrategy.SPECIAL_OFFER: "Wait! Special discount just for you!",
    EngagementStrategy.PRODUCT_RECOMMENDATION: "I think you'd love our {product}",
    EngagementStrategy.DEMO_REQUEST: "Ready to see it in action?"
}
```

### Fallback Responses

File: `backend/agents/conversation_agent.py`

```python
def _generate_template_response(self, user_message: str, context=None) -> str:
    message_lower = user_message.lower()
    
    # Add your keywords and responses
    if any(kw in message_lower for kw in ["help", "support"]):
        return "I'm here to help! What do you need?"
```

## 4. Product Customization

### Add New Product

File: `backend/agents/recommendation_agent.py`

```python
self.products = {
    "your_product": {
        "name": "Product Name",
        "description": "Product description",
        "price": "₹999/month",
        "interest_rate": "10% p.a.",
        "features": [
            "Feature 1",
            "Feature 2",
            "Feature 3"
        ],
        "best_for": "Target audience"
    }
}
```

### Modify Product Recommendation Logic

```python
def get_recommendations(self, user_id: str, user_query: str, context=None):
    # Add your keyword matching logic
    if "loan" in user_query.lower():
        return [self.products["business_loan"], self.products["personal_loan"]]
```

## 5. Lead Form Customization

### Add Fields

File: `backend/agents/lead_agent.py`

```python
def build_lead_capture_form(self) -> Dict[str, Any]:
    return {
        "fields": [
            {
                "name": "new_field",
                "type": "text",  # text, email, tel, select, textarea
                "label": "Your Label",
                "placeholder": "Placeholder text",
                "required": True,
                "options": ["Option 1", "Option 2"]  # For select
            }
        ]
    }
```

### Update Frontend Form

File: `frontend/index.html`

```html
<div class="form-group">
    <label for="new_field">Your Label</label>
    <input type="text" id="new_field" name="new_field" required>
</div>
```

## 6. Styling Customization

### Change Colors

File: `frontend/style.css`

```css
:root {
    --primary-color: #4f46e5;      /* Main color */
    --secondary-color: #10b981;    /* Accent color */
    --danger-color: #ef4444;       /* Warning color */
    --warning-color: #f59e0b;      /* Offer color */
    --dark: #1f2937;               /* Text color */
    --light: #f9fafb;              /* Background color */
}
```

### Change Fonts

```css
body {
    font-family: 'Your Font Name', sans-serif;
}
```

### Modify Chat Widget Size

```css
.chat-window {
    width: 380px;      /* Change width */
    height: 500px;     /* Change height */
}

.chat-button {
    width: 60px;       /* Change button size */
    height: 60px;
}
```

## 7. API Endpoints Customization

### Add New Endpoint

File: `backend/main.py`

```python
@app.post("/custom-endpoint", tags=["Custom"])
async def custom_endpoint(data: YourModel):
    """Your custom endpoint"""
    result = process_data(data)
    return result
```

## 8. LLM Customization

### Change OpenAI Model

File: `backend/agents/conversation_agent.py`

```python
response = self.client.chat.completions.create(
    model="gpt-4",  # Change to gpt-4, gpt-3.5-turbo, etc.
    messages=messages,
    temperature=0.7,  # Adjust creativity (0-1)
    max_tokens=150   # Adjust response length
)
```

### Change System Prompt

```python
system_prompt = """You are a helpful customer service bot for [YOUR COMPANY].
Your responsibilities:
- Assist customers
- Answer questions
- Provide recommendations

Keep responses brief and professional."""
```

## 9. Database Customization

### Add New Table

File: `backend/database.py`

```python
class NewTable(Base):
    __tablename__ = "new_table"
    
    id = Column(Integer, primary_key=True)
    field1 = Column(String)
    field2 = Column(Integer)
    timestamp = Column(DateTime, default=datetime.utcnow)
```

## 10. Frontend Behavior

### Change Inactivity Check Interval

File: `frontend/script.js`

```javascript
setInterval(() => {
    // Check every 1 second (1000ms)
    if (timeSinceLastActivity >= 40) {
        checkInactivityAndEngage();
    }
}, 1000);  // Change this value
```

### Change Exit Intent Sensitivity

```javascript
if (e.clientY <= 5) {  // 5 pixels from top
    detectExitIntent(e.clientY);
}
```

## 11. Tracking Events

### Add Custom Events

File: `frontend/script.js`

```javascript
// Track custom event
async function trackCustomEvent(eventName, data) {
    await makeApiCall(
        `/track-behavior`,
        'POST',
        {
            user_id: USER_ID,
            event_type: eventName,
            data: data
        }
    );
}

// Use it
document.addEventListener('customevent', () => {
    trackCustomEvent('custom_event', {key: 'value'});
});
```

## 12. Admin Customization

### Add Admin Routes

File: `backend/main.py`

```python
@app.get("/admin/custom-report")
async def custom_report(db = Depends(get_db)):
    """Generate custom report"""
    # Your logic here
    return report_data
```

## 13. Email Notifications (Optional)

### Setup Email Notifications

```bash
pip install python-dotenv smtplib
```

File: `backend/agents/notification_agent.py` (create new)

```python
import smtplib
from email.mime.text import MIMEText

def send_lead_notification(lead_email, lead_name):
    """Send notification about new lead"""
    msg = MIMEText(f"New lead from {lead_name}")
    msg['Subject'] = "New Lead Alert"
    msg['From'] = "noreply@yourdomain.com"
    msg['To'] = "admin@yourdomain.com"
    
    with smtplib.SMTP('smtp.gmail.com', 587) as server:
        server.starttls()
        server.login(os.getenv('SMTP_USER'), os.getenv('SMTP_PASSWORD'))
        server.send_message(msg)
```

## 14. Analytics Tracking (Optional)

### Track Custom Metrics

File: `backend/agents/analytics_agent.py` (create new)

```python
class AnalyticsAgent:
    def track_conversion(self, user_id: str, conversion_type: str):
        """Track conversion event"""
        # Log to database or external service
        pass
```

## 15. Environment-Specific Configuration

### Development Setup

`.env.development`:
```
OPENAI_API_KEY=sk-dev-key
DEBUG=True
DATABASE_URL=sqlite:///./database.dev.db
ALLOWED_ORIGINS=http://localhost:3000
```

### Production Setup

`.env.production`:
```
OPENAI_API_KEY=sk-prod-key
DEBUG=False
DATABASE_URL=sqlite:///./database.prod.db
ALLOWED_ORIGINS=https://yourdomain.com
```

## Configuration Checklist

- [ ] Updated company name
- [ ] Customized services/products
- [ ] Set pricing information
- [ ] Modified bot messages
- [ ] Configured engagement timing
- [ ] Set OpenAI API key
- [ ] Customized colors/styling
- [ ] Added custom fields to lead form
- [ ] Tested all functionality
- [ ] Set up email notifications (optional)
- [ ] Configured analytics (optional)

## Common Customizations

| Need | File | Setting |
|------|------|---------|
| Change bot name | `index.html` | Header |
| Faster engagement | `behavior_agent.py` | `inactivity_threshold` |
| Different colors | `style.css` | `:root` section |
| Custom messages | `decision_agent.py` | `templates` dict |
| New products | `recommendation_agent.py` | `self.products` |
| Lead form fields | `lead_agent.py` | `build_lead_capture_form()` |
| Chat timing | `script.js` | `setInterval` value |

---

**Customize to match your brand and business needs!**
