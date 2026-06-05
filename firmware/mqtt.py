"""
MQTT Client for ESP32

Publishes sensor readings to MQTT broker.

ESP32 Firmware - NOT YET TESTED ON HARDWARE

This is the planned firmware design. 
Once hardware is assembled, this will be:
- Flashed to real ESP32
- Tested against actual sensors
- Debugged and optimized
"""

import network
import ujson
from umqtt.simple import MQTTClient
from config import *


# Global MQTT client
client = None
wifi = None


def connect_wifi():
    """Connect to WiFi network."""
    global wifi
    
    wifi = network.WLAN(network.STA_IF)
    wifi.active(True)
    
    print(f"[*] Connecting to WiFi: {WIFI_SSID}...")
    
    try:
        wifi.connect(WIFI_SSID, WIFI_PASSWORD)
        
        # Wait up to 10 seconds
        for i in range(20):
            if wifi.isconnected():
                ip = wifi.ifconfig()[0]
                print(f"[✓] WiFi connected! IP: {ip}")
                return True
            print(".", end="")
            import time
            time.sleep(0.5)
        
        print("\n[!] WiFi connection timeout")
        return False
    
    except Exception as e:
        print(f"[!] WiFi error: {e}")
        return False


def connect_mqtt():
    """Connect to MQTT broker."""
    global client
    
    try:
        print(f"[*] Connecting to MQTT: {MQTT_BROKER}:{MQTT_PORT}...")
        
        client = MQTTClient(
            client_id=MQTT_CLIENT_ID,
            server=MQTT_BROKER,
            port=MQTT_PORT,
            keepalive=60
        )
        
        client.connect()
        print(f"[✓] MQTT connected")
        return True
    
    except Exception as e:
        print(f"[!] MQTT connection failed: {e}")
        return False


def publish_reading(reading):
    """
    Publish a sensor reading to MQTT.
    
    Args:
        reading: dict with sensor data
    """
    global client
    
    try:
        if not client:
            print("[!] MQTT client not initialized")
            return False
        
        # Convert to JSON
        payload = ujson.dumps(reading)
        
        # Publish
        client.publish(MQTT_TOPIC, payload)
        
        return True
    
    except Exception as e:
        print(f"[!] MQTT publish error: {e}")
        return False


def check_connection():
    """Check if MQTT is still connected."""
    global client
    
    try:
        if client:
            # Send ping to keep alive
            client.ping()
            return True
    except:
        pass
    
    return False


def disconnect_mqtt():
    """Disconnect from MQTT broker."""
    global client
    
    try:
        if client:
            client.disconnect()
            print("[*] MQTT disconnected")
    except:
        pass


if __name__ == '__main__':
    # Test MQTT
    if connect_wifi():
        if connect_mqtt():
            # Publish test reading
            test_reading = {
                'ts': '2025-01-31T14:32:15Z',
                'device_id': 'esp32-test',
                'voltage_v': 12.1,
                'current_a': 1.2,
                'temperature_c': 28.5,
                'power_w': 14.5
            }
            
            if publish_reading(test_reading):
                print("[✓] Test reading published")
            
            disconnect_mqtt()
