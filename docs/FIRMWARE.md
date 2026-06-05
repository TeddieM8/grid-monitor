# Firmware Setup Guide - Grid Monitor ESP32

Complete guide to flashing MicroPython onto your ESP32 and deploying the sensor node firmware.

---

## Overview

The Grid Monitor firmware runs on an **ESP32 WROOM-32** microcontroller and:

- Reads sensors via I²C (INA219, DS3231, OLED) and 1-Wire (DS18B20)
- Publishes readings as JSON over MQTT every second
- Buffers data locally to SD card if WiFi disconnects
- Maintains accurate timestamps via RTC
- Displays live readings on the OLED screen
- Responds to relay trip commands from the backend

**Language:** MicroPython (easier than C++ for prototyping)  
**Flash size:** ~150 KB (fits easily on ESP32)  
**RAM required:** ~200 KB available

---

## Prerequisites

### Software
- **Python 3.9+** installed on your computer
- **esptool.py** (tool to flash the ESP32)
- **ampy** (tool to copy files to ESP32)
- **MicroPython firmware** for ESP32

### Hardware
- ESP32 WROOM-32 dev board with USB connector
- USB cable (micro-USB or USB-C, depending on your board)
- All sensors wired per [HARDWARE.md](HARDWARE.md)

### Install Tools

```bash
# Install esptool and ampy
pip install esptool adafruit-ampy

# Verify installation
esptool.py version
ampy --version
```

---

## Step 1: Download MicroPython Firmware

Download the latest stable MicroPython firmware for ESP32:

🔗 **https://micropython.org/download/esp32/**

Look for the **ESP32 (with 4MB flash)** variant — usually named something like:
```
esp32-20250131-v1.24.bin
```

Save it to a known location, e.g., `~/Downloads/esp32-firmware.bin`

---

## Step 2: Identify Your USB Port

### Linux/macOS
```bash
ls -la /dev/tty.* /dev/cu.*
# Look for /dev/cu.usbserial-* or /dev/ttyUSB*
# Example: /dev/cu.usbserial-14210
```

### Windows
```bash
# In Device Manager, find "COM" port
# Example: COM3, COM4
```

**Note:** If you don't see a port, you may need the CH340 USB driver (search "CH340 driver" for your OS).

---

## Step 3: Erase the ESP32

Before flashing new firmware, erase the existing firmware and filesystem:

```bash
esptool.py --chip esp32 --port /dev/cu.usbserial-14210 erase_flash
```

**Output should be:**
```
Erasing flash (this may take a while)...
Chip erase completed successfully in X.XXs
```

If you get a permission error on Linux, try:
```bash
sudo esptool.py --chip esp32 --port /dev/ttyUSB0 erase_flash
```

---

## Step 4: Flash MicroPython Firmware

```bash
esptool.py --chip esp32 --port /dev/cu.usbserial-14210 \
  write_flash -z 0x1000 ~/Downloads/esp32-firmware.bin
```

**Expected output:**
```
Attempting to connect to the ESP32...
Detecting chip type... ESP32
Uploading stub...
Running stub...
Configuring flash size...
Compressing...
Writing at 0x...
[progress bar]
Leaving...
Hard resetting via RTS pin...
```

---

## Step 5: Connect via Serial Monitor

Test that MicroPython is running:

```bash
picocom /dev/cu.usbserial-14210 -b 115200
```

Or use **mpremote** (recommended):
```bash
pip install mpremote
mpremote connect /dev/cu.usbserial-14210
```

You should see the Python REPL prompt:
```
>>>
```

Type `print("Hello, ESP32!")` and press Enter. If it works, you have MicroPython running.

**Exit:** Press `Ctrl+D` to soft-reset, `Ctrl+C` to interrupt, `Ctrl+Z` (on Windows) or `Ctrl+A` then `Ctrl+D` to exit.

---

## Step 6: Copy Firmware Files to ESP32

Create the following file structure on your computer:

```
grid-monitor-firmware/
├── main.py           # Entry point (runs on boot)
├── config.py         # Configuration (WiFi, MQTT, thresholds)
├── sensors.py        # Sensor reading functions
├── mqtt_client.py    # MQTT publish/subscribe
├── rtc.py            # RTC (DS3231) functions
├── sdcard.py         # SD card buffering
└── wifi.py           # WiFi connection helper
```

Copy all `.py` files to the ESP32:

```bash
# Using ampy (one file at a time)
ampy --port /dev/cu.usbserial-14210 put main.py
ampy --port /dev/cu.usbserial-14210 put config.py
ampy --port /dev/cu.usbserial-14210 put sensors.py
ampy --port /dev/cu.usbserial-14210 put mqtt_client.py
ampy --port /dev/cu.usbserial-14210 put rtc.py
ampy --port /dev/cu.usbserial-14210 put sdcard.py
ampy --port /dev/cu.usbserial-14210 put wifi.py

# Or all at once with a bash loop
for f in *.py; do ampy --port /dev/cu.usbserial-14210 put $f; done
```

### Using mpremote (cleaner)

```bash
mpremote connect /dev/cu.usbserial-14210 cp main.py :
mpremote connect /dev/cu.usbserial-14210 cp config.py :
# etc.
```

---

## Step 7: Configure WiFi & MQTT

Edit `config.py` on the ESP32 with your network details:

