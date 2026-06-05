"""
SD Card Buffering

Stores readings to SD card when WiFi/MQTT unavailable.
Automatically flushes to backend on reconnection.

ESP32 Firmware - NOT YET TESTED ON HARDWARE

This is the planned firmware design. 
Once hardware is assembled, this will be:
- Flashed to real ESP32
- Tested against actual sensors
- Debugged and optimized
"""

import ujson
import os
from config import SDCARD_PATH


def init_sdcard():
    """Initialize SD card and create buffer file."""
    try:
        import machine
        import sdcard
        
        # SPI pins: CLK=18, MOSI=23, MISO=19, CS=5
        spi = machine.SPI(1, baudrate=25000000, polarity=0, phase=0)
        sd = sdcard.SDCard(spi, machine.Pin(5))
        
        # Mount SD card
        os.mount(sd, '/sd')
        print("[✓] SD card mounted at /sd")
        
        # Create buffer directory
        try:
            os.mkdir('/sd/buffer')
        except:
            pass  # Already exists
        
        return True
    
    except Exception as e:
        print(f"[!] SD card initialization failed: {e}")
        return False


def save_to_buffer(reading):
    """
    Save a reading to SD card buffer file.
    
    Args:
        reading: dict with sensor data
    """
    try:
        buffer_file = f'{SDCARD_PATH}/buffer.jsonl'
        
        # Append reading as JSON line
        with open(buffer_file, 'a') as f:
            f.write(ujson.dumps(reading) + '\n')
        
        return True
    
    except Exception as e:
        print(f"[!] SD card write error: {e}")
        return False


def get_buffer_count():
    """Get number of readings in buffer."""
    try:
        buffer_file = f'{SDCARD_PATH}/buffer.jsonl'
        count = 0
        
        with open(buffer_file, 'r') as f:
            for line in f:
                if line.strip():
                    count += 1
        
        return count
    
    except:
        return 0


def read_buffer(limit=100):
    """
    Read buffered readings from SD card.
    
    Args:
        limit: maximum number of readings to return
    
    Returns:
        list of dicts
    """
    try:
        buffer_file = f'{SDCARD_PATH}/buffer.jsonl'
        readings = []
        
        with open(buffer_file, 'r') as f:
            for i, line in enumerate(f):
                if i >= limit:
                    break
                if line.strip():
                    try:
                        reading = ujson.loads(line)
                        readings.append(reading)
                    except:
                        pass  # Skip malformed lines
        
        return readings
    
    except Exception as e:
        print(f"[!] SD card read error: {e}")
        return []


def flush_buffer(db_connection=None):
    """
    Flush buffered readings to backend database.
    
    Args:
        db_connection: optional database connection object
    
    Returns:
        int, number of readings flushed
    """
    try:
        readings = read_buffer(limit=1000)
        
        if not readings:
            return 0
        
        # If database connection provided, write directly
        if db_connection:
            for reading in readings:
                try:
                    db_connection.insert_reading(reading)
                except:
                    pass
        
        # Clear buffer file
        buffer_file = f'{SDCARD_PATH}/buffer.jsonl'
        with open(buffer_file, 'w') as f:
            f.write('')  # Truncate
        
        print(f"[✓] Flushed {len(readings)} readings from buffer")
        return len(readings)
    
    except Exception as e:
        print(f"[!] Buffer flush error: {e}")
        return 0


def clear_buffer():
    """Clear all buffered readings."""
    try:
        buffer_file = f'{SDCARD_PATH}/buffer.jsonl'
        with open(buffer_file, 'w') as f:
            f.write('')
        
        print("[✓] Buffer cleared")
        return True
    
    except Exception as e:
        print(f"[!] Clear buffer error: {e}")
        return False


if __name__ == '__main__':
    # Test SD card
    if init_sdcard():
        # Test write
        test_reading = {
            'ts': '2025-01-31T14:32:15Z',
            'voltage_v': 12.1,
            'current_a': 1.2,
            'temperature_c': 28.5,
            'power_w': 14.5
        }
        
        if save_to_buffer(test_reading):
            print("[✓] Reading buffered")
        
        # Test read
        readings = read_buffer(limit=5)
        print(f"[✓] Buffer contains {len(readings)} readings")
