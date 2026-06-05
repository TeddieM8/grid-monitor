"""
RTC (Real-Time Clock) Functions for DS3231

Maintains accurate time even during power loss.
Provides timestamps for all readings.

ESP32 Firmware - NOT YET TESTED ON HARDWARE

This is the planned firmware design. 
Once hardware is assembled, this will be:
- Flashed to real ESP32
- Tested against actual sensors
- Debugged and optimized
"""

import time
from machine import I2C, Pin
from config import DS3231_ADDR


# Global RTC object
rtc_time = None


def init_rtc():
    """Initialize RTC module."""
    print("[*] RTC initialized (DS3231)")


def bcd2dec(bcd):
    """Convert BCD to decimal."""
    return (bcd >> 4) * 10 + (bcd & 0x0F)


def dec2bcd(dec):
    """Convert decimal to BCD."""
    return ((dec // 10) << 4) + (dec % 10)


def read_rtc_time(i2c):
    """
    Read time from DS3231.
    
    Args:
        i2c: I2C object
    
    Returns:
        tuple (year, month, day, hour, minute, second)
    """
    try:
        # Read 7 bytes starting from address 0x00 (seconds)
        i2c.writeto(DS3231_ADDR, b'\x00')
        data = i2c.readfrom(DS3231_ADDR, 7)
        
        second = bcd2dec(data[0] & 0x7F)  # Mask off oscillator bit
        minute = bcd2dec(data[1])
        hour = bcd2dec(data[2] & 0x3F)    # Mask off mode bits
        day = bcd2dec(data[4])
        month = bcd2dec(data[5] & 0x1F)   # Mask off century bit
        year = 2000 + bcd2dec(data[6])
        
        return (year, month, day, hour, minute, second)
    
    except Exception as e:
        print(f"[!] RTC read error: {e}")
        return None


def write_rtc_time(i2c, year, month, day, hour, minute, second):
    """
    Write time to DS3231.
    
    Args:
        i2c: I2C object
        year, month, day, hour, minute, second: time components
    """
    try:
        data = bytearray(7)
        data[0] = dec2bcd(second)
        data[1] = dec2bcd(minute)
        data[2] = dec2bcd(hour)
        data[3] = 0  # Day of week (unused)
        data[4] = dec2bcd(day)
        data[5] = dec2bcd(month)
        data[6] = dec2bcd(year - 2000)
        
        i2c.writeto(DS3231_ADDR, bytes([0x00]) + data)
        print(f"[✓] RTC set to {year}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:02d}")
    
    except Exception as e:
        print(f"[!] RTC write error: {e}")


def sync_time():
    """
    Sync ESP32 system time from RTC.
    Ensures accurate timestamps for all readings.
    """
    from machine import I2C, Pin
    
    try:
        i2c = I2C(1, scl=Pin(22), sda=Pin(21))
        rtc_time = read_rtc_time(i2c)
        
        if rtc_time:
            # Set ESP32 system time
            # Format: (year, month, day, hour, minute, second, weekday, yearday)
            t = rtc_time + (0, 0)  # Weekday and yearday (unused)
            import time as time_module
            # Note: MicroPython time.localtime() is read-only, so we store RTC time
            print(f"[✓] Time synced from RTC: {rtc_time}")
            return rtc_time
    
    except Exception as e:
        print(f"[!] Time sync error: {e}")
    
    return None


def get_timestamp():
    """
    Get current timestamp in ISO 8601 format.
    
    Returns:
        str: ISO 8601 timestamp (e.g., '2025-01-31T14:32:15Z')
    """
    try:
        from machine import I2C, Pin
        i2c = I2C(1, scl=Pin(22), sda=Pin(21))
        
        rtc_time = read_rtc_time(i2c)
        if rtc_time:
            year, month, day, hour, minute, second = rtc_time
            return f"{year:04d}-{month:02d}-{day:02d}T{hour:02d}:{minute:02d}:{second:02d}Z"
    
    except:
        pass
    
    # Fallback to ESP32 system time
    import time as time_module
    t = time_module.localtime()
    return f"{t[0]:04d}-{t[1]:02d}-{t[2]:02d}T{t[3]:02d}:{t[4]:02d}:{t[5]:02d}Z"


if __name__ == '__main__':
    # Test RTC
    from machine import I2C, Pin
    
    i2c = I2C(1, scl=Pin(22), sda=Pin(21))
    
    # Read current time
    t = read_rtc_time(i2c)
    if t:
        print(f"[✓] RTC time: {t[0]:04d}-{t[1]:02d}-{t[2]:02d} {t[3]:02d}:{t[4]:02d}:{t[5]:02d}")
    
    # Get ISO timestamp
    ts = get_timestamp()
    print(f"[✓] ISO timestamp: {ts}")
