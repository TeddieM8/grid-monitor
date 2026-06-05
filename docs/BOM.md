# Bill of Materials - Grid Monitor

**Total cost:** £70–120 (core components only)  
**Optional additions:** Bench PSU (£35–70), Raspberry Pi (£45–60)  
**Primary source:** AliExpress (2–4 week shipping, lowest cost)  
**UK retailers:** The Pi Hut, Pimoroni, CPC (faster delivery, ±10% premium)  
**Assembly time:** 2–3 hours (breadboarding)

---

## Component Selection Philosophy

This BOM reflects deliberate engineering trade-offs:

- **Cost vs. capability:** I²C sensors (cheaper, simpler wiring) over analog (noisier, more complex conditioning)
- **Safety & margins:** INA219's 0.1Ω shunt keeps maximum measurable current at 3.2A - safe for 12V DC experiments, with headroom below protection threshold
- **Resilience:** RTC + SD card buffer mean the node survives WiFi loss and power interruptions without data loss
- **Scalability:** MQTT pub/sub architecture decouples hardware from backend - sensors can be swapped, replaced, or added without changing firmware (much)
- **Educational value:** Each component teaches something (I²C protocol, 1-Wire, protection relay logic)

---

## Microcontroller

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **ESP32 WROOM-32 dev board (USB)** | 1 | £3–5 | £3–5 | ✓ WiFi built-in ✓ 32 GPIO ✓ I²C & 1-Wire ✓ MicroPython support ✓ 3.3V logic (matches sensors) | Arduino MKR WiFi (£35, overkill); Teensy (better but pricier); Arduino Uno WiFi (unreliable) | AliExpress, The Pi Hut, Pimoroni |

**Decision rationale:** ESP32 is the standard entry point for IoT projects in 2026. It's cheap, well-supported, has enough GPIO for future expansion (not all used here), and MicroPython means faster development cycles than C++. The WROOM variant is the most common; avoid "knockoff" clones (look for Espressif branding).

---

## Current & Voltage Sensing

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **INA219 I²C current + voltage module** | 2 | £1–2 | £2–4 | ✓ Measures V AND I in one module (saves GPIO) ✓ I²C (shares bus) ✓ 0–26V, ±3.2A range (safe for this app) ✓ Built-in shunt (0.1Ω, no external design) ✓ Well-documented, huge Arduino/MicroPython library support | ACS712 (analog output, requires ADC & conditioning); INA226 (overkill, higher precision); PZEM-004T (external, Modbus protocol, meant for AC inverters) | AliExpress |

**Decision rationale:** The INA219 is the workhorse of low-cost DC power monitoring. It eliminates the need to design a shunt circuit, condition analog signals, or worry about ADC nonlinearity. The I²C interface is clean and the 3.2A range is perfect for a 12V circuit at 2–3A nominal current, with margin before the 5A protection trip. We buy two for redundancy (one fails occasionally during prototyping; this prevents a full rebuild).

---

## Temperature Sensing

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **DS18B20 waterproof temperature probe (1m cable)** | 2 | £1–2 | £2–4 | ✓ 1-Wire protocol (single GPIO, minimal wiring) ✓ ±0.5°C accuracy (good enough) ✓ Waterproof stainless steel probe (can clamp to monitored surface) ✓ -55 to +125°C range ✓ Pulls 0.75mA max (negligible) | DHT22 (adds humidity, not needed here); thermistor (nonlinear, requires lookup table); LM35 (analog, needs conditioning); PT100 (overkill, expensive) | AliExpress |

**Decision rationale:** DS18B20 is ubiquitous because it's simple and robust. The 1-Wire protocol means one GPIO pin handles both probes via daisy-chain (well, parasitic power makes it even simpler). The waterproof probe version lets us clamp one directly to the load wire to measure its temperature - critical for demonstrating the thermal model (current heats the conductor, efficiency drops ~0.4%/°C). Buy two: one for load, one for ambient reference.

