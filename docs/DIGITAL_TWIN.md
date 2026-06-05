# Digital Twin Engine - Grid Monitor

Physics-based solar farm digital twin that predicts performance and detects faults.

---

## Overview

A **digital twin** is a virtual model that mirrors a physical system in real-time. The Grid Monitor twin:

- **Predicts** expected power output based on irradiance, temperature, and system specs
- **Compares** predicted vs measured power
- **Alerts** when the ratio drops below acceptable thresholds
- **Diagnoses** root causes (soiling, degradation, sensor failure, etc.)

---

## Physics Model

### 1. Irradiance to Power

Solar irradiance is the incident solar energy per unit area (W/m²). On a partly cloudy day, it fluctuates between 0 and 1000 W/m² (standard test conditions, STC).

**Measured input:** BH1750 sensor in lux → converted to W/m²

```
1 lux ≈ 0.0079 W/m²  (for sunlight spectrum)
Irradiance [W/m²] = lux * 0.0079
```

### 2. Panel Temperature Derating

Solar cells lose efficiency as temperature rises. This is the **temperature coefficient**:

```
Temperature coefficient = -0.004 %/°C  (typical for silicon)
Efficiency at temp T = Efficiency_STC * (1 + coeff * (T - 25°C))
```

Example: at 50°C (25°C above STC):
```
Efficiency = 100% * (1 + (-0.004) * 25) = 100% * 0.9 = 90%
```

### 3. Expected Power Output

The fundamental equation:

```
P_expected = P_max * (G/G_ref) * (1 + T_coeff * (T_cell - 25))
```

Where:
- `P_max` = rated power at STC (e.g., 10W)
- `G` = measured irradiance (W/m²)
- `G_ref` = reference irradiance (1000 W/m²)
- `T_coeff` = temperature coefficient (-0.004 %/°C)
- `T_cell` = measured panel temperature (°C)

### 4. String & System Losses

Real systems have losses:

```
P_available = P_expected * (1 - system_losses)
```

System losses include:
- **Wiring losses:** 2–3% (resistance in cables)
- **MPPT inefficiency:** 1–2% (maximum power point tracker)
- **Inverter efficiency:** 95–98% (DC/AC conversion, if applicable)
- **Soiling:** 0-15% (dust, bird droppings, snow)
- **Mismatch:** 0–5% (uneven shading across strings)

---

## Implementation

### Python Digital Twin Class

```python
import math

class SolarDigitalTwin:
    """Virtual solar farm model."""
    
    def __init__(self, panel_specs, system_params):
        """
        Args:
            panel_specs: {
                'pmpp': float,  # Power at max power point (W)
                'voc': float,   # Open circuit voltage (V)
                'isc': float,   # Short circuit current (A)
                'temp_coeff': float  # %/°C (e.g., -0.004)
            }
            system_params: {
                'n_panels': int,
                'n_strings': int,
                'wiring_loss_pct': float,
                'mppt_eff': float,
                'inverter_eff': float
            }
        """
        self.pmpp = panel_specs['pmpp']
        self.temp_coeff = panel_specs['temp_coeff']
        self.n_panels = system_params['n_panels']
        self.n_strings = system_params['n_strings']
        
        # System efficiency losses
        self.system_eff = (
            (1 - system_params.get('wiring_loss_pct', 0.02)) *
            system_params.get('mppt_eff', 0.99) *
            system_params.get('inverter_eff', 0.96)
        )
    
    def temperature_derating(self, temp_c):
        """Calculate efficiency loss due to temperature."""
        delta_t = temp_c - 25  # Difference from STC
        derating = 1 + self.temp_coeff * delta_t
        return max(0, derating)  # Clip to >= 0
    
    def expected_power(self, irradiance_w_m2, panel_temp_c):
        """
        Calculate expected power output at given conditions.
        
        Args:
            irradiance_w_m2: Incident solar irradiance (W/m²)
            panel_temp_c: Panel cell temperature (°C)
        
        Returns:
            Power in watts (single panel or string, depending on config)
        """
        # Irradiance ratio (0 at night, 1 at 1000 W/m² STC)
        g_ratio = irradiance_w_m2 / 1000.0
        
        # Temperature derating
        t_derating = self.temperature_derating(panel_temp_c)
        
        # Single panel power
        p_panel = self.pmpp * g_ratio * t_derating
        
        # Array power (n_panels in series per string, n_strings in parallel)
        p_array = p_panel * self.n_panels * self.n_strings
        
        # Apply system losses
        p_available = p_array * self.system_eff
        
        return p_available
    
    def performance_ratio(self, actual_power_w, expected_power_w):
        """
        Ratio of actual to expected power (0–1).
        
        1.0 = perfect match
        0.9 = 10% below expected (acceptable)
        0.7 = 30% below expected (fault likely)
        """
        if expected_power_w <= 0:
            return 1.0  # Can't evaluate at night or zero irradiance
        return actual_power_w / expected_power_w
    
    def capacity_factor(self, energy_wh, hours):
        """
        Capacity factor = actual energy / (rated power * hours).
        
        Typical values:
        - 15–20%: cloudy climate (UK)
        - 25–30%: temperate with some sun
        - 35–45%: sunny desert
        """
        rated_capacity_wh = self.pmpp * self.n_panels * self.n_strings * hours
        if rated_capacity_wh == 0:
            return 0
        return energy_wh / rated_capacity_wh
```

