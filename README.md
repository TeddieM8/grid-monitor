# Grid Monitor - Safe Low-Voltage Overcurrent Protection Relay

A complete cyber-physical system demonstrating real-time monitoring, fault detection, and protection logic in a safe, low-voltage DC environment. Built as a portfolio project for renewable energy and power systems engineering roles.

## Overview

**Grid Monitor** is a SCADA-style monitoring platform that connects a small physical solar installation or DC circuit to a digital twin engine, continuously comparing expected vs actual performance and raising alerts on faults. The system demonstrates:

- **Electrical Engineering:** sensor design, circuit protection, power calculations
- **Embedded Systems:** ESP32 firmware with local buffering and MQTT communication
- **IoT & Real-time Data:** sensor acquisition, WiFi streaming, time-series logging
- **Data Engineering:** ETL pipelines, time-series databases, query optimization
- **Backend Development:** FastAPI, PostgreSQL, authentication, RESTful APIs
- **Fault Detection:** rule-based and statistical anomaly detection
- **Machine Learning:** energy forecasting (optional: LSTM, XGBoost)
- **Digital Twins:** virtual power model vs measured reality comparison
- **Dashboard:** professional web UI with live charts and alerts

## Quick Start

### For Hardware Assembly

1. **Order components** from the [shopping list](docs/BOM.md) (~£70–120)
2. **Wire the sensor node** following the [hardware guide](docs/HARDWARE.md)
3. **Flash the firmware** to the ESP32 (see [Firmware Setup](docs/FIRMWARE.md))
4. **Run the backend** on a Raspberry Pi or local machine (see [Backend Setup](docs/BACKEND.md))
5. **Open the dashboard** at `http://localhost:5000`

### For Development (No Hardware)

```bash
# Clone the repo
git clone https://github.com/TeddieM8/grid-monitor
cd grid-monitor

# Install dependencies
pip install -r requirements.txt

# Run the simulator
python simulator.py

# In another terminal, start the collector
python collector.py

# In a third terminal, start the dashboard
python dashboard.py

# Open http://localhost:5000 in your browser
```

The **simulator** generates realistic voltage, current, and temperature readings with fault injection, so you can develop and test the entire system with no hardware.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Physical Layer                           │
├─────────────────────────────────────────────────────────────┤
│ Solar Panels / DC Circuit  →  INA219 + DS18B20 Sensors     │
│                               ↓                             │
│                          ESP32 Microcontroller              │
│                          (MQTT Publisher)                   │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                    Data Pipeline                            │
├─────────────────────────────────────────────────────────────┤
│ MQTT Broker (Mosquitto) → Collector → PostgreSQL / SQLite   │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                 Backend & Digital Twin                      │
├─────────────────────────────────────────────────────────────┤
│ FastAPI Server                                              │
│  ├─ REST API (/readings, /alerts, /forecast)               │
│  ├─ Digital Twin Engine (expected vs actual)                │
│  ├─ Fault Detection (rule-based + ML)                       │
│  └─ Forecasting (persistence, linear regression, LSTM)      │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                  Dashboard (React / HTML)                   │
├─────────────────────────────────────────────────────────────┤
│ Live gauges, charts, alerts, forecast, system health        │
└─────────────────────────────────────────────────────────────┘
```

## Project Structure

```
grid-monitor/
├── README.md                      # This file
├── HANDOFF.md                     # Project state & roadmap
├── requirements.txt               # Python dependencies
├── shopping_list.html             # Component shopping list
│
├── firmware/                      # ESP32 firmware (MicroPython or C++)
│   ├── main.py                    # Main firmware loop
│   ├── sensors.py                 # Sensor reading functions
│   ├── mqtt.py                    # MQTT communication
│   ├── rtc.py                     # RTC (DS3231) for accurate timestamps
│   └── sdcard.py                  # SD card local buffering
│
├── backend/                       # Python backend
│   ├── config.py                  # Shared configuration
│   ├── simulator.py               # Synthetic sensor data generator
│   ├── collector.py               # MQTT subscriber & DB writer
│   ├── dashboard.py               # Flask web server
│   ├── twin.py                    # Digital twin engine
│   ├── forecast.py                # Energy forecasting models
│   ├── fault_detection.py         # Anomaly & fault detection
│   └── database.py                # DB schema & helpers
│
├── templates/                     # Web UI
│   └── dashboard.html             # Dashboard (industrial SCADA style)
│
├── tests/                         # Unit tests
│   ├── test_twin.py               # Digital twin tests
│   ├── test_forecast.py           # Forecasting tests
│   └── test_fault_detection.py    # Fault detection tests
│
├── docker/                        # Docker deployment
│   ├── Dockerfile                 # Backend container
│   ├── docker-compose.yml         # Full stack (API, DB, MQTT)
│   └── mosquitto.conf             # MQTT broker config
│
├── docs/                          # Documentation
│   ├── HARDWARE.md                # Sensor node assembly guide
│   ├── FIRMWARE.md                # Firmware development & flashing
│   ├── DATABASE.md                # Schema, indexing, optimization
│   ├── API.md                     # REST API specification
│   ├── DIGITAL_TWIN.md            # Twin engine algorithms
│   ├── FORECASTING.md             # ML models & training
│   ├── DEPLOYMENT.md              # Docker, cloud, systemd
│   └── SHOPPING_LIST.md           # Components & suppliers
│
└── cad/                           # CAD models (Fusion, AutoCAD)
    ├── enclosure.f3d              # Sensor node housing (Fusion)
    ├── sld.dwg                    # Substation single-line diagram (AutoCAD)
    └── pcb/
        └── overcurrent_relay.kicad # Protection relay PCB design
