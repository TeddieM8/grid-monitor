"""
Fault Detection Engine

Detects faults using:
- Rule-based logic (overcurrent, overvoltage, overtemp)
- Statistical methods (z-score anomaly detection)
- Efficiency ratio tracking (actual vs expected)
"""

import statistics
from config import *


class FaultDetector:
    """Detects faults in sensor readings."""
    
    def __init__(self):
        self.overcurrent_samples = 0  # Consecutive overcurrent samples
        self.last_efficiency = None
    
    def detect_overcurrent(self, current_a, threshold=None):
        """
        Detect sustained overcurrent with hold time.
        
        Args:
            current_a: measured current in amps
            threshold: threshold in amps (default from config)
        
        Returns:
            dict with alert info or None
        """
        if threshold is None:
            threshold = OVERCURRENT_A
        
        if current_a > threshold:
            self.overcurrent_samples += 1
            
            # Trip after OVERCURRENT_HOLD consecutive samples
            if self.overcurrent_samples >= OVERCURRENT_HOLD:
                return {
                    'alert_type': 'overcurrent',
                    'severity': 'critical',
                    'message': f'Overcurrent: {current_a:.2f}A > {threshold}A for {self.overcurrent_samples} samples',
                    'value_detected': current_a,
                    'threshold': threshold
                }
        else:
            self.overcurrent_samples = 0
        
        return None
    
    def detect_overvoltage(self, voltage_v, threshold=None):
        """
        Detect overvoltage condition.
        
        Args:
            voltage_v: measured voltage in volts
            threshold: threshold in volts (default from config)
        
        Returns:
            dict with alert or None
        """
        if threshold is None:
            threshold = OVERVOLTAGE_V
        
        if voltage_v > threshold:
            return {
                'alert_type': 'overvoltage',
                'severity': 'warning',
                'message': f'Overvoltage: {voltage_v:.2f}V > {threshold}V',
                'value_detected': voltage_v,
                'threshold': threshold
            }
        
        return None
    
    def detect_undervoltage(self, voltage_v, threshold=None):
        """
        Detect undervoltage condition.
        
        Args:
            voltage_v: measured voltage in volts
            threshold: threshold in volts (default from config)
        
        Returns:
            dict with alert or None
        """
        if threshold is None:
            threshold = UNDERVOLTAGE_V
        
        if voltage_v < threshold:
            return {
                'alert_type': 'undervoltage',
                'severity': 'warning',
                'message': f'Undervoltage: {voltage_v:.2f}V < {threshold}V',
                'value_detected': voltage_v,
                'threshold': threshold
            }
        
        return None
    
    def detect_overtemperature(self, temperature_c, threshold=None):
        """
        Detect overtemperature condition.
        
        Args:
            temperature_c: measured temperature in °C
            threshold: threshold in °C (default from config)
        
        Returns:
            dict with alert or None
        """
        if threshold is None:
            threshold = OVERTEMP_C
        
        if temperature_c > threshold:
            return {
                'alert_type': 'overtemp',
                'severity': 'warning',
                'message': f'Overtemperature: {temperature_c:.1f}°C > {threshold}°C',
                'value_detected': temperature_c,
                'threshold': threshold
            }
        
        return None
    
    def detect_efficiency_drop(self, actual_power, expected_power, threshold=0.85):
        """
        Detect efficiency degradation.
        
        Args:
            actual_power: measured power in W
            expected_power: modeled power in W
            threshold: minimum acceptable ratio (default 0.85 = 85%)
        
        Returns:
            dict with alert or None
        """
        if expected_power <= 0:
            return None  # Can't evaluate at night
        
        ratio = actual_power / expected_power
        
        if ratio < threshold:
            return {
                'alert_type': 'efficiency_drop',
                'severity': 'warning' if ratio > 0.70 else 'critical',
                'message': f'Efficiency drop: {ratio:.1%} of expected (threshold: {threshold:.1%})',
                'value_detected': ratio,
                'threshold': threshold
            }
        
        return None
    
    def detect_anomaly_zscore(self, readings, window=20, threshold=3.0):
        """
        Detect outliers using z-score (statistical method).
        
        Args:
            readings: list of recent power readings
            window: how many recent samples to use
            threshold: z-score threshold (default 3 sigma)
        
        Returns:
            dict with alert or None
        """
        if len(readings) < window:
            return None  # Not enough data
        
        recent = readings[-window:]
        mean = statistics.mean(recent)
        stdev = statistics.stdev(recent) if len(recent) > 1 else 0
        
        if stdev == 0:
            return None  # No variance
        
        last_value = readings[-1]
        z_score = abs((last_value - mean) / stdev)
        
        if z_score > threshold:
            return {
                'alert_type': 'anomaly',
                'severity': 'warning',
                'message': f'Anomaly detected: z-score={z_score:.1f} (threshold: {threshold})',
                'value_detected': last_value,
                'threshold': threshold
            }
        
        return None
    
    def detect_sensor_failure(self, temperature_c):
        """
        Detect possible sensor failure (temperature stuck at wrong value).
        
        Args:
            temperature_c: measured temperature
        
        Returns:
            dict with alert or None
        """
        # DS18B20 returns 85°C on read failure
        if temperature_c >= 84.5 and temperature_c <= 85.5:
            return {
                'alert_type': 'sensor_failure',
                'severity': 'critical',
                'message': 'Temperature sensor may be stuck or failed (DS18B20 error value)',
                'value_detected': temperature_c,
                'recommendation': 'Check DS18B20 probe connection'
            }
        
        return None
    
    def check_all(self, voltage_v, current_a, temperature_c, 
                  actual_power=None, expected_power=None, 
                  power_history=None):
        """
        Run all fault detection checks.
        
        Args:
            voltage_v: measured voltage
            current_a: measured current
            temperature_c: measured temperature
            actual_power: measured power (optional)
            expected_power: modeled power (optional)
            power_history: list of recent power readings (optional)
        
        Returns:
            list of alerts
        """
        alerts = []
        
        # Rule-based checks
        alert = self.detect_overcurrent(current_a)
        if alert:
            alerts.append(alert)
        
        alert = self.detect_overvoltage(voltage_v)
        if alert:
            alerts.append(alert)
        
        alert = self.detect_undervoltage(voltage_v)
        if alert:
            alerts.append(alert)
        
        alert = self.detect_overtemperature(temperature_c)
        if alert:
            alerts.append(alert)
        
        # Sensor failure
        alert = self.detect_sensor_failure(temperature_c)
        if alert:
            alerts.append(alert)
        
        # Efficiency-based check
        if actual_power is not None and expected_power is not None:
            alert = self.detect_efficiency_drop(actual_power, expected_power)
            if alert:
                alerts.append(alert)
        
        # Statistical anomaly detection
        if power_history and len(power_history) > 5:
            alert = self.detect_anomaly_zscore(power_history)
            if alert:
                alerts.append(alert)
        
        return alerts


if __name__ == '__main__':
    # Example usage
    detector = FaultDetector()
    
    print("Fault Detection Demo\n")
    
    # Test overcurrent detection
    for i in range(5):
        alert = detector.detect_overcurrent(5.5)  # Above 5A threshold
        if alert:
            print(f"Sample {i+1}: {alert['message']}")
    
    # Test efficiency detection
    alert = detector.detect_efficiency_drop(actual_power=8.0, expected_power=10.0)
    if alert:
        print(f"Efficiency: {alert['message']}")
    
    # Test anomaly detection
    power_history = [100, 102, 101, 103, 102, 104, 103, 105, 200]  # Last one is outlier
    alert = detector.detect_anomaly_zscore(power_history)
    if alert:
        print(f"Anomaly: {alert['message']}")
