# Deployment Guide - Grid Monitor

Production-ready deployment strategies for Raspberry Pi, Docker, and cloud platforms.

---

## Overview

This guide covers three deployment scenarios:

1. **Local/Raspberry Pi** - Systemd service, self-hosted
2. **Docker** - Containerized, portable, reproducible
3. **Cloud** - AWS, DigitalOcean, Heroku (future-proof)

---

## Deployment Option 1: Raspberry Pi with Systemd

### Prerequisites

- Raspberry Pi 4 (4GB RAM minimum)
- 32GB microSD card with Raspberry Pi OS
- SSH access to the Pi
- Grid Monitor code installed in `/home/pi/grid-monitor`

### Installation

#### 1. Install System Dependencies

```bash
sudo apt update
sudo apt install -y python3-pip python3-venv \
  mosquitto mosquitto-clients \
  postgresql postgresql-contrib
```

#### 2. Clone Repository

```bash
cd /home/pi
git clone https://github.com/TeddieM8/grid-monitor
cd grid-monitor
```

#### 3. Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

#### 4. Configure PostgreSQL

```bash
sudo -u postgres psql << 'EOF'
CREATE USER grid_monitor WITH PASSWORD 'secure_password_here';
CREATE DATABASE grid_monitor OWNER grid_monitor;
GRANT ALL PRIVILEGES ON DATABASE grid_monitor TO grid_monitor;
EOF
```

Update `.env`:
```bash
DATABASE_URL=postgresql://grid_monitor:secure_password_here@localhost:5432/grid_monitor
```

#### 5. Create Systemd Services

**File: `/etc/systemd/system/grid-monitor-collector.service`**

```ini
[Unit]
Description=Grid Monitor Collector
After=network.target mosquitto.service

[Service]
Type=simple
User=pi
Group=pi
WorkingDirectory=/home/pi/grid-monitor
Environment="PATH=/home/pi/grid-monitor/venv/bin"
ExecStart=/home/pi/grid-monitor/venv/bin/python backend/collector.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

**File: `/etc/systemd/system/grid-monitor-api.service`**

```ini
[Unit]
Description=Grid Monitor FastAPI
After=network.target

[Service]
Type=simple
User=pi
Group=pi
WorkingDirectory=/home/pi/grid-monitor
Environment="PATH=/home/pi/grid-monitor/venv/bin"
ExecStart=/home/pi/grid-monitor/venv/bin/uvicorn backend.dashboard:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

#### 6. Enable and Start Services

```bash
sudo systemctl daemon-reload
sudo systemctl enable mosquitto
sudo systemctl enable grid-monitor-collector
sudo systemctl enable grid-monitor-api
sudo systemctl start mosquitto
sudo systemctl start grid-monitor-collector
sudo systemctl start grid-monitor-api
```

#### 7. Verify Services

```bash
sudo systemctl status grid-monitor-collector
sudo systemctl status grid-monitor-api
sudo journalctl -u grid-monitor-collector -f  # View live logs
```

#### 8. Access the Dashboard

```
http://<pi-ip-address>:8000
```

Example: `http://192.168.1.50:8000`

---

## Deployment Option 2: Docker & Docker Compose

### Prerequisites

- Docker installed on your machine or server
- Docker Compose installed

### Installation

#### 1. Create Dockerfile

**File: `Dockerfile`**

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy app code
COPY backend/ backend/
COPY templates/ templates/

# Expose port
EXPOSE 8000

