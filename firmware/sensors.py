"""
Sensor Reading Functions for ESP32

Reads from:
- INA219 (voltage & current via I²C)
- DS18B20 (temperature via 1-Wire)
- DS3231 RTC (timestamp via I²C)

ESP32 Firmware - NOT YET TESTED ON HARDWARE

This is the planned firmware design. 
Once hardware is assembled, this will be:
- Flashed to real ESP32
- Tested against actual sensors
- Debugged and optimized
"""

from machine import I2C, Pin
import time
from config import *


# I²C and 1-Wire pins
i2c = None
ds_pin = None


def init_sensors():
    """Initialize all sensors."""
    global i2c, ds_pin
    
    print("[*] Initializing I²C bus...")
    i2c = I2C(1, scl=Pin(22), sda=Pin(21), freq=100000)
    
    print("[*] Initializing 1-Wire bus...")
    ds_pin = Pin(4, Pin.IN, Pin.PULL_UP)
    
    print("[*] Scanning I²C devices...")
    devices = i2c.scan()
    if devices:
        print(f"    Found {len(devices)} I²C device(s): {[hex(d) for d in devices]}")
    else:
        print("    [!] No I²C devices found!")
    
    print("[*] Sensors initialized")


def read_ina219(address=INA219_ADDR_1):
    """
    Read voltage and current from INA219.
    
    Args:
        address: I²C address (0x40 or 0x41)
    
    Returns:
        dict with voltage_v and current_a
    """
    try:
        # INA219 registers
        CONFIG_REG = 0x00
        SHUNT_REG = 0x01
        BUS_REG = 0x02
        POWER_REG = 0x03
        CURRENT_REG = 0x04
        
        # Read bus voltage (register 0x02, 2 bytes)
        i2c.writeto(address, b'\x02')
        bus_data = i2c.readfrom(address, 2)
        bus_raw = (bus_data[0] << 8) | bus_data[1]
        voltage_v = (bus_raw >> 3) * 0.004  # 4mV per LSB
        
        # Read current (register 0x04, 2 bytes)
        i2c.writeto(address, b'\x04')
        current_data = i2c.readfrom(address, 2)
        current_raw = (current_data[0] << 8) | current_data[1]
        
        # INA219 returns current in 1mA steps per LSB
        # Assumes calibration for 0.1Ω shunt
        current_a = current_raw * 0.001
        
        return {
            'voltage_v': voltage_v,
            'current_a': current_a
        }
    
    except Exception as e:
        print(f"[!] INA219 read error: {e}")
        return None


def read_ds18b20():
    """
    Read temperature from DS18B20 on 1-Wire.
    
    Returns:
        float, temperature in °C
    """
    try:
        import onewire
        import ds18x20
        
        ow = onewire.OneWire(ds_pin)
        sensors = ds18x20.DS18X20(ow)
        
        # Trigger temperature conversion
        sensors.convert_temp()
        time.sleep(0.75)  # Wait for conversion
        
        # Read first sensor
        for rom in ow.scan():
            temp_c = sensors.read_temp(rom)
            return temp_c
        
        return None
    
    except Exception as e:
        print(f"[!] DS18B20 read error: {e}")
        return 85.0  # Return error code


def read_rtc_time():
    """
    Read time from DS3231 RTC.
    
    Returns:
        tuple (year, month, day, hour, minute, second)
    """
    try:
        # DS3231 time register at 0x00
        i2c.writeto(DS3231_ADDR, b'\x00')
        data = i2c.readfrom(DS3231_ADDR, 7)
        
        # BCD to decimal conversion
        second = bcd2dec(data[0])
        minute = bcd2dec(data[1])
        hour = bcd2dec(data[2])
        day = bcd2dec(data[4])
        month = bcd2dec(data[5])
        year = 2000 + bcd2dec(data[6])
        
        return (year, month, day, hour, minute, second)
    
    except Exception as e:
        print(f"[!] RTC read error: {e}")
        return None


def bcd2dec(bcd):
    """Convert BCD to decimal."""
    return (bcd >> 4) * 10 + (bcd & 0x0F)


def read_all_sensors():
    """
    Read all sensors and return combined data.
    
    Returns:
        dict with voltage_v, current_a, temperature_c, power_w
    """
    try:
        data = {}
        
        # Read voltage & current from INA219
        ina_data = read_ina219(INA219_ADDR_1)
        if ina_data:
            data['voltage_v'] = ina_data['voltage_v']
            data['current_a'] = ina_data['current_a']
            data['power_w'] = ina_data['voltage_v'] * ina_data['current_a']
        else:
            print("[!] INA219 failed")
            return None
        
        # Read temperature from DS18B20
        temp = read_ds18b20()
        if temp is not None:
            data['temperature_c'] = temp
        else:
            print("[!] DS18B20 failed")
            return None
        
        return data
    
    except Exception as e:
        print(f"[!] read_all_sensors error: {e}")
        return None


if __name__ == '__main__':
    # Test sensors
    init_sensors()
    
    readings = read_all_sensors()
    if readings:
        print(f"V={readings['voltage_v']:.2f}V, I={readings['current_a']:.2f}A, P={readings['power_w']:.1f}W, T={readings['temperature_c']:.1f}°C")
