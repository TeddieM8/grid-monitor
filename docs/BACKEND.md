# Backend Setup Guide - Grid Monitor

Complete guide to setting up the Python backend: MQTT broker, database, FastAPI server, and digital twin engine.

---

## Overview

The Grid Monitor backend consists of:

- **Mosquitto** — MQTT message broker (sensor data pipeline)
- **PostgreSQL or SQLite** — Time-series data storage
- **Collector** — subscribes to MQTT, validates, writes to database
- **FastAPI** — REST API for querying readings, alerts, forecasts
- **Dashboard** — Flask web server serving SCADA UI
- **Digital Twin Engine** — compares expected vs actual performance
- **Forecasting** — energy predictions (persistence, linear regression, XGBoost, LSTM)
- **Fault Detection** — rule-based and statistical anomaly detection

All can run on a **Raspberry Pi 4** or your local machine.

---

## Prerequisites

### Hardware
- **Raspberry Pi 4 (4GB RAM)** OR a Linux/macOS laptop
- **SD card 32GB** (if using Pi)
- **Ethernet or WiFi** connection to same network as ESP32 sensors

### Software
- **Python 3.9+**
- **pip** (Python package manager)
- **PostgreSQL 12+** OR SQLite (no install needed for SQLite)
- **Mosquitto MQTT broker**
- **Git** (optional, for version control)

---

## Installation

### Step 1: Install System Dependencies

#### Linux (Debian/Ubuntu/Raspberry Pi OS)

```bash
sudo apt update
sudo apt install -y python3-pip python3-venv mosquitto mosquitto-clients postgresql
```

#### macOS

```bash
brew install python mosquitto postgresql

# Start Mosquitto in the background
brew services start mosquitto
```

#### Windows

1. Download PostgreSQL: https://www.postgresql.org/download/windows/
2. Download Mosquitto: https://mosquitto.org/download/
3. Install Python from https://www.python.org/downloads/

---

### Step 2: Clone the Repository

```bash
git clone https://github.com/TeddieM8/grid-monitor.git
cd grid-monitor
```

---

### Step 3: Create a Python Virtual Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate          # Linux/macOS
# or
venv\Scripts\activate             # Windows
```

---

### Step 4: Install Python Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- `fastapi` — async web framework
- `uvicorn` — ASGI server
- `paho-mqtt` — MQTT client library
- `sqlalchemy` — database ORM
- `psycopg2-binary` — PostgreSQL adapter
- `pandas` — data manipulation
- `scikit-learn` — machine learning
- `xgboost` — gradient boosting (forecasting)
- `tensorflow` — deep learning (LSTM, optional)

---

### Step 5: Set Up the Database

#### Option A: SQLite (Recommended for Development)

SQLite requires **no setup** - it's file-based. The database is created automatically when the collector first runs.

```bash
# Database file will be created as: grid_monitor.db
```

#### Option B: PostgreSQL (Recommended for Production)

```bash
# Create a database user and database
sudo -u postgres psql << 'EOF'
CREATE USER grid_monitor WITH PASSWORD 'your_secure_password';
CREATE DATABASE grid_monitor OWNER grid_monitor;
GRANT ALL PRIVILEGES ON DATABASE grid_monitor TO grid_monitor;
EOF

# Initialize the schema
psql -U grid_monitor -d grid_monitor -f docs/schema.sql
```

See **Database Setup** section below for schema details.

---

### Step 6: Configure Environment Variables

Create a `.env` file in the project root:

```bash
cat > .env << 'EOF'
# Database
DATABASE_URL=sqlite:///grid_monitor.db
# Or for PostgreSQL:
# DATABASE_URL=postgresql://grid_monitor:your_password@localhost:5432/grid_monitor

# MQTT
MQTT_BROKER=localhost
MQTT_PORT=1883
MQTT_TOPIC=gridmon/site1/readings

# API
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=False

# Alert Thresholds
OVERCURRENT_A=5.0
OVERCURRENT_HOLD=3
UNDERVOLTAGE_V=10.8
OVERVOLTAGE_V=13.2
OVERTEMP_C=70.0

# Panel Parameters (Digital Twin)
PANEL_PMPP=10.0
PANEL_VMAX=18.0
PANEL_TEMP_COEFFICIENT=-0.004
EOF
```

---

## Running the System

### Start MQTT Broker

```bash
# Foreground (see logs)
mosquitto -c /etc/mosquitto/mosquitto.conf