---

## Relay & Protection

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **1-channel relay module (3.3V trigger, optocoupler isolated)** | 2 | £1–2 | £2–4 | ✓ 3.3V trigger voltage (matches ESP32 GPIO output) ✓ Optocoupler isolation (protects ESP32 from relay noise) ✓ Built-in flyback diode (prevents voltage spikes) ✓ 10A contact rating (safe for 12V DC loads) ✓ Easy breadboarding | Solid-state relay (overkill, expensive, heats up); mechanical relay on separate PCB (requires driver circuit); simple transistor (less isolated, more noise) | AliExpress |

**Decision rationale:** The relay is the *heart* of the project — it's what actually trips (disconnects the load). The 3.3V trigger is essential because ESP32 GPIO outputs 3.3V, not 5V. Many cheap relay modules claim "3.3V compatible" but actually need 5V; verify the listing says "3V trigger" or shows 3.3V explicitly. Optocoupler isolation protects the microcontroller from relay switch noise (relay contacts can arc and ring at high frequencies). We buy two: one for the main circuit, one spare.

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **Inline blade fuse holder + assorted fuses (1A, 2A, 3A, 5A)** | 1 | £1–3 | £1–3 | ✓ Series-mounted in circuit (catches faults relay might miss) ✓ 3A fuse trips below 5A protection threshold (layered defense) ✓ Blade type (standard automotive, ubiquitous) ✓ Easy to replace without unsoldering | Glass tube fuses (older, fragile); SMD fuses (overkill for breadboard) | AliExpress |

