# Magic Pointer - Production Deployment Guide

## 🚀 Deployment Overview

This guide covers deploying the Magic Pointer AI Banking Assistant to production.

## Pre-Deployment Checklist

### Backend Preparation

- [ ] Update `main.py` with Magic Pointer routes
- [ ] Add new dependencies to `requirements.txt`
- [ ] Create `.env` file with production settings
- [ ] Run database migrations
- [ ] Initialize ChromaDB with banking documents
- [ ] Test all API endpoints
- [ ] Setup logging and monitoring
- [ ] Configure rate limiting
- [ ] Setup error tracking (Sentry)

### Frontend Preparation

- [ ] Copy all React components to `/frontend/components/`
- [ ] Copy all CSS files to `/frontend/styles/`
- [ ] Update `App.jsx` with MagicPointerProvider
- [ ] Mark all pages with `data-page` attributes
- [ ] Add `data-product` attributes to product elements
- [ ] Test responsive design on mobile
- [ ] Optimize images and assets
- [ ] Setup build pipeline
- [ ] Configure API base URL for production

### Infrastructure

- [ ] Setup PostgreSQL database (production)
- [ ] Configure Redis for caching
- [ ] Setup Docker/Kubernetes
- [ ] Configure load balancer
- [ ] Setup SSL/TLS certificates
- [ ] Configure CDN for static assets
- [ ] Setup backup strategy
- [ ] Configure monitoring tools
- [ ] Setup log aggregation

## Environment Configuration

### Backend .env File

```bash
# Database
DATABASE_URL=postgresql://user:password@db-host:5432/nexgen_bank
SQLITE_DB_PATH=/data/magic_pointer.db  # Alternative if using SQLite

# API Keys
OPENAI_API_KEY=sk-xxx...
OPENROUTER_API_KEY=sk-or-xxx...

# Application Settings
ENVIRONMENT=production
LOG_LEVEL=INFO
DEBUG=false

# Frontend
FRONTEND_URL=https://nexgen-bank.com

# Security
SECRET_KEY=your-secret-key-here-change-this
CORS_ORIGINS=["https://nexgen-bank.com", "https://www.nexgen-bank.com"]

# Rate Limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS=1000
RATE_LIMIT_PERIOD=3600

# Features
MAGIC_POINTER_ENABLED=true
RAG_ENABLED=true
CHAT_ENABLED=true
SUGGESTIONS_ENABLED=true

# Monitoring
SENTRY_DSN=https://xxx@sentry.io/xxx
PROMETHEUS_ENABLED=true

# Email (for notifications)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
```

## Docker Deployment

### Dockerfile

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### docker-compose.yml

```yaml
version: '3.8'

services:
  db:
    image: postgres:15
    container_name: nexgen-db
    environment:
      POSTGRES_DB: nexgen_bank
      POSTGRES_USER: nexgen_user
      POSTGRES_PASSWORD: secure_password_here
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U nexgen_user"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7
    container_name: nexgen-cache
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  backend:
    build: .
    container_name: nexgen-backend
    environment:
      DATABASE_URL: postgresql://nexgen_user:secure_password_here@db:5432/nexgen_bank
      REDIS_URL: redis://redis:6379/0
      ENVIRONMENT: production
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy
    volumes:
      - ./backend:/app/backend
      - ./documents:/app/documents
    restart: unless-stopped

  frontend:
    image: node:18
    container_name: nexgen-frontend
    working_dir: /app
    volumes:
      - ./frontend:/app
    ports:
      - "3000:3000"
    environment:
      REACT_APP_API_URL: http://backend:8000
    command: npm start
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
```

### Build and Run

```bash
# Build Docker images
docker-compose build

# Start services
docker-compose up -d

# Check logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Stop services
docker-compose down

# Restart database
docker-compose down db
docker-compose up -d db
```

## Kubernetes Deployment

### backend-deployment.yaml

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: nexgen-backend
  namespace: production
spec:
  replicas: 3
  selector:
    matchLabels:
      app: nexgen-backend
  template:
    metadata:
      labels:
        app: nexgen-backend
    spec:
      containers:
      - name: backend
        image: nexgen/backend:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-credentials
              key: url
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: api-keys
              key: openai
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /api/health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /api/health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: nexgen-backend-service
  namespace: production
spec:
  selector:
    app: nexgen-backend
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
```

### Deploy to Kubernetes

```bash
# Create namespace
kubectl create namespace production