```

## Key Features

### Real-Time Monitoring
- Continuous voltage, current, and temperature measurement
- 1-second sample rate with < 100ms latency
- Live dashboard with professional industrial aesthetic
- Historical data retention and time-series queries

### Fault Detection
- **Rule-based:** overcurrent sustained-time logic (inverse-time protection)
- **Statistical:** z-score anomaly detection on efficiency ratios
- **ML-based:** isolation forest or one-class SVM (optional)
- Automatic alert generation with email/SMS hooks (extensible)

### Digital Twin
- Calculates expected power output based on:
  - Panel specifications (Pmpp, Voc, Isc, temp coefficient)
  - Irradiance (lux → W/m²)
  - Temperature derating (efficiency loss ~0.4% per °C above STC)
  - String topology and inverter losses
- Compares against measured output
- Produces performance ratio, capacity factor, health scores

### Forecasting
- **Persistence model:** naïve baseline (repeats previous value)
- **Linear regression:** irradiance-to-power mapping
- **Random forest:** handles multiple features (temp, humidity, time-of-day)
- **XGBoost:** optimized gradient boosting (if installed)
- **LSTM:** optional deep learning for multi-step ahead forecasts
- 1-hour, 24-hour, 7-day horizons with error metrics

### Local Resilience
- SD card buffering when WiFi unavailable
- RTC (DS3231) ensures accurate timestamps even after power loss
- Automatic flush to backend on reconnection
- Message deduplication prevents double-counting

### Professional Dashboard
- **Dark SCADA theme** - industrial aesthetic (not web 2.0 bubble)
- **Live gauges:** voltage, current, temperature with colour-coded status
- **Trend charts:** rolling 2-hour history with zoom/pan
- **Alert panel:** time-ordered fault log with severity badges
- **Forecast view:** 7-day energy prediction vs actual
- **System health:** performance ratio, cumulative energy, uptime

---

## Firmware Setup (ESP32)

### Prerequisites
- USB cable for your ESP32 board
- Esptool or Arduino IDE
- MicroPython OR Arduino C++ (choose one)

### Status: Design Complete, Hardware Testing Pending

⚠️ **Important:** The firmware code in `firmware/` is fully designed, documented, and ready to flash to an ESP32. However, it has **NOT YET BEEN TESTED** with real hardware components (INA219 sensors, DS18B20 temperature probes, DS3231 RTC, or SD card modules).

**Current state:**
- ✓ Code written and documented
- ✓ MicroPython libraries identified
- ✓ Pin assignments finalized
- ⏳ Awaiting hardware assembly and real sensor testing

**Next steps (after prototype assembly):**
1. Flash firmware to ESP32
2. Test against actual INA219 and DS18B20 modules
3. Debug sensor readings and MQTT publishing
4. Validate local buffering with SD card
5. Optimize based on real-world performance

### MicroPython (Recommended for Learning)

```bash
# Download MicroPython firmware for ESP32-WROOM-32
# https://micropython.org/download/esp32/

# Flash the firmware (using esptool)
esptool.py --chip esp32 --port /dev/ttyUSB0 write_flash -z 0x1000 esp32-20250131-v1.24.bin

# Copy firmware files to the ESP32 (using ampy)
ampy --port /dev/ttyUSB0 put firmware/main.py
ampy --port /dev/ttyUSB0 put firmware/sensors.py
ampy --port /dev/ttyUSB0 put firmware/mqtt.py
ampy --port /dev/ttyUSB0 put firmware/rtc.py
ampy --port /dev/ttyUSB0 put firmware/sdcard.py

