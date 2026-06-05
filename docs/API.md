# API Specification — Grid Monitor

Complete REST API reference for the Grid Monitor backend.

---

## Base URL

```
http://localhost:8000     # Development
https://your-domain.com   # Production
```

All responses are JSON.

---

## Health & Status

### GET /health

Check if the API is running.

**Response:**
```json
{
  "status": "ok",
  "timestamp": "2025-01-31T14:32:15Z",
  "database": "connected",
  "mqtt": "connected"
}
```

---

## Readings

### GET /api/latest

Get the most recent reading from all devices.

**Response:**
```json
{
  "timestamp": "2025-01-31T14:32:15Z",
  "device_id": "esp32-gridmon-001",
  "voltage_v": 12.1,
  "current_a": 1.2,
  "temperature_c": 28.5,
  "power_w": 14.5,
  "energy_wh": 1234.5
}
```

---

### GET /api/readings

Get historical readings with optional filtering.

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `hours` | int | 2 | Last N hours of data |
| `device_id` | string | all | Filter by device |
| `start` | ISO8601 | - | Start timestamp (e.g., `2025-01-31T00:00:00Z`) |
| `end` | ISO8601 | now | End timestamp |
| `limit` | int | 1000 | Max results per request |
| `offset` | int | 0 | For pagination |

**Examples:**

```
GET /api/readings?hours=2
GET /api/readings?device_id=esp32-001&hours=24
GET /api/readings?start=2025-01-31T00:00:00Z&end=2025-02-01T00:00:00Z
```

**Response:**
```json
{
  "data": [
    {
      "id": 12345,
      "timestamp": "2025-01-31T14:32:15Z",
      "device_id": "esp32-gridmon-001",
      "voltage_v": 12.1,
      "current_a": 1.2,
      "temperature_c": 28.5,
      "power_w": 14.5,
      "energy_wh": 1234.5
    },
    {...}
  ],
  "total": 120,
  "limit": 100,
  "offset": 0
}
```

---

## Alerts

### GET /api/alerts

Get fault alerts with optional filtering.

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `limit` | int | 20 | Max results |
| `severity` | string | all | Filter: `warning`, `critical` |
| `device_id` | string | all | Filter by device |
| `hours` | int | 24 | Last N hours |
| `resolved` | bool | false | Show unresolved only |

**Examples:**

```
GET /api/alerts?severity=critical
GET /api/alerts?limit=50&hours=48
GET /api/alerts?device_id=esp32-001&resolved=false
```

**Response:**
```json
{
  "data": [
    {
      "id": 567,
      "device_id": "esp32-gridmon-001",
      "alert_type": "overcurrent",
      "message": "Current exceeded 5.0A for 3 consecutive samples",
      "severity": "critical",
      "timestamp": "2025-01-31T14:32:15Z",
      "resolved_at": null
    },
    {...}
  ],
  "total": 15,
  "unresolved_count": 3
}
```

---

## Performance Metrics

### GET /api/performance

Get digital twin performance comparison.

**Query Parameters:**

| Parameter | Type | Default |
|-----------|------|---------|
| `hours` | int | 24 |
| `device_id` | string | all |

**Response:**
```json
{
  "period_hours": 24,
  "expected_energy_wh": 1500.0,
  "actual_energy_wh": 1320.0,
  "performance_ratio": 0.88,
  "capacity_factor": 0.35,
  "efficiency_pct": 87.5,
  "avg_temperature_c": 28.2,
  "avg_irradiance_w_m2": 650.0
}
```

---

### GET /api/efficiency_ratio

Get efficiency over time (actual / expected power).

**Query Parameters:**

| Parameter | Type | Default |
|-----------|------|---------|
| `hours` | int | 24 |
| `device_id` | string | all |

**Response:**
```json
{
  "timestamps": ["2025-01-31T00:00:00Z", "2025-01-31T01:00:00Z", ...],
  "efficiency_ratio": [0.92, 0.85, 0.88, ...],
  "expected_power_w": [100, 95, 105, ...],
  "actual_power_w": [92, 81, 92, ...],
  "avg_efficiency": 0.87
}
```

---

### GET /api/capacity_factor

Get capacity factor (actual output / theoretical maximum).

**Response:**
```json
{
  "period": "24h",
  "capacity_factor": 0.35,
  "definition": "Actual energy / (Rated power * hours)",
  "trend": "stable"
}
```

---

## Forecasting

### GET /api/forecast/1h

1-hour ahead energy forecast.

**Response:**
```json
{
  "horizon": "1h",
  "model": "xgboost",
  "predictions": [
    {"time": "2025-01-31T15:00:00Z", "energy_wh": 45.2, "confidence": 0.95},
    {"time": "2025-01-31T15:15:00Z", "energy_wh": 46.1, "confidence": 0.94},
    {"time": "2025-01-31T15:30:00Z", "energy_wh": 48.3, "confidence": 0.92}
  ],
  "mape": 0.08
}
```

---

### GET /api/forecast/24h

24-hour ahead forecast.

**Response:**
```json
{
  "horizon": "24h",
  "model": "lstm",
  "predictions": [
    {"time": "2025-02-01T00:00:00Z", "energy_wh": 1200.0, "confidence": 0.88},
    {"time": "2025-02-01T06:00:00Z", "energy_wh": 50.0, "confidence": 0.90},
    {"time": "2025-02-01T12:00:00Z", "energy_wh": 1100.0, "confidence": 0.87}
  ],
  "mape": 0.12
}
```