# Or daemon mode
mosquitto -d
```

Verify it's running:
```bash
mosquitto_sub -h localhost -t "test" &
mosquitto_pub -h localhost -t "test" -m "hello"
# You should see "hello" in the subscriber
```

---

### Run the Collector

The **collector** subscribes to MQTT, validates data, and writes to the database.

```bash
python backend/collector.py
```

**Expected output:**
```
[2025-01-31 14:32:01] INFO: Collector starting
[2025-01-31 14:32:01] INFO: Connecting to MQTT broker at localhost:1883
[2025-01-31 14:32:01] INFO: Connected to MQTT
[2025-01-31 14:32:01] INFO: Subscribed to topic: gridmon/site1/readings
[2025-01-31 14:32:01] INFO: Database ready (SQLite: grid_monitor.db)
[2025-01-31 14:32:01] INFO: Listening for messages...
```

---

### Run the Simulator (Optional, for Testing)

If you don't have hardware yet, the **simulator** generates synthetic sensor data:

```bash
# In a new terminal
python backend/simulator.py
```

**Expected output:**
```
[2025-01-31 14:32:10] INFO: Simulator starting
[2025-01-31 14:32:10] INFO: Connecting to MQTT at localhost:1883
[2025-01-31 14:32:10] INFO: Publishing synthetic readings...
[2025-01-31 14:32:10] DEBUG: V=12.1V, I=1.2A, T=25.3°C
[2025-01-31 14:32:11] DEBUG: V=12.1V, I=1.2A, T=25.3°C
...
```

The collector will receive these and write them to the database.

---

### Run the FastAPI Backend

```bash
# In a new terminal
uvicorn backend.dashboard:app --host 0.0.0.0 --port 8000 --reload
```

Or use the Flask dashboard instead:
```bash
python backend/dashboard.py
```

**Expected output:**
```
[2025-01-31 14:32:20] INFO: Starting Flask server
[2025-01-31 14:32:20] INFO: Running on http://0.0.0.0:5000
```

---

### Open the Dashboard

Open your browser:
```
http://localhost:5000
```

or

```
http://192.168.1.100:8000  # Use your Pi's IP if remote
```

You should see:
- Live voltage, current, temperature gauges (from simulator or real sensors)
- 2-hour rolling trend chart
- Alert log (if faults were triggered)
- Forecast chart (7-day prediction)
- System health metrics

---

## All at Once: Docker Compose

If you have Docker installed, start everything with one command:

```bash
docker-compose up
```

This starts:
- Mosquitto MQTT broker
- PostgreSQL database
- FastAPI backend
- Simulator (for testing)

No manual setup needed. The compose file handles networking, volumes, and initialization.

---

## Database Setup

### Schema Overview

The database tracks:

- **readings** — timestamped sensor values (voltage, current, temperature)
- **alerts** — faults and protection events
- **forecasts** — energy predictions
- **devices** — sensor node metadata
- **maintenance** — scheduled service records

### Create Schema (PostgreSQL)

```sql
CREATE TABLE readings (
    id BIGSERIAL PRIMARY KEY,
    device_id VARCHAR(50),
    timestamp TIMESTAMP DEFAULT NOW(),
    voltage_v FLOAT,
    current_a FLOAT,
    temperature_c FLOAT,
    power_w FLOAT,
    energy_wh FLOAT,
    INDEX (timestamp),
    INDEX (device_id, timestamp)
);

CREATE TABLE alerts (
    id BIGSERIAL PRIMARY KEY,
    device_id VARCHAR(50),
    alert_type VARCHAR(50),  -- 'overcurrent', 'overvoltage', 'overtemp', etc.
    message TEXT,
    severity VARCHAR(20),    -- 'warning', 'critical'
    timestamp TIMESTAMP DEFAULT NOW(),
    resolved_at TIMESTAMP NULL,
    INDEX (timestamp),
    INDEX (device_id)
);

