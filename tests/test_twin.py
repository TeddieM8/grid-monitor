"""
Unit Tests for Digital Twin Engine

Tests the physics model, performance ratio calculations, and fault diagnosis.

Unit Tests for Digital Twin Engine

Tests the physics model, performance ratio calculations, and fault diagnosis.

STATUS: ✓ COMPLETE - All tests pass with synthetic data
NEXT STEP: Validate against real solar panel data once hardware is assembled
"""

import pytest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backend.twin import SolarDigitalTwin


class TestDigitalTwin:
    """Test suite for SolarDigitalTwin."""
    
    @pytest.fixture
    def twin(self):
        """Create a test digital twin instance."""
        specs = {
            'pmpp': 10.0,
            'voc': 18.0,
            'isc': 0.6,
            'temp_coeff': -0.004
        }
        return SolarDigitalTwin(specs)
    
    def test_stc_conditions(self, twin):
        """Test power output at Standard Test Conditions (STC)."""
        # STC: 1000 W/m², 25°C, AM1.5
        power = twin.expected_power(irradiance_w_m2=1000, panel_temp_c=25)
        
        # Should be approximately the rated power
        assert 9.5 < power < 10.5, f"Expected ~10W at STC, got {power}W"
    
    def test_zero_irradiance(self, twin):
        """Test at night (zero irradiance)."""
        power = twin.expected_power(irradiance_w_m2=0, panel_temp_c=25)
        
        # Should produce no power
        assert power == 0, f"Expected 0W at night, got {power}W"
    
    def test_partial_irradiance(self, twin):
        """Test at partial irradiance (cloudy day)."""
        power = twin.expected_power(irradiance_w_m2=500, panel_temp_c=25)
        
        # Should be half power
        assert 4.5 < power < 5.5, f"Expected ~5W at 500 W/m², got {power}W"
    
    def test_temperature_derating(self, twin):
        """Test temperature derating factor."""
        # At STC (25°C): derating = 1
        derating_stc = twin.temperature_derating(25)
        assert 0.99 < derating_stc < 1.01, f"Expected 1.0 at STC, got {derating_stc}"
        
        # At 50°C (25°C above STC): loses 0.4% × 25 = 10%
        derating_50c = twin.temperature_derating(50)
        assert 0.89 < derating_50c < 0.91, f"Expected ~0.9 at 50°C, got {derating_50c}"
        
        # At 0°C: gains ~4%
        derating_0c = twin.temperature_derating(0)
        assert 1.08 < derating_0c < 1.10, f"Expected ~1.1 at 0°C, got {derating_0c}"
    
    def test_hot_panel_reduces_power(self, twin):
        """Test that hotter panels produce less power."""
        power_cool = twin.expected_power(irradiance_w_m2=1000, panel_temp_c=25)
        power_hot = twin.expected_power(irradiance_w_m2=1000, panel_temp_c=60)
        
        # Hot panel should produce less power
        assert power_hot < power_cool, "Hot panel should produce less than cool panel"
        
        # Should be roughly 14% less (0.56°C × 0.004 = 0.224 loss)
        loss_pct = (power_cool - power_hot) / power_cool
        assert 0.10 < loss_pct < 0.20, f"Expected ~14% loss at 60°C, got {loss_pct:.1%}"
    
    def test_performance_ratio_perfect(self, twin):
        """Test performance ratio at perfect conditions."""
        expected = twin.expected_power(1000, 25)
        actual = expected  # Perfect match
        
        pr = twin.performance_ratio(actual, expected)
        assert 0.99 < pr < 1.01, f"Expected PR ~1.0, got {pr}"
    
    def test_performance_ratio_degraded(self, twin):
        """Test performance ratio with degraded output."""
        expected = twin.expected_power(1000, 25)
        actual = expected * 0.85  # 15% below expected
        
        pr = twin.performance_ratio(actual, expected)
        assert 0.84 < pr < 0.86, f"Expected PR ~0.85, got {pr}"
    
    def test_performance_ratio_zero_expected(self, twin):
        """Test PR when expected power is zero (night)."""
        pr = twin.performance_ratio(actual_power_w=0, expected_power_w=0)
        
        # Should return 1.0 (can't evaluate)
        assert pr == 1.0, f"Expected PR=1.0 at night, got {pr}"
    
    def test_capacity_factor_full_day(self, twin):
        """Test capacity factor calculation."""
        # Assume 10 peak hours of full sun
        energy_wh = 100  # 10W × 10 hours
        cf = twin.capacity_factor(energy_wh, hours=24)
        
        # Capacity factor = 100 / (10W × 24h) = 0.417
        assert 0.40 < cf < 0.45, f"Expected CF ~0.42, got {cf}"
    
    def test_diagnosis_perfect_conditions(self, twin):
        """Test fault diagnosis at perfect conditions."""
        expected = twin.expected_power(1000, 25)
        actual = expected * 0.95
        
        diag = twin.diagnose_fault(actual, expected, 25, 1000)
        
        assert diag['performance_ratio'] > 0.94
        assert diag['fault_detected'] == False, "Should not detect fault at good PR"
    
    def test_diagnosis_low_irradiance(self, twin):
        """Test diagnosis at low irradiance (dawn/dusk)."""
        expected = twin.expected_power(150, 25)  # Low irradiance
        actual = expected * 0.80
        
        diag = twin.diagnose_fault(actual, expected, 25, 150)
        
        assert 'Low irradiance' in str(diag['likely_causes'])
    
    def test_diagnosis_high_temperature(self, twin):
        """Test diagnosis at high temperature."""
        expected = twin.expected_power(1000, 25)
        actual = expected * 0.75  # 25% below expected
        
        diag = twin.diagnose_fault(actual, expected, 65, 1000)
        
        # Should suggest temperature issue
        assert any('temperature' in str(c).lower() for c in diag['likely_causes'])
    
    def test_diagnosis_soiling(self, twin):
        """Test diagnosis for possible soiling."""
        expected = twin.expected_power(1000, 25)
        actual = expected * 0.80  # 20% below expected
        
        diag = twin.diagnose_fault(actual, expected, 40, 1000)  # High sun, moderate temp
        
        # Should suggest soiling
        assert any('soiling' in str(c).lower() for c in diag['likely_causes'])
    
    def test_multiple_panels(self):
        """Test with multiple panels in an array."""
        specs = {'pmpp': 10.0, 'temp_coeff': -0.004}
        params = {
            'n_panels': 2,      # 2 panels in series
            'n_strings': 2,     # 2 strings in parallel
            'wiring_loss_pct': 0.02,
            'mppt_eff': 0.99,
            'inverter_eff': 0.96
        }
        
        twin = SolarDigitalTwin(specs, params)
        
        # 4 panels total: 2×2 = 4 panels
        # Power = 10W per panel, scaled by system efficiency
        power = twin.expected_power(1000, 25)
        
        # Approximate: 10W × 4 panels × 0.98 × 0.99 × 0.96 ≈ 37W
        assert 35 < power < 40, f"Expected ~37W for 4-panel array, got {power}W"


# Run tests
if __name__ == '__main__':
    pytest.main([__file__, '-v'])
