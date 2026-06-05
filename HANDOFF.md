# Handoff — Grid Monitor

A note to orient whoever (or whatever) picks this project up next.

## What this is

A SCADA-style monitoring system built as a CV / portfolio project. It is a safe, low-voltage miniature of how a transmission
network is monitored: sensors feed a back end that logs readings, raises alerts
on faults, and shows everything on a live dashboard.

The guiding principle throughout: keep everything safe low-voltage DC, and
demonstrate high-voltage *concepts* via safe analogues.

## Current state — the software back end is built and working

The whole pipeline runs and has been tested end to end:

```
simulator.py  →  MQTT broker  →  collector.py  →  SQLite  →  dashboard.py
(mock sensor)    (Mosquitto)     (log + alerts)   (storage)   (Flask + browser)
```

- `config.py` — shared config: broker address, sample rate, alert thresholds.
- `simulator.py` — stands in for the (not-yet-built) ESP32. Publishes realistic
  voltage / current / temperature once a second, including a first-order thermal
  model (heating ∝ I², cooling toward ambient) and occasional fault spikes.
- `collector.py` — subscribes to MQTT, writes every reading to SQLite, and runs
  the alert logic: sustained overcurrent → trip (a software analogue of an
  inverse-time protection relay), plus under/over voltage and over-temperature.
- `dashboard.py` — Flask app serving a live dashboard + a small JSON API
  (`/api/latest`, `/api/readings`, `/api/alerts`).
- `templates/dashboard.html` — industrial/SCADA-style dashboard (ring gauges,
  stacked trend charts, alert log). Has a built-in demo-data fallback so it
  animates even with no backend running (useful for screenshots).

### Run it
```bash
pip install -r requirements.txt
mosquitto                # terminal 1 (broker)
python collector.py      # terminal 2
python simulator.py      # terminal 3
python dashboard.py      # terminal 4 -> http://localhost:5000
```
(No broker installed? Set `MQTT_BROKER = "test.mosquitto.org"` in `config.py`.)

## Key design decisions (the interview talking points)

- **Simulator-first.** The entire system was built and tested against a mock
  data source before any hardware exists. Because everything communicates over
  MQTT, the real ESP32 later drops in by publishing to the same topic — nothing
  else changes. The simulator stays on afterwards as a permanent test harness.
- **Separation of concerns.** The collector *writes* to the DB; the dashboard
  only *reads* from it. They never talk directly. This is why the dashboard
  could be completely reskinned without touching the data path.

## Next steps (roadmap)

1. **Data-analysis layer** (next): analyse the logged history in SQLite —
   trends, daily patterns, simple anomaly detection (e.g. rolling mean / z-score,
   or a small model). This is what turns "monitoring" into a "data" project for
   the software/data apprenticeships. New module, e.g. `analysis.py` or a
   notebook; should read from `grid_monitor.db`.
2. **Hardware**: ESP32 + sensing front end (shunt-based current sense, voltage
   divider, temperature sensor) publishing to the same MQTT topic.
3. **Custom PCB** for the sensor front end in KiCad (schematic capture → layout →
   Gerbers). KiCad chosen over Multisim/Ultiboard because it is free, runs at
   home, and does simulation + schematic + PCB in one tool.
4. **Wiring / control schematic** in AutoCAD Electrical, including a ladder
   diagram of the alert logic (ties the project to the controls-engineer role).

## Constraints / preferences

- All physical work stays at safe low-voltage DC. Never mains or HV.
- Free, run-at-home tools (KiCad, LTspice as needed). No paid software assumed.
- The deliverable value is the *documentation and reasoning*, not just the build —
  keep the README and this file current as the project grows.