CREATE TABLE forecasts (
    id BIGSERIAL PRIMARY KEY,
    device_id VARCHAR(50),
    horizon_hours INT,  -- 1, 24, 168 (7 days)
    predicted_energy_wh FLOAT,
    model VARCHAR(50),  -- 'persistence', 'linear', 'xgboost', 'lstm'
    confidence FLOAT,
    created_at TIMESTAMP DEFAULT NOW(),
    INDEX (device_id, horizon_hours)
);
```

### Index Strategy

Add indexes for fast time-series queries:

```sql
CREATE INDEX idx_readings_timestamp ON readings (timestamp DESC);
CREATE INDEX idx_readings_device_timestamp ON readings (device_id, timestamp DESC);
CREATE INDEX idx_alerts_timestamp ON alerts (timestamp DESC);
```

---

## API Endpoints

### Health & Status
```
GET /health
GET /api/latest
```

### Historical Data
```
GET /api/readings?hours=2
GET /api/readings?device_id=esp32-001&start=2025-01-31&end=2025-02-01
GET /api/alerts?limit=20&severity=critical
```

### Digital Twin
```
GET /api/performance?hours=24
GET /api/efficiency_ratio
GET /api/capacity_factor
```

### Forecasting
```
GET /api/forecast/1h
GET /api/forecast/24h
GET /api/forecast/7d
```

### Configuration
```
GET /api/config
POST /api/config (admin only)
```

Full API documentation at `/docs` (Swagger UI) when the server is running.

---

## Collector Architecture

The **collector.py** is the heart of the pipeline:

```python
import paho.mqtt.client as mqtt
from database import Database
from fault_detection import detect_faults

class Collector:
    def __init__(self):
        self.db = Database()
        self.mqtt = mqtt.Client()
        self.mqtt.on_message = self.on_message
    
    def on_message(self, client, userdata, msg):
        # Parse incoming MQTT message
        reading = json.loads(msg.payload)
        
        # Validate data
        if not self.validate(reading):
            return
        
        # Write to database
        self.db.insert_reading(reading)
        
        # Check for faults
        faults = detect_faults(reading)
        if faults:
            self.db.insert_alert(faults)
            self.notify_dashboard(faults)
    
    def run(self):
        self.mqtt.connect("localhost", 1883)
        self.mqtt.subscribe("gridmon/site1/readings")
        self.mqtt.loop_forever()

if __name__ == "__main__":
    collector = Collector()
    collector.run()
```

---

## Digital Twin Engine

The **twin.py** module calculates expected vs actual performance:

```python
class SolarTwin:
    def __init__(self, panel_specs):
        self.pmpp = panel_specs['pmpp']  # Power at max power point
        self.voc = panel_specs['voc']     # Open circuit voltage
        self.isc = panel_specs['isc']     # Short circuit current
        self.temp_coeff = panel_specs['temp_coeff']  # %/°C
    
    def expected_power(self, irradiance_w_m2, temp_c):
        """Calculate expected output given irradiance and temperature."""
        # Reference conditions: 1000 W/m² at 25°C
        irradiance_ratio = irradiance_w_m2 / 1000.0
        
        # Temperature derating: efficiency drops ~0.4% per °C above 25°C
        temp_derating = 1.0 + self.temp_coeff * (temp_c - 25)
        
        return self.pmpp * irradiance_ratio * temp_derating
    
    def performance_ratio(self, actual_power, expected_power):
        """Ratio of actual to expected output (0-1)."""
        return actual_power / expected_power if expected_power > 0 else 0
```

---

## Forecasting Models

The **forecast.py** module implements multiple models:

```python
# 1. Persistence (baseline)
class PersistenceModel:
    def predict(self, history):
        return history[-1]  # Return last value

# 2. Linear Regression
from sklearn.linear_model import LinearRegression
model = LinearRegression()
model.fit(features, target)
forecast = model.predict(new_features)

# 3. XGBoost
from xgboost import XGBRegressor
model = XGBRegressor(n_estimators=100)
model.fit(X_train, y_train)
forecast = model.predict(X_test)

