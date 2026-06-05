"""
simulator.py - a stand-in for the real ESP32 + sensor hardware.

It generates realistic voltage / current / temperature readings and publishes
them to the MQTT broker once per second, exactly as the real microcontroller
will once it is built. Because the rest of the system only sees MQTT messages,
you can develop and demo the whole pipeline with no hardware at all - and keep
this simulator afterwards as a test harness.

The interesting part is the *thermal model*: temperature isn't random, it rises
with current (I-squared-R heating) and cools back toward ambient. That mirrors a
real conductor, where heat - not a fixed number - is what limits how much current
a line can safely carry.
"""

import json
import math
import random
import time

import paho.mqtt.client as mqtt

import config


def main():
    # VERSION2 is the current paho-mqtt callback API; constructing it this way
    # avoids deprecation warnings on recent versions.
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(config.MQTT_BROKER, config.MQTT_PORT, 60)
    client.loop_start()

    ambient = 25.0      # degrees C
    temp = ambient      # current conductor temperature
    t = 0.0             # elapsed simulated seconds

    print(f"Simulator publishing to '{config.MQTT_TOPIC}' on "
          f"{config.MQTT_BROKER}:{config.MQTT_PORT}  (Ctrl+C to stop)")

    try:
        while True:
            # --- Load model: a gentle swing plus a little noise ---
            base_current = 2.5 + 1.5 * math.sin(t / 30.0)
            current = base_current + random.gauss(0, 0.1)

            # --- Occasional fault: a random current surge ---
            if random.random() < 0.02:                 # ~2% of samples
                current += random.uniform(3.0, 6.0)
            current = max(0.0, current)

            # --- Voltage: nominal, with noise, sagging slightly under load ---
            voltage = (config.NOMINAL_VOLTAGE
                       - 0.15 * current
                       + random.gauss(0, 0.05))

            # --- Thermal model (first-order):
            #     heating proportional to I^2, cooling toward ambient ---
            k_heat, k_cool = 0.05, 0.02
            temp += k_heat * current ** 2 - k_cool * (temp - ambient)

            reading = {
                "ts": time.time(),
                "voltage": round(voltage, 3),
                "current": round(current, 3),
                "temperature": round(temp, 2),
            }
            client.publish(config.MQTT_TOPIC, json.dumps(reading))
            print("published", reading)

            t += config.SAMPLE_INTERVAL
            time.sleep(config.SAMPLE_INTERVAL)

    except KeyboardInterrupt:
        print("\nStopping simulator.")
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