---

## Fault Diagnosis

When `actual_power < 0.85 * expected_power`, the twin diagnoses the root cause:

### Rule 1: High Temperature

```
If T_panel > 60°C AND PR is low:
  Likely cause: Poor cooling (poor ventilation, dust blocking airflow)
```

### Rule 2: Low Irradiance Mismatch

```
If irradiance < 200 W/m² (dusk/dawn):
  Expected low power, so low PR is normal
  Don't alert
```

### Rule 3: Soiling (Dust, Bird Droppings)

```
If PR drops suddenly (not gradually):
  AND irradiance is high
  AND temperature is normal
  → Likely soiling
  Recommendation: Clean panels
```

### Rule 4: Partial Shading

```
If one panel is shaded but others are in sun:
  - Shaded panel becomes a load (current flows backwards)
  - String voltage drops
  - Overall power drops disproportionately
  → Detect via string voltage mismatch
```

### Rule 5: Sensor Failure

```
If temperature sensor reads 85°C always:
  → Likely sensor stuck or failed
  Recommendation: Check DS18B20 probe connection
```

### Rule 6: Degradation

```
If PR drops gradually over months:
  → Expected ~0.5%/year (silicon aging)
  Beyond 1%/year: → Possible encapsulation failure
```

---

## Example Calculations

### Scenario 1: Perfect Day

```
Conditions:
- Irradiance: 950 W/m²
- Panel temp: 35°C
- Expected power: 10W * (950/1000) * (1 + (-0.004)*(35-25))
               = 10W * 0.95 * (1 - 0.04)
               = 10W * 0.95 * 0.96
               = 9.12W

Measured: 8.9W
Performance ratio: 8.9 / 9.12 = 0.976 (97.6% — excellent)
```

### Scenario 2: Cold Morning

```
Conditions:
- Irradiance: 400 W/m²
- Panel temp: 10°C
- Expected power: 10W * (400/1000) * (1 + (-0.004)*(10-25))
               = 10W * 0.4 * (1 + 0.06)
               = 10W * 0.4 * 1.06
               = 4.24W

Measured: 3.5W
Performance ratio: 3.5 / 4.24 = 0.826 (82.6% — acceptable at low irradiance)
```

### Scenario 3: Soiling Event

```
Day 1 (clean):
- Same conditions as Scenario 1
- Measured: 8.9W
- PR: 0.976

Day 2 (after dust storm):
- Same irradiance & temperature
- Measured: 6.8W (20% less)
- PR: 6.8 / 9.12 = 0.745

Alert: "Performance dropped 23.1% in 24 hours. Check for soiling."
```

---

## Twin Comparison Flow

```
Reading arrives (V, I, T)
    ↓
Calculate actual power: P_actual = V * I
Calculate actual temperature: T_cell = measured_T
Calculate irradiance from BH1750
    ↓
Query digital twin model:
P_expected = f(irradiance, T_cell)
    ↓
Calculate performance ratio:
PR = P_actual / P_expected
    ↓
If PR < 0.85:
  Run diagnostics (rule engine)
  Generate alert
    ↓
Log to database for trending
```

---

## Validation Against Real Data

To validate the twin model, compare predictions vs measured data over 1 week:

```python
import pandas as pd

# Load real data
df = pd.read_csv('readings.csv')

# Calculate expected vs actual
twin = SolarDigitalTwin(specs, params)
df['expected_w'] = df.apply(
    lambda row: twin.expected_power(row['irradiance_w_m2'], row['temp_c']),
    axis=1
)
df['pr'] = df['actual_w'] / df['expected_w']

# Metrics
mape = (abs(df['actual_w'] - df['expected_w']) / df['expected_w']).mean()
print(f"MAPE: {mape:.2%}")  # Typical: 5–10%

# Plot
import matplotlib.pyplot as plt
plt.plot(df['expected_w'], label='Expected')
plt.plot(df['actual_w'], label='Actual')
plt.legend()
plt.show()
```

---

## Tuning the Twin

The twin model is only as good as your assumptions. Tune these:

| Parameter | How to Measure |
|-----------|---------------|
| `pmpp` | Check panel datasheet or measure at STC |
| `temp_coeff` | Datasheet (typically -0.003 to -0.004) |
| `wiring_loss_pct` | Measure voltage drop under load |
| `mppt_eff` | Most modern MPPTs are >99% |
| `inverter_eff` | Check inverter datasheet |
| `irradiance_reference` | Calibrate BH1750 against a reference pyranometer |

---

## References

- **IEC 61724-1:** Photovoltaic system performance monitoring
- **Duffie & Beckman:** "Solar Engineering of Thermal Processes" (standard textbook)
- **NREL PVWatts:** https://pvwatts.nrel.gov/ (reference tool)
- **European Commission:** "Best Practices for Solar Farm Monitoring"

---

**The digital twin transforms raw sensor data into engineering insights.**
