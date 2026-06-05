"""
Digital Twin Engine

Calculates expected power output based on irradiance and temperature,
compares against measured power, and generates performance metrics.
"""

class SolarDigitalTwin:
    """Virtual solar panel model."""
    
    def __init__(self, panel_specs, system_params=None):
        """
        Initialize the digital twin.
        
        Args:
            panel_specs: dict with keys:
                - pmpp: float, power at max power point (W)
                - voc: float, open circuit voltage (V)
                - isc: float, short circuit current (A)
                - temp_coeff: float, temperature coefficient (%/°C, typically -0.004)
            
            system_params: dict with keys (optional):
                - n_panels: int, number of panels
                - n_strings: int, number of strings
                - wiring_loss_pct: float, wiring losses (default 0.02)
                - mppt_eff: float, MPPT efficiency (default 0.99)
                - inverter_eff: float, inverter efficiency (default 0.96)
        """
        self.pmpp = panel_specs['pmpp']
        self.voc = panel_specs.get('voc', 18.0)
        self.isc = panel_specs.get('isc', 0.6)
        self.temp_coeff = panel_specs.get('temp_coeff', -0.004)
        
        # System parameters
        if system_params is None:
            system_params = {}
        
        self.n_panels = system_params.get('n_panels', 1)
        self.n_strings = system_params.get('n_strings', 1)
        
        # System efficiency (multiplicative losses)
        self.system_eff = (
            (1 - system_params.get('wiring_loss_pct', 0.02)) *
            system_params.get('mppt_eff', 0.99) *
            system_params.get('inverter_eff', 0.96)
        )
    
    def temperature_derating(self, temp_c):
        """
        Calculate efficiency derating due to temperature.
        
        Args:
            temp_c: float, cell temperature in °C
        
        Returns:
            float, derating factor (0-1, where 1 is no loss)
        """
        delta_t = temp_c - 25  # Difference from STC (25°C)
        derating = 1 + self.temp_coeff * delta_t
        return max(0, derating)  # Clip to >= 0
    
    def expected_power(self, irradiance_w_m2, panel_temp_c):
        """
        Calculate expected power output at given conditions.
        
        Args:
            irradiance_w_m2: float, incident solar irradiance (W/m²)
            panel_temp_c: float, panel cell temperature (°C)
        
        Returns:
            float, expected power in watts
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
        
        return max(0, p_available)  # Clip to >= 0
    
    def performance_ratio(self, actual_power_w, expected_power_w):
        """
        Calculate performance ratio (actual / expected).
        
        Args:
            actual_power_w: float, measured power (W)
            expected_power_w: float, modeled power (W)
        
        Returns:
            float, performance ratio (0-1, ideally ~0.95)
            
        Interpretation:
            - 1.0 = perfect match
            - 0.9 = 10% below expected (acceptable)
            - 0.7 = 30% below expected (fault likely)
        """
        if expected_power_w <= 0:
            return 1.0  # Can't evaluate at night or zero irradiance
        return actual_power_w / expected_power_w
    
    def capacity_factor(self, energy_wh, hours):
        """
        Calculate capacity factor = actual energy / (rated power * hours).
        
        Args:
            energy_wh: float, total energy in Wh
            hours: float, time period in hours
        
        Returns:
            float, capacity factor (0-1)
            
        Typical values:
            - 0.15-0.20: cloudy climate (UK)
            - 0.25-0.30: temperate with sun
            - 0.35-0.45: sunny desert
        """
        rated_capacity_wh = self.pmpp * self.n_panels * self.n_strings * hours
        if rated_capacity_wh == 0:
            return 0
        return energy_wh / rated_capacity_wh
    
    def diagnose_fault(self, actual_power_w, expected_power_w, 
                      temp_c, irradiance_w_m2):
        """
        Diagnose likely fault based on performance metrics.
        
        Args:
            actual_power_w: float, measured power
            expected_power_w: float, modeled power
            temp_c: float, temperature
            irradiance_w_m2: float, irradiance
        
        Returns:
            dict with diagnosis info
        """
        pr = self.performance_ratio(actual_power_w, expected_power_w)
        
        diagnosis = {
            'performance_ratio': pr,
            'fault_detected': pr < 0.85,
            'likely_causes': []
        }
        
        # Rule 1: Low irradiance (dusk/dawn) - normal low output
        if irradiance_w_m2 < 200:
            diagnosis['likely_causes'].append('Low irradiance (dawn/dusk) - normal low output')
        
        # Rule 2: High temperature
        elif temp_c > 60 and pr < 0.85:
            diagnosis['likely_causes'].append('High temperature - poor cooling or ventilation')
        
        # Rule 3: Soiling (sudden drop)
        elif pr < 0.80 and irradiance_w_m2 > 800 and temp_c < 50:
            diagnosis['likely_causes'].append('Possible soiling (dust, bird droppings)')
            diagnosis['recommendation'] = 'Clean panels'
        
        # Rule 4: Partial shading
        elif pr < 0.70:
            diagnosis['likely_causes'].append('Possible partial shading or string failure')
            diagnosis['recommendation'] = 'Check for obstructions or disconnected string'
        
        # Rule 5: Sensor failure
        elif temp_c > 80:
            diagnosis['likely_causes'].append('Temperature sensor may be stuck or failed')
            diagnosis['recommendation'] = 'Check DS18B20 probe connection'
        
        else:
            diagnosis['likely_causes'].append('Minor efficiency loss (within tolerance)')
        
        return diagnosis


# Example usage
if __name__ == '__main__':
    # Create a 10W panel with typical specs
    specs = {
        'pmpp': 10.0,      # 10W rated
        'voc': 18.0,       # Open circuit voltage
        'isc': 0.6,        # Short circuit current
        'temp_coeff': -0.004  # -0.4% per °C
    }
    
    twin = SolarDigitalTwin(specs)
    
    # Test case: Perfect conditions
    expected = twin.expected_power(irradiance_w_m2=1000, panel_temp_c=25)
    print(f"Expected power at STC: {expected:.2f}W")
    
    # Test case: Hot panel
    expected_hot = twin.expected_power(irradiance_w_m2=1000, panel_temp_c=50)
    print(f"Expected power at 50°C: {expected_hot:.2f}W (derating: {expected_hot/expected:.2%})")
    
    # Test case: Performance ratio
    actual = 9.0  # Measured 9W (slightly below expected due to losses)
    pr = twin.performance_ratio(actual, expected)
    print(f"Performance ratio: {pr:.2%}")
    
    # Test case: Diagnosis
    diagnosis = twin.diagnose_fault(actual, expected, 50, 1000)
    print(f"Diagnosis: {diagnosis}")