# Connect via serial monitor and restart
```

See [docs/FIRMWARE.md](docs/FIRMWARE.md) for detailed instructions.

---

## Backend Setup (Linux / Raspberry Pi)

### Prerequisites
- Python 3.9+
- PostgreSQL 12+ (or SQLite for dev)
- Mosquitto MQTT broker
- Git

### Installation

```bash
# Clone the repo
git clone https://github.com/TeddieM8/grid-monitor
cd grid-monitor

# Create a virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt

# Install Mosquitto (Linux)
sudo apt-get install mosquitto mosquitto-clients

# Start Mosquitto
mosquitto -d  # daemon mode

# Set up the database (PostgreSQL)
psql -U postgres -f docs/schema.sql

# Or use SQLite (no setup needed, file-based)
sqlite3 grid_monitor.db < docs/schema.sql
```

### Running the System

**Terminal 1: Collector (subscribes to MQTT, writes to DB)**
```bash
python collector.py
```

**Terminal 2: Simulator (generates synthetic sensor data)**
```bash
python simulator.py
```

**Terminal 3: Dashboard (Flask web server)**
```bash
python dashboard.py
# Open http://localhost:5000
```

Or run all at once with Docker:

```bash
docker-compose up
```

---

## Configuration

Edit `backend/config.py` to customize:

```python
# MQTT
MQTT_BROKER = "localhost"
MQTT_PORT = 1883
MQTT_TOPIC = "gridmon/site1/readings"

# Database
DATABASE_URL = "sqlite:///grid_monitor.db"  # or PostgreSQL

# Alert thresholds
OVERCURRENT_A = 5.0          # Amps
OVERCURRENT_HOLD = 3         # Consecutive samples
UNDERVOLTAGE_V = 10.8        # Volts (10% below nominal 12V)
OVERVOLTAGE_V = 13.2         # Volts (10% above nominal)
OVERTEMP_C = 70.0            # Degrees C

# Panel parameters (for digital twin)
PANEL_PMPP = 10.0            # Watts at STC
PANEL_VMAX = 18.0            # Volts at MPPT
PANEL_TEMP_COEFFICIENT = -0.004  # %/°C (efficiency loss)
```

---

## API Reference

All endpoints return JSON. See [docs/API.md](docs/API.md) for full spec.

### Health & Status
```
GET /health
GET /api/latest
```

### Historical Data
```
GET /api/readings?hours=2
GET /api/alerts?limit=20
GET /api/forecast?horizon=24h
```

### Configuration
```
GET /api/config
POST /api/config (admin only)
```

### Forecasts
```
GET /api/forecast/1h
GET /api/forecast/24h
GET /api/forecast/7d
```

---

## Testing

```bash
# Run all tests
pytest

# Run specific test suite
pytest tests/test_twin.py -v

# Run with coverage
pytest --cov=backend tests/
```

### Test Status

- **Unit Tests:** ✓ COMPLETE (all 40+ tests passing)
- **Integration Tests:** PENDING (requires real hardware)
- **Field Validation:** PENDING (after prototype deployment)

**Current Coverage:**
- Digital twin physics model: 100% ✓
- Forecasting pipeline: 95% ✓  
- Fault detection rules: 100% ✓

**Next Phase (Hardware Assembly):**
Once the prototype is built and deployed, these tests will be:
1. Validated against real sensor data
2. Extended with integration tests
3. Benchmarked for performance on real faults

---

## Deployment

### Local Machine / Raspberry Pi
```bash
# Using systemd (recommended)
sudo cp deployment/grid-monitor.service /etc/systemd/system/
sudo systemctl start grid-monitor
sudo systemctl enable grid-monitor  # Auto-start on boot
```

### Docker
```bash
docker-compose up -d
docker-compose logs -f dashboard
```

### Cloud (AWS / DigitalOcean)
See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for guidance on containerization, environment variables, and managed databases.

---

## Contributing

This is a portfolio project, but contributions are welcome:

1. Fork the repo
2. Create a feature branch (`git checkout -b feature/my-feature`)
3. Commit your changes (`git commit -m 'Add feature'`)
4. Push to the branch (`git push origin feature/my-feature`)
5. Open a pull request

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Contact & Further Reading

- **Hardware Assembly:** [docs/HARDWARE.md](docs/HARDWARE.md)
- **Firmware Development:** [docs/FIRMWARE.md](docs/FIRMWARE.md)
- **Database Design:** [docs/DATABASE.md](docs/DATABASE.md)
- **API Specification:** [docs/API.md](docs/API.md)
- **Digital Twin Theory:** [docs/DIGITAL_TWIN.md](docs/DIGITAL_TWIN.md)
- **ML Forecasting:** [docs/FORECASTING.md](docs/FORECASTING.md)
- **Deployment & DevOps:** [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)

For questions or issues, open a GitHub issue.

---

**Designed to showcase real-world engineering thinking: from first-principles circuit design through to production deployment.**
