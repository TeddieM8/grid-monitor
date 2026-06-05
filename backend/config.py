"""
Shared configuration for the grid monitor pipeline.

Keeping every tunable value in one file means the simulator, collector and
dashboard all agree on the broker address, the database, and the alert
thresholds. Change a value here and the whole system follows.
"""

# --- MQTT messaging ---------------------------------------------------------
# Where the simulator publishes and the collector subscribes.
# "localhost" assumes you are running your own Mosquitto broker (recommended).
# If you have NOT installed a broker yet, you can set this to a free public
# test broker to get going immediately:  MQTT_BROKER = "test.mosquitto.org"
MQTT_BROKER = "localhost"
MQTT_PORT = 1883
MQTT_TOPIC = "gridmon/site1/readings"   # a unique-ish topic name

# --- Storage ----------------------------------------------------------------
DB_PATH = "grid_monitor.db"             # a single SQLite file, created on first run

# --- Operating point of the (simulated) low-voltage DC bus ------------------
NOMINAL_VOLTAGE = 12.0                   # volts
SAMPLE_INTERVAL = 1.0                    # seconds between readings

# --- Alert thresholds -------------------------------------------------------
OVERCURRENT_A = 5.0          # amps: a fault if sustained above this
OVERCURRENT_HOLD = 3         # consecutive samples over the limit before we "trip"
UNDERVOLTAGE_V = 10.8        # volts: ~10% below nominal
OVERVOLTAGE_V = 13.2         # volts: ~10% above nominal
OVERTEMP_C = 70.0            # degrees C