# 4. LSTM (Deep Learning)
from tensorflow.keras.models import Sequential
model = Sequential([
    LSTM(64, input_shape=(lookback, n_features)),
    Dense(1)
])
model.fit(X_train, y_train)
forecast = model.predict(X_test)
```

---

## Fault Detection

The **fault_detection.py** module detects anomalies:

```python
class FaultDetector:
    def detect_overcurrent(self, current_a, threshold=5.0):
        return current_a > threshold
    
    def detect_overvoltage(self, voltage_v, threshold=13.2):
        return voltage_v > threshold
    
    def detect_efficiency_drop(self, actual, expected):
        ratio = actual / expected if expected > 0 else 1
        return ratio < 0.85  # <85% of expected = fault
    
    def detect_anomaly_statistical(self, readings, window=20):
        """Detect outliers using z-score."""
        mean = statistics.mean(readings[-window:])
        stdev = statistics.stdev(readings[-window:])
        last_value = readings[-1]
        z_score = abs((last_value - mean) / stdev)
        return z_score > 3  # >3 sigma = anomaly
```

---

## Deployment on Raspberry Pi

### Systemd Service (Auto-Start on Boot)

Create `/etc/systemd/system/grid-monitor.service`:

```ini
[Unit]
Description=Grid Monitor Collector & Dashboard
After=network.target mosquitto.service

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/grid-monitor
ExecStart=/home/pi/grid-monitor/venv/bin/python backend/collector.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable grid-monitor
sudo systemctl start grid-monitor
sudo systemctl status grid-monitor
```

---

## Troubleshooting

| Problem | Cause | Solution |
|---------|-------|----------|
| `ModuleNotFoundError: paho` | MQTT library not installed | `pip install paho-mqtt` |
| `Connection refused (MQTT)` | Mosquitto not running | `mosquitto -d` or check `ps aux \| grep mosquitto` |
| `Database locked (SQLite)` | Multiple processes writing | Use PostgreSQL, or ensure only one collector runs |
| `Port 5000 already in use` | Another Flask app running | `lsof -i :5000` and kill the process |
| `CORS errors in dashboard` | Frontend/backend on different hosts | Add CORS headers in FastAPI (`from fastapi.middleware.cors import CORSMiddleware`) |
| `Forecasts all wrong` | Not enough training data | Collect 24+ hours of real data before training |
| `API response slow` | Missing database indexes | Create indexes on timestamp, device_id |

---

## Monitoring & Logging

### View Collector Logs

```bash
tail -f collector.log

# Or with grep for errors only
grep ERROR collector.log | tail -20
```

### Check MQTT Traffic

```bash
mosquitto_sub -v -h localhost -t '#'
# Shows all messages being published
```

### Monitor Database

```bash
# SQLite
sqlite3 grid_monitor.db "SELECT COUNT(*) FROM readings;"

# PostgreSQL
psql -U grid_monitor -d grid_monitor -c "SELECT COUNT(*) FROM readings;"
```

### Check API Health

```bash
curl http://localhost:5000/health
curl http://localhost:8000/docs  # Swagger UI
```

---

## Performance Tuning

### Database Optimization
- **Indexes:** Add indexes on (device_id, timestamp) for fast time-range queries
- **Partitioning:** For large datasets, partition readings table by date
- **Archival:** Move old data (>1 year) to separate cold storage

### API Optimization
- **Caching:** Cache `/api/latest` responses (10 sec)
- **Pagination:** Limit query results to 10K rows max
- **Compression:** Enable gzip compression in FastAPI

### MQTT Optimization
- **QoS levels:** Use QoS 1 for reliability without overhead
- **Topic hierarchy:** Keep topics short to reduce message size
- **Batching:** Send readings every 5 sec instead of every 1 sec if bandwidth is constrained

---

## Next Steps

1. **Verify data flow:** Check that readings appear in the database
2. **Test the API:** Open `/docs` and try endpoints
3. **Build the dashboard:** Customize the HTML/CSS to your brand
4. **Add forecasting:** Train ML models on 24+ hours of data
5. **Deploy to cloud:** Use Docker on AWS/DigitalOcean for 24/7 monitoring

---

## References

- **FastAPI:** https://fastapi.tiangolo.com/
- **MQTT Protocol:** http://mqtt.org/
- **PostgreSQL Docs:** https://www.postgresql.org/docs/
- **SQLAlchemy ORM:** https://www.sqlalchemy.org/
- **scikit-learn:** https://scikit-learn.org/
- **XGBoost:** https://xgboost.readthedocs.io/

---

**Built for Python 3.9+ with FastAPI, PostgreSQL/SQLite, and Mosquitto MQTT.**