# Create secrets
kubectl create secret generic db-credentials \
  --from-literal=url=postgresql://user:password@db:5432/nexgen \
  -n production

kubectl create secret generic api-keys \
  --from-literal=openai=sk-xxx... \
  -n production

# Deploy
kubectl apply -f backend-deployment.yaml

# Check status
kubectl get deployments -n production
kubectl get pods -n production
kubectl logs -f deployment/nexgen-backend -n production

# Scale replicas
kubectl scale deployment nexgen-backend --replicas=5 -n production
```

## AWS Deployment (ECS/Fargate)

### task-definition.json

```json
{
  "family": "nexgen-backend",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "containerDefinitions": [
    {
      "name": "backend",
      "image": "123456789.dkr.ecr.us-east-1.amazonaws.com/nexgen:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "ENVIRONMENT",
          "value": "production"
        }
      ],
      "secrets": [
        {
          "name": "DATABASE_URL",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:123456789:secret:db-url"
        },
        {
          "name": "OPENAI_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:123456789:secret:openai-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/nexgen-backend",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

### Deploy Command

```bash
# Register task definition
aws ecs register-task-definition --cli-input-json file://task-definition.json

# Create service
aws ecs create-service \
  --cluster nexgen-prod \
  --service-name nexgen-backend \
  --task-definition nexgen-backend:1 \
  --desired-count 3 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx]}"

# Monitor
aws ecs describe-services --cluster nexgen-prod --services nexgen-backend
```

## Database Migration

### From SQLite to PostgreSQL

```bash
# 1. Export SQLite data
sqlite3 magic_pointer.db .dump > backup.sql

# 2. Create PostgreSQL database
psql -U postgres
CREATE DATABASE nexgen_bank;
CREATE USER nexgen_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE nexgen_bank TO nexgen_user;

# 3. Create tables in PostgreSQL
psql -U nexgen_user -d nexgen_bank -f schema.sql

# 4. Migrate data (manual process recommended)
# Write Python script to:
# - Read from SQLite
# - Transform data if needed
# - Write to PostgreSQL

# 5. Verify data integrity
psql -U nexgen_user -d nexgen_bank
SELECT COUNT(*) FROM users;
SELECT COUNT(*) FROM activity_logs;
SELECT COUNT(*) FROM suggestions;
```

## SSL/TLS Configuration

### Nginx Configuration with Let's Encrypt

```nginx
server {
    listen 80;
    server_name nexgen-bank.com;
    
    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name nexgen-bank.com;
    
    # SSL Certificates
    ssl_certificate /etc/letsencrypt/live/nexgen-bank.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/nexgen-bank.com/privkey.pem;
    
    # SSL Configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    
    # Security Headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    # Backend API
    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
    }
    
    # WebSocket Support
    location /ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

### Obtain SSL Certificate

```bash
# Install Certbot
sudo apt-get install certbot python3-certbot-nginx

# Obtain certificate
sudo certbot certonly --nginx -d nexgen-bank.com -d www.nexgen-bank.com

# Auto-renewal
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

## Monitoring & Analytics

### Prometheus Metrics

```python
# Add to main.py
from prometheus_client import Counter, Histogram, Gauge
import time

# Metrics
api_requests = Counter('api_requests_total', 'Total API requests', ['method', 'endpoint'])
api_latency = Histogram('api_latency_seconds', 'API request latency')
active_users = Gauge('active_users', 'Number of active users')
suggestions_shown = Counter('suggestions_shown', 'Suggestions shown')
suggestions_clicked = Counter('suggestions_clicked', 'Suggestions clicked')

@app.middleware("http")
async def add_metrics(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    
    api_requests.labels(method=request.method, endpoint=request.url.path).inc()
    api_latency.observe(duration)
    
    return response
```

### Setup Grafana Dashboard

1. Connect Prometheus data source
2. Create dashboards for:
   - API response times
   - Request rates
   - Error rates
   - Active users
   - Suggestion metrics
   - Chat metrics

## Log Aggregation

### ELK Stack Setup

```yaml
# docker-compose addition
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.0.0
    environment:
      - discovery.type=single-node
    volumes:
      - elasticsearch_data:/usr/share/elasticsearch/data
    ports:
      - "9200:9200"

  kibana:
    image: docker.elastic.co/kibana/kibana:8.0.0
    ports:
      - "5601:5601"
    depends_on:
      - elasticsearch

  logstash:
    image: docker.elastic.co/logstash/logstash:8.0.0
    volumes:
      - ./logstash.conf:/usr/share/logstash/pipeline/logstash.conf
    ports:
      - "5000:5000"
    depends_on:
      - elasticsearch
```

## Health Checks & Alerts

### Health Check Endpoint

```python
@app.get("/api/health")
async def health_check(db: Session = Depends(get_db)):
    try:
        # Check database
        db.execute(text("SELECT 1"))
        
        # Check ChromaDB
        collection_count = len(rag_engine.client.list_collections())
        
        return {
            "status": "healthy",
            "database": "connected",
            "rag_engine": "ready",
            "timestamp": datetime.utcnow().isoformat(),
            "collections": collection_count
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }, 503
```

### Alert Rules (Prometheus)

```yaml
groups:
  - name: nexgen_alerts
    rules:
      - alert: HighAPILatency
        expr: api_latency_seconds > 2
        for: 5m
        
      - alert: HighErrorRate
        expr: rate(api_errors_total[5m]) > 0.05
        for: 5m
        
      - alert: DatabaseConnectionLoss
        expr: database_connections == 0
        for: 1m
        
      - alert: LowSuggestionCTR
        expr: suggestions_clicked / suggestions_shown < 0.1
        for: 1h
```

## Backup Strategy

### Daily Backups

```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/backups/nexgen"
DATE=$(date +%Y%m%d_%H%M%S)

# Backup PostgreSQL
pg_dump -U nexgen_user -d nexgen_bank | \
  gzip > $BACKUP_DIR/db_$DATE.sql.gz

# Backup ChromaDB
tar -czf $BACKUP_DIR/chromadb_$DATE.tar.gz \
  backend/chroma_store/

# Backup documents
tar -czf $BACKUP_DIR/documents_$DATE.tar.gz \
  backend/documents/

# Upload to S3
aws s3 cp $BACKUP_DIR/db_$DATE.sql.gz s3://nexgen-backups/
aws s3 cp $BACKUP_DIR/chromadb_$DATE.tar.gz s3://nexgen-backups/

# Keep only last 30 days
find $BACKUP_DIR -mtime +30 -delete
```

Schedule with crontab:
```bash
0 2 * * * /path/to/backup.sh
```

## Performance Optimization

### Caching Strategy

```python
from functools import lru_cache
import redis

cache = redis.Redis(host='localhost', port=6379, db=0)

# Cache user profiles (1 hour)
@app.get("/api/user-profile/{user_id}")
async def get_user_profile(user_id: str):
    cached = cache.get(f"profile:{user_id}")
    if cached:
        return json.loads(cached)
    
    profile = BehaviorTracker.get_user_profile(db, user_id)
    cache.setex(f"profile:{user_id}", 3600, json.dumps(profile.dict()))
    return profile
```

### Database Indexing

```python
# Add to models
class ActivityLog(Base):
    __tablename__ = "activity_logs"
    
    # ... existing columns ...
    
    __table_args__ = (
        Index('idx_user_timestamp', 'user_id', 'timestamp'),
        Index('idx_session_event', 'session_id', 'event_type'),
        Index('idx_page_product', 'page', 'product_type'),
    )
```

## Rollback Procedure

If issues arise:

```bash
# 1. Identify current version
git log --oneline | head -1

# 2. Rollback deployment
kubectl rollout undo deployment/nexgen-backend

# 3. Restore database from backup
psql -U nexgen_user -d nexgen_bank < backup.sql

# 4. Verify services are healthy
kubectl get pods
curl https://nexgen-bank.com/api/health

# 5. If manual fix needed, update and redeploy
git revert <commit-hash>
docker build -t nexgen/backend:latest .
docker push nexgen/backend:latest
kubectl rollout restart deployment/nexgen-backend
```

## Post-Deployment Verification

- [ ] API endpoints respond correctly
- [ ] Database queries execute without errors
- [ ] Suggestions trigger on expected behaviors
- [ ] Chat retrieves documents correctly
- [ ] Frontend loads without CORS errors
- [ ] SSL/TLS working (check certificate)
- [ ] Monitoring dashboards show data
- [ ] Logs are being collected
- [ ] Backups are running
- [ ] Load test completed successfully

## Support & Troubleshooting

For deployment issues:
1. Check application logs: `kubectl logs -f pod/name`
2. Check database connectivity: `psql -U user -d database`
3. Check API health: `curl https://nexgen-bank.com/api/health`
4. Monitor resource usage: `kubectl top pods`
5. Check Prometheus alerts
6. Review Grafana dashboards