# Run the application
CMD ["uvicorn", "backend.dashboard:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### 2. Create docker-compose.yml

**File: `docker-compose.yml`**

```yaml
version: '3.8'

services:
  mosquitto:
    image: eclipse-mosquitto:latest
    container_name: grid-monitor-mosquitto
    ports:
      - "1883:1883"
      - "9001:9001"
    volumes:
      - ./mosquitto.conf:/mosquitto/config/mosquitto.conf
      - mosquitto_data:/mosquitto/data
    networks:
      - grid-network

  postgres:
    image: postgres:15-alpine
    container_name: grid-monitor-postgres
    environment:
      POSTGRES_USER: grid_monitor
      POSTGRES_PASSWORD: ${DB_PASSWORD:-secure_password}
      POSTGRES_DB: grid_monitor
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./docs/schema.sql:/docker-entrypoint-initdb.d/01-schema.sql
    networks:
      - grid-network
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U grid_monitor"]
      interval: 10s
      timeout: 5s
      retries: 5

  collector:
    build: .
    container_name: grid-monitor-collector
    environment:
      DATABASE_URL: postgresql://grid_monitor:${DB_PASSWORD:-secure_password}@postgres:5432/grid_monitor
      MQTT_BROKER: mosquitto
      MQTT_PORT: 1883
    depends_on:
      postgres:
        condition: service_healthy
      mosquitto:
        condition: service_started
    volumes:
      - ./backend:/app/backend
    command: python backend/collector.py
    networks:
      - grid-network
    restart: always

  simulator:
    build: .
    container_name: grid-monitor-simulator
    environment:
      MQTT_BROKER: mosquitto
      MQTT_PORT: 1883
    depends_on:
      mosquitto:
        condition: service_started
    volumes:
      - ./backend:/app/backend
    command: python backend/simulator.py
    networks:
      - grid-network
    restart: always

  api:
    build: .
    container_name: grid-monitor-api
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql://grid_monitor:${DB_PASSWORD:-secure_password}@postgres:5432/grid_monitor
      MQTT_BROKER: mosquitto
      MQTT_PORT: 1883
    depends_on:
      postgres:
        condition: service_healthy
    volumes:
      - ./backend:/app/backend
      - ./templates:/app/templates
    networks:
      - grid-network
    restart: always

  # Optional: Adminer for database management
  adminer:
    image: adminer
    container_name: grid-monitor-adminer
    ports:
      - "8080:8080"
    depends_on:
      - postgres
    networks:
      - grid-network

volumes:
  postgres_data:
  mosquitto_data:

networks:
  grid-network:
    driver: bridge
```

#### 3. Create .env File

```bash
cat > .env << 'EOF'
DB_PASSWORD=your_secure_postgres_password_here
MQTT_BROKER=mosquitto
DEBUG=False
EOF
```

#### 4. Create mosquitto.conf

**File: `mosquitto.conf`**

```
listener 1883
protocol mqtt

listener 9001
protocol websockets

allow_anonymous true
persistence true
persistence_location /mosquitto/data/
```

#### 5. Start All Services

```bash
docker-compose up -d
```

Check status:
```bash
docker-compose ps
docker-compose logs -f collector  # View collector logs
```

#### 6. Access Services

- **Dashboard:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **Database Admin:** http://localhost:8080 (adminer)
- **MQTT Broker:** localhost:1883

#### 7. Stop Services

```bash
docker-compose down
```

---

## Deployment Option 3: Cloud Platforms

### AWS EC2

#### 1. Launch an EC2 Instance

- **AMI:** Ubuntu 22.04 LTS
- **Instance type:** t3.medium (2 vCPU, 4GB RAM)
- **Storage:** 20GB gp3
- **Security group:** Allow inbound on ports 22 (SSH), 80 (HTTP), 443 (HTTPS), 8000 (API)

#### 2. SSH into the Instance

```bash
ssh -i your-key.pem ubuntu@your-instance-ip
```

#### 3. Install Docker

```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker ubuntu
```

#### 4. Clone and Deploy

```bash
git clone https://github.com/TeddieM8/grid-monitor
cd grid-monitor
docker-compose up -d
```

#### 5. Set Up Reverse Proxy (Nginx)

```bash
sudo apt install -y nginx
sudo systemctl start nginx
```

**File: `/etc/nginx/sites-available/grid-monitor`**

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable:
```bash
sudo ln -s /etc/nginx/sites-available/grid-monitor /etc/nginx/sites-enabled/
sudo systemctl reload nginx
```

#### 6. Set Up HTTPS with Let's Encrypt

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

---

### DigitalOcean App Platform

#### 1. Create app.yaml

**File: `app.yaml`**

```yaml
name: grid-monitor
services:
- name: api
  github:
    repo: yourusername/grid-monitor
    branch: main
  build_command: pip install -r requirements.txt
  run_command: uvicorn backend.dashboard:app --host 0.0.0.0 --port 8080
  http_port: 8080
  envs:
  - key: DATABASE_URL
    scope: RUN_AND_BUILD_TIME
    value: ${db.connection_string}
  - key: MQTT_BROKER
    value: mqtt
  health_check:
    http_path: /health

- name: collector
  github:
    repo: yourusername/grid-monitor
    branch: main
  build_command: pip install -r requirements.txt
  run_command: python backend/collector.py
  envs:
  - key: DATABASE_URL
    value: ${db.connection_string}
  - key: MQTT_BROKER
    value: mqtt

databases:
- name: grid_monitor
  engine: PG
  version: "15"
```

#### 2. Deploy

```bash
doctl apps create --spec app.yaml
```

---

## Monitoring & Maintenance

### Uptime Monitoring

Use **UptimeRobot** (free): https://uptimerobot.com

Add monitor for: `https://your-domain.com/health`

### Log Rotation

**File: `/etc/logrotate.d/grid-monitor`**

```
/home/pi/grid-monitor/logs/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    create 0640 pi pi
}
```

### Database Backups

```bash
# Daily PostgreSQL backup
0 2 * * * pg_dump -U grid_monitor grid_monitor | gzip > /backups/grid_monitor_$(date +\%Y\%m\%d).sql.gz
```

### Monitoring Disk Space

```bash
df -h /
```

Typical usage: ~2GB for PostgreSQL + 500MB for application

### Check Service Health

```bash
curl http://localhost:8000/health
# Expected: {"status": "ok"}
```

---

## Scaling

### Horizontal Scaling (Multiple Sensors)

Add new ESP32 nodes with unique MQTT topics:

```python
# ESP32 firmware config
MQTT_TOPIC = f"gridmon/site{SITE_ID}/readings"
```

The collector automatically subscribes to all `gridmon/+/readings` topics.

### Vertical Scaling (Better Hardware)

Upgrade Raspberry Pi to:
- **Pi 5** (8GB RAM) — handles 1000+ messages/sec
- **x86 server** — handles 10,000+ messages/sec

No code changes needed; just increase `uvicorn` workers:

```bash
uvicorn backend.dashboard:app --workers 4 --host 0.0.0.0 --port 8000
```

### Load Balancing

For multiple API instances, use Nginx upstream:

```nginx
upstream grid_api {
    server api1.local:8000;
    server api2.local:8000;
    server api3.local:8000;
}

server {
    location / {
        proxy_pass http://grid_api;
    }
}
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `port 8000 already in use` | `lsof -i :8000` and kill the process |
| `PostgreSQL won't start` | Check disk space: `df -h` |
| `MQTT broker not responding` | `mosquitto_pub -h localhost -t test -m hello` |
| `High CPU usage` | Check logs: `docker-compose logs collector` |
| `Database slow queries` | Add indexes: `docs/schema.sql` |
| `Memory leak` | Restart collector: `systemctl restart grid-monitor-collector` |

---

## Checklist Before Production

- [ ] Configure `.env` with secure passwords
- [ ] Set up database backups (daily)
- [ ] Enable HTTPS (Let's Encrypt)
- [ ] Configure firewall (block everything except 22, 80, 443)
- [ ] Set up monitoring (UptimeRobot, CloudWatch)
- [ ] Test failover (restart services, check recovery)
- [ ] Document runbook (how to restart, restore from backup, etc.)
- [ ] Set up alerting (email/Slack on errors)

---

## References

- **Docker Docs:** https://docs.docker.com/
- **Systemd:** https://www.freedesktop.org/software/systemd/man/
- **Nginx:** https://nginx.org/en/docs/
- **AWS EC2:** https://docs.aws.amazon.com/ec2/
- **DigitalOcean:** https://docs.digitalocean.com/

---

**Production-ready. Scalable. Maintainable.**
