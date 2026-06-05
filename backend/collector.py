"""
collector.py - the heart of the back end.

It subscribes to the MQTT topic, writes every reading into a SQLite database,
and runs the alert logic. The alert logic is a safe, software version of grid
protection: overcurrent that is *sustained* triggers a trip, and voltage or
temperature outside their bands raise warnings.

Run this in one terminal, and the simulator (or, later, the real ESP32) in
another.
"""

import json
import sqlite3

import paho.mqtt.client as mqtt

import config


def init_db():
    """Create the database and tables if they don't exist yet."""
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS readings (
               id          INTEGER PRIMARY KEY AUTOINCREMENT,
               ts          REAL,
               voltage     REAL,
               current     REAL,
               temperature REAL
           )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS alerts (
               id      INTEGER PRIMARY KEY AUTOINCREMENT,
               ts      REAL,
               kind    TEXT,
               value   REAL,
               message TEXT
           )"""
    )
    conn.commit()
    return conn


# Tracks how many consecutive samples have been over the current limit, so a
# brief spike doesn't trip but a sustained fault does. This is a simple stand-in
# for the "inverse-time" behaviour of a real protection relay.
_over_count = 0


def evaluate_alerts(conn, r):
    """Check one reading against the thresholds and log any alerts raised."""
    global _over_count
    raised = []

    # Overcurrent, but only if sustained for OVERCURRENT_HOLD samples.
    if r["current"] > config.OVERCURRENT_A:
        _over_count += 1
        if _over_count >= config.OVERCURRENT_HOLD:
            raised.append(("OVERCURRENT", r["current"],
                           f"Overcurrent {r['current']:.2f} A sustained - TRIP"))
    else:
        _over_count = 0

    # Voltage band.
    if r["voltage"] < config.UNDERVOLTAGE_V:
        raised.append(("UNDERVOLTAGE", r["voltage"],
                       f"Undervoltage {r['voltage']:.2f} V"))
    elif r["voltage"] > config.OVERVOLTAGE_V:
        raised.append(("OVERVOLTAGE", r["voltage"],
                       f"Overvoltage {r['voltage']:.2f} V"))

    # Temperature.
    if r["temperature"] > config.OVERTEMP_C:
        raised.append(("OVERTEMP", r["temperature"],
                       f"Over-temperature {r['temperature']:.1f} C"))

    cur = conn.cursor()
    for kind, value, message in raised:
        cur.execute(
            "INSERT INTO alerts (ts, kind, value, message) VALUES (?,?,?,?)",
            (r["ts"], kind, value, message),
        )
        print("  ALERT:", message)
    conn.commit()


def on_connect(client, userdata, flags, reason_code, properties):
    print("Connected to broker (rc =", reason_code, "). Subscribing.")
    client.subscribe(config.MQTT_TOPIC)


def on_message(client, userdata, msg):
    conn = userdata
    try:
        r = json.loads(msg.payload.decode())
    except (ValueError, UnicodeDecodeError) as e:
        print("Ignoring bad message:", e)
        return

    conn.execute(
        "INSERT INTO readings (ts, voltage, current, temperature) "
        "VALUES (?,?,?,?)",
        (r["ts"], r["voltage"], r["current"], r["temperature"]),
    )
    conn.commit()
    print("stored", r)
    evaluate_alerts(conn, r)


def main():
    conn = init_db()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, userdata=conn)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(config.MQTT_BROKER, config.MQTT_PORT, 60)
    print("Collector running - Ctrl+C to stop.")
    client.loop_forever()


if __name__ == "__main__":
    main()
