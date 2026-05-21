# Deployment Guide

## Deployment Options

This guide covers deploying the Humanoid Engagement Bot to various platforms.

## 1. Render Deployment

### Prerequisites
- Render account (render.com)
- GitHub repository with the code

### Steps

1. **Create New Web Service**
   - Go to render.com
   - Click "New +" → "Web Service"
   - Connect GitHub repository

2. **Configure Service**
   - Name: `humanoid-bot-backend`
   - Runtime: `Python 3.11`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT`

3. **Environment Variables**
   - Go to Environment
   - Add variables:
     ```
     OPENAI_API_KEY=sk-your-key
     DATABASE_URL=sqlite:///./database.db
     ```

4. **Deploy Frontend**
   - Create another service for frontend
   - Use "Static Site"
   - Build command: (leave empty)
   - Publish directory: `frontend`

5. **Update Frontend API URL**
   - In `script.js`:
   ```javascript
   const API_BASE_URL = 'https://your-render-url.onrender.com';
   ```

### Deploy Button (Optional)

Add to README:
```markdown
[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=your-repo-url)
```

## 2. Railway Deployment

### Prerequisites
- Railway account (railway.app)
- GitHub repository

### Steps

1. **Create Project**
   - Go to railway.app
   - Click "Create Project"
   - Select "Deploy from GitHub"

2. **Configure**
   - Choose your repository
   - Railway auto-detects Python/FastAPI

3. **Set Environment Variables**
   ```
   OPENAI_API_KEY=sk-your-key
   DATABASE_URL=sqlite:///./database.db
   PORT=8000
   ```

4. **Add Domain**
   - Go to project settings
   - Add custom domain or use Railway domain
   - Get the URL

5. **Deploy Frontend**
   - Create new service
   - Select "GitHub"
   - Choose frontend folder
   - Set public directory to `/frontend`

## 3. HuggingFace Spaces

### Prerequisites
- HuggingFace account
- GitHub repo

### Steps

1. **Create New Space**
   - Go to huggingface.co/spaces
   - Click "Create new Space"
   - Name: `humanoid-engagement-bot`
   - License: MIT
   - Hardware: CPU Basic

2. **Upload Files**
   - Create files in Space:
     - `app.py` (main FastAPI app)
     - `requirements.txt`
     - Create folder `agents/` with agent files

3. **Create app.py**
   ```python
   import os
   from fastapi import FastAPI
   from fastapi.staticfiles import StaticFiles
   
   # Import your FastAPI app
   from main import app
   
   # HuggingFace requires this
   if __name__ == "__main__":
       import uvicorn
       uvicorn.run(app, host="0.0.0.0", port=7860)
   ```

4. **Push to Space**
   ```bash
   git clone https://huggingface.co/spaces/your-username/humanoid-engagement-bot
   cd humanoid-engagement-bot
   
   # Copy files
   cp -r ../backend/* .
   
   git add .
   git commit -m "Deploy bot"
   git push
   ```

## 4. AWS EC2 Deployment

### Prerequisites
- AWS account
- EC2 instance (Ubuntu 20.04)
- SSH access

### Steps

1. **Connect to Instance**
   ```bash
   ssh -i "your-key.pem" ubuntu@your-ec2-ip
   ```

2. **Install Dependencies**
   ```bash
   sudo apt update
   sudo apt install python3-pip python3-venv nginx
   ```

3. **Clone Repository**
   ```bash
   cd /home/ubuntu
   git clone https://github.com/your-repo.git
   cd bank_project/backend
   ```

4. **Setup Virtual Environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

5. **Setup Gunicorn**
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:8000 main:app
   ```

6. **Configure Nginx** (reverse proxy)
   ```bash
   sudo nano /etc/nginx/sites-available/default
   ```
   
   Add:
   ```nginx
   server {
       listen 80;
       server_name your-domain.com;
       
       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }
   }
   ```

7. **Enable SSL with Let's Encrypt**
   ```bash
   sudo apt install certbot python3-certbot-nginx
   sudo certbot --nginx -d your-domain.com
   ```

8. **Setup Systemd Service**
   ```bash
   sudo nano /etc/systemd/system/bot.service
   ```
   
   Add:
   ```ini
   [Unit]
   Description=Humanoid Engagement Bot
   After=network.target
   
   [Service]
   User=ubuntu
   WorkingDirectory=/home/ubuntu/bank_project/backend
   Environment="PATH=/home/ubuntu/bank_project/backend/venv/bin"
   ExecStart=/home/ubuntu/bank_project/backend/venv/bin/gunicorn -w 4 -b 0.0.0.0:8000 main:app
   Restart=always
   
   [Install]
   WantedBy=multi-user.target
   ```

9. **Start Service**
   ```bash
   sudo systemctl enable bot
   sudo systemctl start bot
   ```

## 5. Docker Deployment

### Create Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV DATABASE_URL=sqlite:///./database.db

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Create docker-compose.yml

```yaml
version: '3.8'

services:
  bot:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      DATABASE_URL: sqlite:///./database.db
    volumes:
      - ./backend:/app
    
  frontend:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./frontend:/usr/share/nginx/html
```

### Deploy with Docker

```bash
docker-compose up -d
```

## 6. Vercel Deployment (Frontend Only)

### Prerequisites
- Vercel account
- GitHub repo

### Steps

1. **Import Project**
   - Go to vercel.com
   - Click "Import Project"
   - Select GitHub repo

2. **Configure**
   - Root Directory: `frontend`
   - Build Command: (leave empty)
   - Output Directory: `frontend`

3. **Deploy**
   - Click Deploy
   - Get Vercel URL

4. **Update Backend URL**
   - In `frontend/script.js`:
   ```javascript
   const API_BASE_URL = 'https://your-render-backend.onrender.com';
   ```

## 7. Netlify Deployment (Frontend Only)

### Steps

1. **Connect Repository**
   - Go to netlify.com
   - Click "New site from Git"
   - Connect GitHub

2. **Configure**
   - Base directory: `frontend`
   - Build command: (leave empty)
   - Publish directory: `frontend`

3. **Deploy**
   - Netlify auto-deploys on push
   - Get Netlify URL

## Post-Deployment Checklist

- [ ] API is accessible
- [ ] Database is connected
- [ ] Environment variables are set
- [ ] Frontend can reach backend
- [ ] Chat functionality works
- [ ] Leads are being saved
- [ ] SSL certificate is valid
- [ ] CORS is configured
- [ ] Rate limiting is enabled
- [ ] Monitoring is setup

## Production Best Practices

### 1. Security
```python
# In main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-domain.com"],  # Restrict to your domain
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
```

### 2. Database Backup
```bash
# Daily backup
0 2 * * * cp /app/database.db /backups/database-$(date +\%Y\%m\%d).db
```

### 3. Monitoring
```python
# Add logging
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### 4. Rate Limiting
```bash
pip install slowapi
```

### 5. Performance
- Enable caching for recommendations
- Use connection pooling for database
- Minify frontend files
- Use CDN for static assets

## Troubleshooting

### Issue: Database permission error
**Solution**: Ensure `/app` directory is writable by the application user

### Issue: Port already in use
**Solution**: Change port or kill process using the port

### Issue: CORS errors
**Solution**: Check CORS configuration in `main.py`

### Issue: OpenAI API timeouts
**Solution**: Increase timeout in `conversation_agent.py`

## Performance Optimization

### Frontend
```javascript
// Lazy load chat widget
window.addEventListener('load', () => {
    loadChatWidget();
});
```

### Backend
```python
# Add response caching
from fastapi_cache2 import FastAPICache2
from fastapi_cache2.backends.redis import RedisBackend

cache = RedisBackend(redis_client)
```

## Cost Estimation

| Platform | Cost | Notes |
|----------|------|-------|
| Render | $7-28/month | Free tier available |
| Railway | $5+/month | Pay-as-you-go |
| AWS | $10-50+/month | Variable |
| HuggingFace | Free | Limited resources |
| Vercel | Free | Frontend only |
| Netlify | Free | Frontend only |

---

**Choose the platform that best fits your needs!**