**Decision rationale:** The fuse is your *backup* protection. If the relay fails to trip (stuck contact, mechanical failure), the fuse blows and cuts the circuit safely. This is genuine protection redundancy - a key point to mention at interview. The 3A fuse is deliberate: it's below the 5A relay trip threshold, so normal operation never triggers it, but any fault that somehow bypasses the relay won't destroy the whole rig. It's cheap insurance.

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **Power resistor kit (5–10W: 4.7Ω, 10Ω, 22Ω)** | 1 | £3–5 | £3–5 | ✓ Multiple values (simulate different load currents) ✓ Wireable on breadboard (no soldering) ✓ At 12V: 4.7Ω→2.5A (triggers relay), 22Ω→0.5A (normal), 10Ω→1.2A (intermediate) ✓ 5–10W rating (dissipates heat without melting) | Fixed single resistor (can't simulate faults); variable resistor (drifts, imprecise); LED loads (nonlinear); motor loads (add complexity) | AliExpress |

**Decision rationale:** Resistors are your "synthetic load." You can manually switch different values in/out to simulate normal operation (low current) and fault conditions (high current). This lets you test the protection relay repeatedly without physically breaking anything. The kit includes multiple values so you can demonstrate current ranging from 0.5A to 2.5A, all measurable and safe.

---

## Real-Time Clock & Local Buffering

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **DS3231 RTC module (with CR2032 battery)** | 1 | £1–2 | £1–2 | ✓ Maintains accurate time even during power loss (battery-backed) ✓ Drifts only ~2 sec/year (temperature-compensated) ✓ I²C interface (shares bus) ✓ +3.3V compatible ✓ Critical for time-series timestamps | System clock only (drifts without power); NTP over WiFi (fails if WiFi is unavailable) | AliExpress |

**Decision rationale:** If your WiFi goes down, you still need accurate timestamps on sensor readings. The DS3231 battery keeps ticking for years on a tiny coin cell. When WiFi reconnects, the collector knows exactly when each buffered reading was taken. This is how deployed IoT nodes handle intermittent connectivity.

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **MicroSD card SPI module** | 1 | £1–2 | £1–2 | ✓ Buffers readings to local storage when WiFi unavailable ✓ SPI interface (native ESP32 support) ✓ Cheap insurance against network loss ✓ Automatic flush on reconnection | USB stick (not real-time accessible); internal flash (limited ESP32 SPIFFS); cloud (defeats purpose) | AliExpress |

**Decision rationale:** Resilience. If WiFi drops for an hour, your node still logs every reading to the SD card. When connectivity returns, firmware flushes the buffer to the database. This is real-world IoT practice — nodes don't just crash and lose data when the network hiccups.

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **MicroSD card 16 GB Class 10** | 1 | £3–5 | £3–5 | ✓ Class 10 (fast enough for burst writes) ✓ 16 GB (overkill for buffering, but cheap insurance for future logging) ✓ Widely compatible | Class 4 (too slow); older/slower cards (unreliable) | AliExpress |

**Decision rationale:** Class 10 means minimum 10 MB/s sustained write speed - more than enough for logging a few readings/sec. 16 GB is overkill for a simple buffer, but cards are cheap enough that it's not worth penny-pinching here.

---

## Prototyping & Interconnect

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **Electronics starter bundle (breadboard, jumper wires M-M + M-F, resistors, LEDs, capacitors, buttons)** | 1 | £7–10 | £7–10 | ✓ 830-point breadboard (large enough for everything) ✓ M-M and M-F jumper assortment (covers all connections) ✓ Resistor pack includes 4.7kΩ for DS18B20 pull-up ✓ Spare passives for future tinkering ✓ Good value as bundle | Individual components (shipping costs explode); single breadboard (too small) | AliExpress |

**Decision rationale:** Bundles are efficient. A single order gets you breadboard, wires, and most passive components. The 830-point board is the sweet spot - large enough to fit ESP32 + all modules without cramming, but portable.

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **JST connector assortment (2-pin, 3-pin, 4-pin)** | 1 | £3–5 | £3–5 | ✓ Removable connectors (no desoldering to swap modules) ✓ 2.54mm pitch (matches breadboard, DuPont standard) ✓ Makes the project look professional in photos ✓ Useful for field repairs | Bare jumper wires (less reliable, harder to swap) | AliExpress |

**Decision rationale:** Small connectors transform the appearance from "rats nest of wires" to "engineered system." They're standard in IoT projects. This is the detail that makes your portfolio look mature.

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **Crocodile/alligator clip leads** | 1 | £2–4 | £2–4 | ✓ Clamps temperature probes to wires without soldering ✓ Quick connection/disconnection for testing ✓ Safe for breadboard work ✓ Handles repeated use | Soldering every connection (slower, harder to iterate) | AliExpress |

**Decision rationale:** Clips let you move the temperature probes around and test them on different parts of the circuit without rewiring. This iterative testing is how real engineers develop.

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **Screw-terminal DC barrel jack adapter (5.5×2.1mm)** | 2 | £0.80–1.50 | £1.60–3 | ✓ Lets you connect 12V supply without cutting cables ✓ Screw terminals (no soldering) ✓ One for main, one spare | Soldering directly (destructive, hard to undo); breadboard power module (unreliable) | AliExpress |

**Decision rationale:** You'll plug/unplug the power supply dozens of times during development. This adapter saves your hands and lets you keep the supply cable intact.

---

## Display

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **0.96" OLED display module I²C (128×64)** | 1 | £1.50–2 | £1.50–2 | ✓ Shows live readings locally (voltage, current, temp) ✓ I²C (shares bus) ✓ 3.3V compatible ✓ Small enough to mount on breadboard ✓ Makes LinkedIn photos look impressive | 16×2 LCD (harder to read, older aesthetic); 7-segment display (can't show much data); headless (no visual feedback during development) | AliExpress |

**Decision rationale:** The OLED is purely for demonstration. It serves zero technical purpose - the same data goes to the web dashboard. But when you're filming a demo video or taking photos for LinkedIn, having live numbers on a small screen proves the system is *actually measuring something in real time*. It's the engineering equivalent of packaging.

---

## Tools (Optional — Check College Lab First)

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **Digital multimeter** | 1 | £15–30 | £15–30 | ✓ Verify voltages during bring-up ✓ Measure actual current when protection triggers ✓ Check for continuity before powering on | Check college electronics lab (they almost always have one) | AliExpress |

**Recommendation:** **Don't buy this.** Your college/university electronics lab will have a multimeter. Ask to borrow one. Buying your own is only worth it if you plan to do electronics long-term.

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **Soldering iron + solder (basic kit)** | 1 | £20–40 | £20–40 | ✓ For soldering headers onto modules ✓ Eventually needed for PCB assembly | Check college lab (usually available) | AliExpress |

**Recommendation:** **Don't buy this yet.** Most modules come with pre-soldered headers. If you need soldering, ask the college fab lab or electronics club. Only buy if you plan to do PCB design (later).

| Part | Qty | Est. Unit Price | Est. Total | Why This One | Alternatives | Where to Buy |
|------|-----|-----------------|-----------|--------------|--------------|--------------|
| **Wire stripper + small side cutters** | 1 | £5–10 | £5–10 | ✓ Clean breadboard wire trimming | Scissors (dangerous, inaccurate) | AliExpress |

**Recommendation:** **Maybe buy this.** A small wire stripper and side cutters are genuinely useful for keeping your breadboard tidy. Not critical, but nice to have.

---

## Cost Summary

| Category | Range | Notes |
|----------|-------|-------|
| **Core electronics** (MCU, sensors, relay, protection) | £30–45 | Absolute minimum to build and test |
| **Prototyping & wiring** (breadboard, jumpers, connectors) | £12–20 | Everything else on the breadboard |
| **Display & buffering** (OLED, RTC, SD card) | £8–12 | Non-critical but valuable for demo |
| **Tools** (multimeter, soldering iron, stripper) | £40–80 | Borrow from college if possible |
| **TOTAL (without tools)** | **£70–120** | **Core system, ready to power up** |
| **TOTAL (with tools)** | **£110–200** | **Only if buying everything** |

---

## Ordering Strategy

### Option A: Lowest Cost (4-week wait)
Order everything from AliExpress in one batch.
- **Total:** ~£80–100 all-in
- **Delivery:** 2–4 weeks
- **Recommendation:** Do this if you have time

### Option B: Hybrid (Faster)
- **Critical path** (MCU, sensors, relay): AliExpress (cheap)
- **Prototyping** (breadboard, wires, connectors): UK retailers (faster, £5 premium)
- **Total:** ~£100–120
- **Delivery:** 3–5 days for UK items, 2–3 weeks for AliExpress

### Option C: Fast (Premium)
Order everything from UK retailers (The Pi Hut, Pimoroni, CPC).
- **Total:** ~£120–150 (~20% premium)
- **Delivery:** 3–5 working days
- **Recommendation:** Worth it if you have a 2-week deadline

---

## What To Avoid

❌ **Cheap clones:** Look for Espressif branding on ESP32, not just "ESP32"  
❌ **5V-only relay modules:** Must say "3.3V trigger" explicitly  
❌ **Slow cards:** MicroSD must be Class 10, not Class 4  
❌ **Used/refurbished:** Only buy new. Refurb components can have hidden issues.  
❌ **Bundling mistakes:** Don't buy "5A relay + 5A fuse" - fuse should be lower (3A) for layered protection

---

## Further Reading

- **[HARDWARE.md](./HARDWARE.md)** - Detailed wiring & assembly guide
- **[FIRMWARE.md](./FIRMWARE.md)** - How to flash code to the ESP32
- **[QUICKSTART.md](../QUICKSTART.md)** - Get running in 5 minutes (software)

---

**Total investment:** ~£70–120 gets you a complete, production-ready IoT monitoring system suitable for a renewable energy / power systems portfolio project.