---

### GET /api/forecast/7d

7-day ahead forecast.

**Response:**
```json
{
  "horizon": "7d",
  "model": "random_forest",
  "predictions": [
    {"date": "2025-02-01", "energy_wh": 8500.0, "confidence": 0.75},
    {"date": "2025-02-02", "energy_wh": 7200.0, "confidence": 0.72},
    ...
  ],
  "mape": 0.18
}
```

---

## Devices

### GET /api/devices

List all connected sensor nodes.

**Response:**
```json
{
  "devices": [
    {
      "id": "esp32-gridmon-001",
      "name": "Solar Farm Site 1",
      "location": "Latitude 51.5, Longitude -0.1",
      "last_reading": "2025-01-31T14:32:15Z",
      "status": "online",
      "uptime_percent": 99.8
    }
  ]
}
```

---

### GET /api/devices/{device_id}

Get details for a specific device.

**Response:**
```json
{
  "id": "esp32-gridmon-001",
  "name": "Solar Farm Site 1",
  "location": "London, UK",
  "firmware_version": "1.2.3",
  "panel_specs": {
    "pmpp": 10.0,
    "vmax": 18.0,
    "temp_coefficient": -0.004
  },
  "last_reading": "2025-01-31T14:32:15Z",
  "status": "online",
  "signal_strength": -45,
  "battery_pct": 85
}
```

---

## Configuration

### GET /api/config

Get system configuration (thresholds, parameters).

**Response:**
```json
{
  "alert_thresholds": {
    "overcurrent_a": 5.0,
    "overcurrent_hold": 3,
    "undervoltage_v": 10.8,
    "overvoltage_v": 13.2,
    "overtemp_c": 70.0
  },
  "mqtt": {
    "broker": "localhost",
    "port": 1883
  },
  "database": {
    "type": "postgresql",
    "retention_days": 365
  }
}
```

---

### POST /api/config

Update configuration (admin only).

**Request:**
```json
{
  "overcurrent_a": 6.0,
  "overtemp_c": 75.0
}
```

**Response:**
```json
{
  "status": "ok",
  "updated_fields": ["overcurrent_a", "overtemp_c"]
}
```

---

## Statistics

### GET /api/stats

Get system statistics.

**Response:**
```json
{
  "total_readings": 86400,
  "total_alerts": 5,
  "uptime_percent": 99.8,
  "avg_power_w": 125.3,
  "peak_power_w": 450.0,
  "min_power_w": 0.1,
  "total_energy_wh": 2500.0,
  "period_hours": 24
}
```

---

## Errors

All errors follow this format:

```json
{
  "detail": "Device not found",
  "status": 404,
  "timestamp": "2025-01-31T14:32:15Z"
}
```

### Status Codes

| Code | Meaning |
|------|---------|
| 200 | OK |
| 400 | Bad request (invalid parameters) |
| 404 | Not found |
| 500 | Internal server error |
| 503 | Service unavailable (database/MQTT down) |

---

## Authentication

Currently, the API is **unauthenticated** (suitable for internal networks).

For production, add OAuth2:

```python
from fastapi.security import OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

@app.get("/api/readings")
async def get_readings(token: str = Depends(oauth2_scheme)):
    # Verify token
    pass
```

---

## Rate Limiting

Currently, no rate limits. For production, use:

```python
from slowapi import Limiter
limiter = Limiter(key_func=get_remote_address)

@app.get("/api/readings", tags=["readings"])
@limiter.limit("100/minute")
async def get_readings(request: Request):
    pass
```

---

## Pagination

For large result sets, use `limit` and `offset`:

```
GET /api/readings?limit=100&offset=0   # First 100
GET /api/readings?limit=100&offset=100 # Next 100
```

---

## Swagger Documentation

Interactive API docs available at:

```
http://localhost:8000/docs
```

This auto-generates from FastAPI code. Try endpoints directly in the browser.

---

## cURL Examples

```bash
# Get latest reading
curl http://localhost:8000/api/latest

# Get readings from last 2 hours
curl http://localhost:8000/api/readings?hours=2

# Get critical alerts
curl http://localhost:8000/api/alerts?severity=critical

# Get 24-hour forecast
curl http://localhost:8000/api/forecast/24h

# Update thresholds
curl -X POST http://localhost:8000/api/config \
  -H "Content-Type: application/json" \
  -d '{"overcurrent_a": 6.0}'
```

---

## Python Client Example

```python
import requests

BASE_URL = "http://localhost:8000"

# Get latest reading
response = requests.get(f"{BASE_URL}/api/latest")
data = response.json()
print(f"Power: {data['power_w']}W")

# Get readings from last 24 hours
readings = requests.get(f"{BASE_URL}/api/readings?hours=24").json()
print(f"Total readings: {readings['total']}")

# Get 24-hour forecast
forecast = requests.get(f"{BASE_URL}/api/forecast/24h").json()
for pred in forecast['predictions']:
    print(f"{pred['time']}: {pred['energy_wh']}Wh (confidence: {pred['confidence']})")
```

---

**API is RESTful, stateless, and designed for high availability.**
