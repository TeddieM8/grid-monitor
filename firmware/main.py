"""
Grid Monitor ESP32 Firmware
MicroPython entry point

Reads sensors, publishes to MQTT, buffers to SD card, displays on OLED.

ESP32 Firmware - NOT YET TESTED ON HARDWARE

This is the planned firmware design. 
Once hardware is assembled, this will be:
- Flashed to real ESP32
- Tested against actual sensors
- Debugged and optimized
"""

import time
import ujson
from config import *
from sensors import read_all_sensors, init_sensors
from mqtt_client import publish_reading, connect_mqtt
from rtc import sync_time, get_timestamp
from sdcard import save_to_buffer
from display import update_display, init_display

# Global state
mqtt_connected = False
buffer = []  # Local buffer if WiFi down


def main():
    """Main firmware loop."""
    global mqtt_connected
    
    print("\n" + "="*50)
    print("Grid Monitor ESP32 Firmware")
    print("="*50 + "\n")
    
    # Initialize all subsystems
    print("[*] Initializing sensors...")
    init_sensors()
    
    print("[*] Initializing display...")
    init_display()
    
    print("[*] Syncing time from RTC...")
    sync_time()
    
    print("[*] Connecting to MQTT broker...")
    mqtt_connected = connect_mqtt()
    
    if not mqtt_connected:
        print("[!] Warning: MQTT connection failed. Will buffer to SD card.")
    
    # Main loop
    print("[*] Starting main loop...\n")
    loop_count = 0
    
    while True:
        try:
            loop_count += 1
            
            # Read all sensors
            readings = read_all_sensors()
            
            if readings is None:
                print("[!] Sensor read failed, skipping this cycle")
                time.sleep(1)
                continue
            
            # Add timestamp
            readings['ts'] = get_timestamp()
            
            # Display on OLED
            try:
                update_display(readings)
            except Exception as e:
                print(f"[!] Display error: {e}")
            
            # Try to publish via MQTT
            if mqtt_connected:
                try:
                    publish_reading(readings)
                except Exception as e:
                    print(f"[!] MQTT publish failed: {e}")
                    mqtt_connected = False
                    # Fall back to SD card
                    save_to_buffer(readings)
            else:
                # WiFi/MQTT down - buffer to SD card
                try:
                    save_to_buffer(readings)
                    print(f"[*] Reading {loop_count} buffered to SD card")
                except Exception as e:
                    print(f"[!] SD card error: {e}")
            
            # Log every 60 readings (~1 minute)
            if loop_count % 60 == 0:
                print(f"[*] {loop_count} readings processed")
                print(f"    V={readings.get('voltage_v', 0):.2f}V, " +
                      f"I={readings.get('current_a', 0):.2f}A, " +
                      f"T={readings.get('temperature_c', 0):.1f}°C")
            
            # Read once per second
            time.sleep(1)
        
        except KeyboardInterrupt:
            print("\n[*] Shutting down...")
            break
        
        except Exception as e:
            print(f"[!] Unexpected error in main loop: {e}")
            time.sleep(5)  # Wait before retrying


if __name__ == '__main__':
    main()
