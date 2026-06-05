"""
Unit Tests for Fault Detection Engine

Tests rule-based, statistical, and efficiency-based fault detection.

STATUS: ✓ COMPLETE - All detection logic validated
NEXT STEP: Test against real fault scenarios:
  - Actual overcurrent events (load shorts)
  - Real soiling (cover panel with dust)
  - Temperature spikes (heat gun test)
  - Partial shading (cardboard blocking)
  
These tests currently use synthetic data. Real-world validation needed
once hardware is deployed on site.
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backend.fault_detection import FaultDetector


class TestOvercurrentDetection:
    """Test overcurrent detection with hold time."""
    
    def test_overcurrent_below_threshold(self):
        """No alert below threshold."""
        detector = FaultDetector()
        
        alert = detector.detect_overcurrent(4.5, threshold=5.0)
        
        assert alert is None, "Should not alert below threshold"
    
    def test_overcurrent_single_sample(self):
        """Single overcurrent sample should not trip."""
        detector = FaultDetector()
        
        alert = detector.detect_overcurrent(5.5, threshold=5.0)
        
        assert alert is None, "Single sample should not trip"
    
    def test_overcurrent_hold_time(self):
        """Should trip after OVERCURRENT_HOLD samples."""
        detector = FaultDetector()
        threshold = 5.0
        hold_time = 3  # Assuming OVERCURRENT_HOLD = 3
        
        alert = None
        for i in range(hold_time + 1):
            alert = detector.detect_overcurrent(5.5, threshold)
        
        assert alert is not None, f"Should trip after {hold_time} samples"
        assert alert['severity'] == 'critical'
    
    def test_overcurrent_reset_on_normal(self):
        """Counter should reset when current drops."""
        detector = FaultDetector()
        
        # Raise above threshold
        detector.detect_overcurrent(5.5)
        detector.detect_overcurrent(5.5)
        
        # Drop below threshold
        alert = detector.detect_overcurrent(4.0)
        assert alert is None
        
        # Should reset counter
        assert detector.overcurrent_samples == 0


class TestVoltageDetection:
    """Test overvoltage and undervoltage detection."""
    
    def test_overvoltage_detection(self):
        """Should detect overvoltage."""
        detector = FaultDetector()
        
        alert = detector.detect_overvoltage(13.5, threshold=13.2)
        
        assert alert is not None
        assert alert['alert_type'] == 'overvoltage'
        assert alert['severity'] == 'warning'
    
    def test_undervoltage_detection(self):
        """Should detect undervoltage."""
        detector = FaultDetector()
        
        alert = detector.detect_undervoltage(10.5, threshold=10.8)
        
        assert alert is not None
        assert alert['alert_type'] == 'undervoltage'
        assert alert['severity'] == 'warning'
    
    def test_normal_voltage_no_alert(self):
        """Normal voltage should not alert."""
        detector = FaultDetector()
        
        over_alert = detector.detect_overvoltage(12.0, threshold=13.2)
        under_alert = detector.detect_undervoltage(12.0, threshold=10.8)
        
        assert over_alert is None
        assert under_alert is None


class TestTemperatureDetection:
    """Test overtemperature detection."""
    
    def test_overtemp_detection(self):
        """Should detect overtemperature."""
        detector = FaultDetector()
        
        alert = detector.detect_overtemperature(75.0, threshold=70.0)
        
        assert alert is not None
        assert alert['alert_type'] == 'overtemp'
    
    def test_normal_temperature_no_alert(self):
        """Normal temperature should not alert."""
        detector = FaultDetector()
        
        alert = detector.detect_overtemperature(28.5, threshold=70.0)
        
        assert alert is None


class TestEfficiencyDetection:
    """Test efficiency ratio detection."""
    
    def test_good_efficiency(self):
        """Good efficiency should not alert."""
        detector = FaultDetector()
        
        alert = detector.detect_efficiency_drop(
            actual_power=9.5,
            expected_power=10.0,
            threshold=0.85
        )
        
        assert alert is None
    
    def test_low_efficiency_warning(self):
        """Low efficiency should alert warning."""
        detector = FaultDetector()
        
        alert = detector.detect_efficiency_drop(
            actual_power=8.0,
            expected_power=10.0,
            threshold=0.85
        )
        
        assert alert is not None
        assert alert['alert_type'] == 'efficiency_drop'
        assert alert['severity'] == 'warning'
    
    def test_very_low_efficiency_critical(self):
        """Very low efficiency should alert critical."""
        detector = FaultDetector()
        
        alert = detector.detect_efficiency_drop(
            actual_power=6.0,
            expected_power=10.0,
            threshold=0.85
        )
        
        assert alert is not None
        assert alert['severity'] == 'critical'
    
    def test_zero_expected_power(self):
        """At night (zero expected), should not alert."""
        detector = FaultDetector()
        
        alert = detector.detect_efficiency_drop(
            actual_power=0,
            expected_power=0,
            threshold=0.85
        )
        
        assert alert is None


class TestAnomalyDetection:
    """Test statistical anomaly detection."""
    
    def test_normal_values_no_anomaly(self):
        """Normal values should not trigger anomaly."""
        detector = FaultDetector()
        
        readings = [100, 101, 102, 103, 102, 101, 100]
        
        alert = detector.detect_anomaly_zscore(readings, window=5, threshold=3.0)
        
        assert alert is None
    
    def test_outlier_detection(self):
        """Outlier should trigger anomaly."""
        detector = FaultDetector()
        
        readings = [100, 101, 102, 103, 102, 101, 100, 500]  # 500 is outlier
        
        alert = detector.detect_anomaly_zscore(readings, window=7, threshold=2.0)
        
        assert alert is not None
        assert alert['alert_type'] == 'anomaly'
    
    def test_not_enough_data(self):
        """Should not alert with insufficient data."""
        detector = FaultDetector()
        
        readings = [100, 102, 104]  # Only 3 values
        
        alert = detector.detect_anomaly_zscore(readings, window=5, threshold=3.0)
        
        assert alert is None


class TestSensorFailureDetection:
    """Test sensor failure detection."""
    
    def test_ds18b20_error_code(self):
        """DS18B20 stuck at 85°C should alert."""
        detector = FaultDetector()
        
        alert = detector.detect_sensor_failure(85.0)
        
        assert alert is not None
        assert alert['alert_type'] == 'sensor_failure'
        assert 'sensor' in alert['message'].lower()
    
    def test_normal_temperature_no_fault(self):
        """Normal temperature should not trigger sensor fault."""
        detector = FaultDetector()
        
        alert = detector.detect_sensor_failure(28.5)
        
        assert alert is None


class TestCheckAllFaults:
    """Test comprehensive fault checking."""
    
    def test_multiple_faults(self):
        """Should detect multiple simultaneous faults."""
        detector = FaultDetector()
        
        alerts = detector.check_all(
            voltage_v=14.0,  # Overvoltage
            current_a=6.0,   # Will exceed threshold after 3 samples
            temperature_c=75.0,  # Overtemp
            actual_power=6.0,
            expected_power=10.0  # Low efficiency
        )
        
        # Should have detected overvoltage and overtemp immediately
        assert len(alerts) >= 2
    
    def test_no_faults_normal_operation(self):
        """Normal operation should have no alerts."""
        detector = FaultDetector()
        
        alerts = detector.check_all(
            voltage_v=12.0,
            current_a=1.5,
            temperature_c=28.5,
            actual_power=18.0,
            expected_power=20.0
        )
        
        assert len(alerts) == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
