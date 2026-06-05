# Hardware Setup Guide - Grid Monitor Sensor Node

## Overview

This guide covers assembling the physical sensor node that measures voltage, current, and temperature, then publishes readings via MQTT to the backend system.

## Bill of Materials

See [BOM.md](BOM.md) for detailed component selection rationale, alternatives, and sourcing strategy.

| Component | Qty | Part # / Description |
|-----------|-----|----------------------|
| ESP32 WROOM-32 dev board | 1 | USB connector, 32 GPIO |
| INA219 current/voltage module | 2 | I²C, 0–26V, ±3.2A |
| DS18B20 waterproof probe | 2 | 1-Wire digital, 1m cable |
| Relay module (3.3V) | 2 | Optocoupler isolated, 10A |
| Power resistor kit | 1 | 4.7Ω, 10Ω, 22Ω (5–10W) |
| Inline fuse holder | 1 | Blade type, 10A rated |
| Assorted fuses | 1 | 1A, 2A, 3A, 5A |
| Breadboard + jumpers | 1 | 830-point, M-M and M-F wires |
| OLED display (0.96") | 1 | I²C, 128×64 |
| JST connectors | 1 | 2-pin, 3-pin, 4-pin set |
| Crocodile clips | 1 | For probe attachment |
| Screw-terminal barrel jack | 2 | 5.5×2.1mm |
| 4.7kΩ resistor | 1 | DS18B20 pull-up |

## Block Diagram

```
12V DC Supply
      ↓
  [Fuse Holder]
      ↓
  [Relay Contact]  ← driven by ESP32 GPIO
      ↓
  [Load Resistors]
   (4.7Ω/10Ω/22Ω)
      ↓
 [INA219 Module]  ← measures V & I
      ↓
   Ground ←───────────────┐
                          │
┌──────────────────────────────────────────┐
│          ESP32 Microcontroller           │
├──────────────────────────────────────────┤
│ GPIO23 ──→ Relay input (active high)     │
│ GND ─────→ Common ground                 │
│ 5V ──────→ Power (USB or boost conv.)    │
│           (keep <600mA)                  │
│                                          │
│ I²C (GPIO21=SDA, GPIO22=SCL):            │
│  ├─ INA219 #1 (0x40)  ← bus voltage      │
│  ├─ INA219 #2 (0x41)  ← load current     │
│  ├─ DS3231 RTC        ← timestamps       │
│  └─ OLED display      ← local readout    │
│                                          │
│ 1-Wire (GPIO4):                          │
│  ├─ DS18B20 probe #1  ← panel temp       │
│  └─ DS18B20 probe #2  ← ambient temp     │
│                                          │
│ UART / SPI:                              │
│  └─ MicroSD module    ← local buffer     │
│                                          │
│ WiFi (built-in):                         │
│  └─ MQTT Publisher    → broker           │
└──────────────────────────────────────────┘
```

## Wiring (Schematic)

### Power & Protection Section

```
+12V ─────[FUSE 3A]─────┬────────────────── Load +
                        │
                    [Relay Contact]
                  (NO = normally open)
                        │
                      GND ─────────────────── Load -
```

### Current Measurement

```
Load +12V ────────┬──[INA219 VIN+]
                  │
           [Shunt Resistor]  (internal to INA219)
                  │
                  └──[INA219 GND] ────────── Load GND
                  
INA219 SDA ─────────────┬── ESP32 GPIO21 (I²C SDA)
INA219 SCL ─────────────┼── ESP32 GPIO22 (I²C SCL)
INA219 GND ─────────────┴── GND (common reference)
```

### Temperature Sensors

```
DS18B20 Probes:
     +5V
      ↓
    [4.7kΩ pull-up]
      ↓
  Data line ──┬──── ESP32 GPIO4 (1-Wire)
              │
    [Probe 1 & 2]
              │
     GND ─────┴────── GND
```

### I²C Bus (Multiple Devices)

```
ESP32 GPIO21 (SDA) ─┬─ INA219 #1 SDA
                    ├─ INA219 #2 SDA
                    ├─ DS3231 RTC SDA
                    └─ OLED display SDA

ESP32 GPIO22 (SCL) ─┬─ INA219 #1 SCL
                    ├─ INA219 #2 SCL
                    ├─ DS3231 RTC SCL
                    └─ OLED display SCL

GND ────────────────┬─ INA219 #1 GND
                    ├─ INA219 #2 GND
                    ├─ DS3231 RTC GND
                    └─ OLED display GND
```

### Relay Driver

```
ESP32 GPIO23 ──→ [Relay Module Input] (active high, 3.3V)
ESP32 GND ────→ [Relay Module GND]
Relay Module VCC → +5V (if relay module powered separately)
```

### OLED Display Connection

```
OLED SDA ────────── ESP32 GPIO21 (I²C SDA)
OLED SCL ────────── ESP32 GPIO22 (I²C SCL)
OLED VCC ────────── +3.3V or +5V (check module specs)
OLED GND ────────── GND
```

## Step-by-Step Assembly

### 1. Check All Components

- [ ] ESP32 has USB connector intact
- [ ] INA219 modules have soldered headers
- [ ] DS18B20 probes have long leads (no cut wires)
- [ ] Relay module has optocoupler chip visible
- [ ] Fuse holder and fuses (3A for backup)

### 2. Prepare the Breadboard

Lay out your 830-point breadboard. Plan:
- **Top section:** power rails (±12V, ±5V, ±3.3V)
- **Left column:** ESP32 (pin mapping handy)
- **Middle:** I²C devices (INA219, RTC, OLED)
- **Right column:** relay driver circuit

### 3. Wire the Power Rails

```
+12V from supply ──→ positive rail (top)
GND from supply ──→ negative rail (bottom)
[5V boost if needed] ──→ +5V rail
+3.3V from ESP32 ──→ +3.3V rail (low current only)
```

### 4. Install the ESP32

- Straddle the center channel (narrow side of breadboard)
- Pin layout visible on the board itself
- Gently press down until it sits flush
- Verify all pins touch the breadboard

### 5. Wire Fuse & Relay for Load Protection

On the breadboard, in series:
```
[12V supply] ──→ [Fuse holder] ──→ [Relay NO contact] ──→ [Load] ──→ [GND]
```

Drive the relay with GPIO23:
```
ESP32 GPIO23 ──→ [Relay module input pin]
ESP32 GND ────→ [Relay module GND]
```

### 6. Wire INA219 Current Sensors

**For bus current (e.g., supply to load):**

```
12V input ──→ INA219 #1 VIN+ 
               ↓ (shunt internal)
               INA219 #1 GND ──→ Load
```

**Address configuration** (use A0 pin):
- INA219 #1: A0 open → address 0x40
- INA219 #2: A0 tied to GND → address 0x41

### 7. Wire I²C Bus (SDA/SCL)

Connect all I²C devices in parallel on GPIO21 (SDA) and GPIO22 (SCL):
- INA219 #1 (0x40)
- INA219 #2 (0x41)
- DS3231 RTC
- OLED display

Use short, twisted wires to minimize noise.

### 8. Wire DS18B20 Temperature Probes

One-wire protocol on GPIO4:

```
+3.3V ──[4.7kΩ pull-up]──┬── GPIO4 (ESP32)
                         │
                    Probe data lines
                         │
GND ─────────────────────┴── GND
```

Probe #1: clipped to power supply output (load temp)
Probe #2: dangling in ambient air

### 9. Connect OLED Display

```
OLED SDA ──→ ESP32 GPIO21 (I²C)
OLED SCL ──→ ESP32 GPIO22 (I²C)
OLED VCC ──→ +3.3V (or +5V if module specifies)
OLED GND ──→ GND
```

### 10. Test Power Before Firmware

**With no firmware loaded:**

1. Connect 12V supply to breadboard
2. Check:
   - [ ] No magic smoke
   - [ ] LEDs on INA219 modules light up
   - [ ] No visible shorts
3. Measure key voltages:
   - +5V rail: 4.8–5.2V
   - +3.3V rail: 3.2–3.4V
   - GND continuity everywhere
4. Disconnect before flashing firmware

### 11. Assemble the Enclosure (Optional)

If 3D-printing a case:
- Model dimensions from component datasheets
- Leave cutouts for USB (programming), OLED, relay connectors
- Add mounting bosses for breadboard/modules
- Ventilation slots for heat dissipation

Print in PLA or PETG. Assembly is glue + friction fit.

## Wiring Checklist

Before powering on:

- [ ] All 12V returns to same GND point
- [ ] All I²C devices share SDA/SCL lines
- [ ] Pull-up resistor (4.7kΩ) on 1-Wire data line
- [ ] Relay driven by 3.3V GPIO (not 5V)
- [ ] Fuse holder in series with load
- [ ] No naked wire touching anything
- [ ] Probes physically mounted (one on load, one ambient)
- [ ] USB cable plugged in (ready for firmware flash)

## Troubleshooting

| Problem | Cause | Fix |
|---------|-------|-----|
| ESP32 won't enumerate USB | Broken micro-USB | Try different cable, or different USB port |
| I²C devices not found | Wrong address or bus pins | Check GPIO21/22; verify solder joints |
| INA219 reads 0V/0A | Shunt is external, not connected | Check VIN+/GND continuity |
| Temperature reads 85°C always | 1-Wire not pulling low | Check 4.7kΩ resistor value and GPIO4 |
| Relay won't click | GPIO23 not set high | Check firmware, GPIO mode, relay VCC |
| OLED stays blank | Wrong I²C address | Scan bus from firmware; check datasheet |

See [FIRMWARE.md](./FIRMWARE.md) for software troubleshooting.

## Next Steps

1. **Flash firmware** to ESP32 (see [FIRMWARE.md](./FIRMWARE.md))
2. **Start the collector** on Raspberry Pi or local machine
3. **Start the simulator** to test data flow without real sensors
4. **Open the dashboard** and watch live readings
5. **Trigger a fault:** vary the load resistors and watch alerts fire

---

**Safety notes:**
- Always use a current-limited bench PSU during development
- Do not connect mains voltage (stay <30V DC)
- Fuse is your backup protection — never bypass it
- Check relay contacts for wear after repeated trips
