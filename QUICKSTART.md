# Quick Start — Grid Monitor

Get up and running in 5 minutes (no hardware needed).

## Option A: No Hardware (Simulator Mode)

### Install & Run

```bash
# Clone the repo
git clone https://github.com/TeddieM8/grid-monitor
cd grid-monitor

# Install dependencies
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Install Mosquitto (MQTT broker)
# macOS:
brew install mosquitto

# Linux:
sudo apt-get install mosquitto mosquitto-clients

# Start Mosquitto (in background)
mosquitto -d

# Terminal 1: Start the simulator (generates fake sensor data)
python backend/simulator.py

# Terminal 2: Start the collector (listens to MQTT, writes to DB)
python backend/collector.py

# Terminal 3: Start the dashboard (Flask web server)
python backend/dashboard.py

# Open http://localhost:5000 in your browser
```

You should see:
- Live gauges for voltage, current, temperature
- 2-hour rolling trend chart
- Alert log (showing faults triggered by the simulator)
- The simulator injects a fault every few minutes

**To exit:** Ctrl+C in each terminal, then `killall mosquitto`

---

## Option B: With Hardware (Real Sensors)

### Prerequisites
- ESP32 with sensors wired (see [docs/HARDWARE.md](docs/HARDWARE.md))
- Mosquitto running on same network as ESP32
- Python backend running (Raspberry Pi or laptop)

### 1. Flash ESP32 Firmware

```bash
# See docs/FIRMWARE.md for detailed instructions
# TL;DR:
#  1. Download MicroPython firmware for ESP32
#  2. esptool.py --chip esp32 --port /dev/ttyUSB0 write_flash -z 0x1000 esp32-firmware.bin
#  3. Copy firmware/*.py to ESP32 using ampy
```

### 2. Update config.py

Edit `backend/config.py`:

```python
MQTT_BROKER = "192.168.1.100"  # IP of your Raspberry Pi or laptop
MQTT_PORT = 1883
MQTT_TOPIC = "gridmon/site1/readings"  # Must match ESP32 firmware
```

### 3. Start the Backend

Same as simulator mode above, but **skip the simulator**:

```bash
# Terminal 1: Start collector (listens for real sensor data)
python backend/collector.py

# Terminal 2: Start dashboard
python backend/dashboard.py

# Open http://localhost:5000
```

The ESP32 will auto-connect via WiFi and start publishing readings.

---

## Option C: Docker (Full Stack)

Everything in one command:

```bash
docker-compose up
```

This starts:
- **Mosquitto** MQTT broker
- **PostgreSQL** database
- **FastAPI** backend
- **Simulator** (optional, set in compose file)

Wait 30 seconds for services to initialize, then open http://localhost:5000

To stop:
```bash
docker-compose down
```

---

## Verify It's Working

### 1. Check Mosquitto is running

```bash
mosquitto_sub -h localhost -t gridmon/site1/readings
```

You should see JSON messages every second (if simulator or ESP32 is running).

### 2. Check database has data

```bash
sqlite3 grid_monitor.db "SELECT COUNT(*) FROM readings;"
# Should print a number > 0
```

Or with PostgreSQL:
```bash
psql -U grid_monitor -d grid_monitor -c "SELECT COUNT(*) FROM readings;"
```

### 3. Check the dashboard

Open http://localhost:5000 and look for:
- Voltage gauge (should be green, ~12V)
- Current gauge (should fluctuate)
- Temperature (rising when current is high)
- Trend chart with data
- Alert log (if overcurrent triggered)

---

## Troubleshooting

| Problem | Cause | Solution |
|---------|-------|----------|
| Port 5000 already in use | Another Flask app running | `lsof -i :5000` or `netstat -tlnp \| grep 5000` |
| Mosquitto won't start | Already running | `ps aux \| grep mosquitto` and kill the old one |
| No data in dashboard | Simulator not running | Start `python backend/simulator.py` |
| Database lock error | SQLite in use by two processes | Ensure only one `collector.py` instance |
| MQTT connection refused | Broker not listening | Check `mosquitto -d` ran; default port 1883 |
| OLED shows garbage | Wrong I²C address | Update firmware with correct address (0x3C or 0x3D) |

---

## Next Steps

Once working:

1. **Edit thresholds** in `config.py` and reload to test alerts
2. **Check logs** in `collector.log` and `dashboard.log`
3. **Explore the API** at http://localhost:5000/docs (Swagger UI)
4. **Read the docs** for architecture, forecasting, fault detection
5. **Deploy to Raspberry Pi** for 24/7 monitoring (see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md))
6. **Build the hardware** sensor node (see [docs/HARDWARE.md](docs/HARDWARE.md))

---

## Project Structure

```
grid-monitor/
├── backend/
│   ├── simulator.py         ← Start this for demo
│   ├── collector.py         ← Listens to MQTT
│   ├── dashboard.py         ← Web server
│   ├── config.py            ← Tune thresholds here
│   └── twin.py              ← Digital twin engine
├── templates/
│   └── dashboard.html       ← Web UI (loaded by dashboard.py)
├── docs/
│   ├── HARDWARE.md          ← Sensor assembly
│   ├── FIRMWARE.md          ← ESP32 flashing
│   └── API.md               ← API endpoints
├── docker-compose.yml       ← Full stack (Mosquitto + DB + API)
└── README.md                ← Full documentation
```

---

## Key Commands

```bash
# See recent readings
sqlite3 grid_monitor.db "SELECT * FROM readings ORDER BY ts DESC LIMIT 5;"

# Check alerts
sqlite3 grid_monitor.db "SELECT kind, message, ts FROM alerts ORDER BY ts DESC LIMIT 10;"

# Clear database (for fresh start)
rm grid_monitor.db  # or: psql -U grid_monitor -d grid_monitor -c "DELETE FROM readings;"

# View live MQTT messages
mosquitto_sub -v -h localhost -t '#'

# Stop all services
pkill -f "python.*simulator|collector|dashboard"
killall mosquitto
```

---

**Happy monitoring!** See [README.md](../README.md) for full documentation.