```python
# WiFi
WIFI_SSID = "YourSSID"
WIFI_PASSWORD = "YourPassword"

# MQTT Broker
MQTT_BROKER = "192.168.1.100"  # IP of your Raspberry Pi or laptop
MQTT_PORT = 1883
MQTT_TOPIC = "gridmon/site1/readings"
MQTT_CLIENT_ID = "esp32-gridmon-001"

# Sensor I²C Addresses
INA219_ADDR_1 = 0x40  # Bus voltage
INA219_ADDR_2 = 0x41  # Load current
DS3231_ADDR = 0x68    # RTC
OLED_ADDR = 0x3C      # or 0x3D (check your module)

# Alert Thresholds
OVERCURRENT_A = 5.0
OVERCURRENT_HOLD = 3
UNDERVOLTAGE_V = 10.8
OVERVOLTAGE_V = 13.2
OVERTEMP_C = 70.0
```

---

## Step 8: Boot and Test

Restart the ESP32:

```bash
# Via mpremote
mpremote reset

# Or manually: unplug USB and plug back in
```

Connect to the serial monitor and watch the boot sequence:

```
MicroPython v1.24 on 2025-01-31; ESP32 module
Type "help()" for more information.
>>> 
[Connecting to WiFi...]
[Connected! IP: 192.168.1.50]
[MQTT connected]
[Publishing readings...]
```

If you see errors, check the troubleshooting section below.

---

## Firmware Architecture

### main.py (Entry Point)

```python
import time
from config import *
from sensors import read_all_sensors
from mqtt_client import publish_reading
from rtc import sync_time

def main():
    print("Grid Monitor starting...")
    
    # Initialize
    sync_time()  # Get accurate time from RTC
    
    # Main loop
    while True:
        # Read all sensors
        readings = read_all_sensors()
        
        # Publish to MQTT
        publish_reading(readings)
        
        # Display on OLED
        update_display(readings)
        
        # Save to SD card if WiFi down
        if not mqtt_connected:
            save_to_buffer(readings)
        
        time.sleep(1)

if __name__ == "__main__":
    main()
```

### Key Modules

**sensors.py** - Reads INA219, DS18B20, DS3231
```python
def read_all_sensors():
    return {
        "ts": get_timestamp(),
        "voltage_v": read_voltage(),
        "current_a": read_current(),
        "temp_c": read_temperature(),
        "power_w": read_voltage() * read_current()
    }
```

**mqtt_client.py** - Publishes JSON over MQTT
```python
def publish_reading(readings):
    json_str = ujson.dumps(readings)
    client.publish(MQTT_TOPIC, json_str)
```

**rtc.py** - Maintains accurate timestamps
```python
def get_timestamp():
    # Returns UNIX timestamp from DS3231 RTC
    # Survives power loss
    pass
```

**sdcard.py** - Local buffering when WiFi down
```python
def save_to_buffer(readings):
    # Write to SD card
    # Auto-flush when WiFi reconnects
    pass
```

---

## Troubleshooting

| Problem | Cause | Solution |
|---------|-------|----------|
| `ModuleNotFoundError: no module named 'umqtt'` | MQTT library missing | Install with: `mpremote mip install umqtt.simple` |
| `OSError: [Errno 5] EIO` | I²C sensor not responding | Check wiring, verify address with `scan_i2c()` |
| `WiFi connection timeout` | Wrong SSID/password or out of range | Verify credentials in config.py, check signal strength |
| `MQTT connection refused` | Broker not running | Check mosquitto: `mosquitto -d` or `ps aux \| grep mosquitto` |
| `Temperature reads 85°C always` | DS18B20 not pulling low | Check 4.7kΩ pull-up resistor value on GPIO4 |
| `OLED shows garbage` | Wrong I²C address | Scan I²C bus: `scan_i2c()` and update config.py |
| `Firmware crashes on boot` | Memory issue or syntax error | Check logs: `mpremote connect ... exec "import main"` |

### Scan I²C Addresses

Find what devices are on the I²C bus:

```python
from machine import I2C, Pin

i2c = I2C(1, scl=Pin(22), sda=Pin(21))
devices = i2c.scan()
print("I²C devices found at addresses:")
for addr in devices:
    print(f"  0x{addr:02x}")
```

### Check WiFi Signal

```python
import network
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
networks = wlan.scan()
for ssid, bssid, channel, rssi, authmode, hidden in networks:
    print(f"{ssid.decode()}: RSSI={rssi}")
```

### View Boot Logs

```bash
mpremote connect /dev/cu.usbserial-14210 exec "import main"
# Or simply: mpremote reset (to auto-run main.py)
```

---

## Next Steps

1. **Test without hardware:** Run the simulator backend and verify MQTT messages arrive
2. **Add data logging:** Extend firmware to buffer readings to SD card
3. **Implement fault injection:** Add GPIO to simulate sensor failures
4. **OTA updates:** Set up over-the-air firmware updates via MQTT
5. **Power optimization:** Reduce WiFi polling, add deep sleep between readings

---

## References

- **MicroPython Docs:** https://docs.micropython.org/en/latest/esp32/quickref.html
- **ESP32 Pinout:** https://www.espressif.com/sites/default/files/documentation/esp32-wroom-32_datasheet_en.pdf
- **MQTT Protocol:** http://mqtt.org/
- **esptool Documentation:** https://github.com/espressif/esptool

---

## Quick Command Reference

```bash
# Flash firmware
esptool.py --chip esp32 --port /dev/cu.usbserial-14210 \
  write_flash -z 0x1000 esp32-firmware.bin

# Copy files
ampy --port /dev/cu.usbserial-14210 put main.py
ampy --port /dev/cu.usbserial-14210 ls

# Monitor serial
picocom /dev/cu.usbserial-14210 -b 115200

# Reset board
mpremote reset

# List files on ESP32
mpremote ls

# Run a command
mpremote exec "print('hello')"
```

---

**Built for MicroPython v1.24 on ESP32 WROOM-32 with 4MB flash.**
