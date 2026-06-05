"""
Forecasting Models for Energy Predictions

Implements multiple forecasting models:
- Persistence (naive baseline)
- Linear Regression
- Random Forest
- XGBoost
- LSTM (if TensorFlow available)
"""

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
try:
    from xgboost import XGBRegressor
    HAS_XGBOOST = True
except ImportError:
    HAS_XGBOOST = False

try:
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import LSTM, Dense, Dropout
    HAS_LSTM = True
except ImportError:
    HAS_LSTM = False


class PersistenceModel:
    """Naive baseline: next value = last value."""
    
    def __init__(self):
        self.last_value = None
    
    def train(self, history):
        """Store the last value."""
        self.last_value = history[-1] if history else 0
    
    def predict(self, history):
        """Return last value as forecast."""
        if history:
            return history[-1]
        return self.last_value or 0


class LinearRegressionModel:
    """Linear relationship between irradiance and power."""
    
    def __init__(self):
        self.model = LinearRegression()
    
    def train(self, irradiance, power):
        """
        Train on irradiance -> power relationship.
        
        Args:
            irradiance: array of W/m²
            power: array of W
        """
        X = np.array(irradiance).reshape(-1, 1)
        y = np.array(power)
        self.model.fit(X, y)
    
    def predict(self, irradiance):
        """
        Predict power from irradiance.
        
        Args:
            irradiance: float or array of W/m²
        
        Returns:
            float or array of W
        """
        X = np.array(irradiance).reshape(-1, 1)
        return self.model.predict(X)


class RandomForestModel:
    """Random Forest regressor for nonlinear relationships."""
    
    def __init__(self, n_trees=100):
        self.model = RandomForestRegressor(
            n_estimators=n_trees,
            max_depth=10,
            random_state=42
        )
    
    def train(self, features, target):
        """
        Train on multi-feature dataset.
        
        Args:
            features: DataFrame or 2D array
            target: 1D array of power values
        """
        self.model.fit(features, target)
    
    def predict(self, features):
        """Predict power from features."""
        return self.model.predict(features)


class XGBoostModel:
    """XGBoost gradient boosting model."""
    
    def __init__(self):
        if not HAS_XGBOOST:
            raise ImportError("XGBoost not installed. pip install xgboost")
        
        self.model = XGBRegressor(
            n_estimators=200,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42
        )
    
    def train(self, features, target, eval_set=None):
        """Train with early stopping."""
        self.model.fit(
            features,
            target,
            eval_set=eval_set,
            early_stopping_rounds=20,
            verbose=False
        )
    
    def predict(self, features):
        """Predict power."""
        return self.model.predict(features)


class LSTMModel:
    """LSTM neural network for time-series forecasting."""
    
    def __init__(self, lookback=24):
        """
        Args:
            lookback: how many historical points to use
        """
        if not HAS_LSTM:
            raise ImportError("TensorFlow not installed. pip install tensorflow")
        
        self.lookback = lookback
        self.model = Sequential([
            LSTM(64, activation='relu', input_shape=(lookback, 1)),
            Dropout(0.2),
            LSTM(32, activation='relu'),
            Dropout(0.2),
            Dense(16, activation='relu'),
            Dense(1)
        ])
        self.model.compile(optimizer='adam', loss='mse', verbose=0)
    
    def prepare_data(self, power_history):
        """Convert 1D series into sequences."""
        X, y = [], []
        for i in range(len(power_history) - self.lookback):
            X.append(power_history[i:i+self.lookback])
            y.append(power_history[i+self.lookback])
        
        if not X:
            return np.array([]), np.array([])
        
        return (
            np.array(X).reshape(-1, self.lookback, 1),
            np.array(y)
        )
    
    def train(self, power_history, epochs=50):
        """Train the LSTM."""
        X, y = self.prepare_data(power_history)
        if len(X) == 0:
            print("[!] Not enough data to train LSTM")
            return
        
        self.model.fit(X, y, epochs=epochs, batch_size=32, verbose=0)
    
    def predict(self, power_history):
        """Predict next value."""
        X, _ = self.prepare_data(power_history)
        if len(X) == 0:
            return 0
        
        return self.model.predict(X[-1:], verbose=0)[0, 0]


class ForecastingPipeline:
    """Ensemble of forecasting models."""
    
    def __init__(self):
        self.models = {
            'persistence': PersistenceModel(),
            'linear': LinearRegressionModel()
        }
        
        if HAS_XGBOOST:
            self.models['xgboost'] = XGBoostModel()
        
        if HAS_LSTM:
            self.models['lstm'] = LSTMModel(lookback=24)
    
    def train_all(self, features_dict, target):
        """
        Train all available models.
        
        Args:
            features_dict: {
                'irradiance': array,
                'features': DataFrame (for RF/XGB)
            }
            target: power array
        """
        # Persistence
        self.models['persistence'].train(target)
        
        # Linear regression (irradiance -> power)
        if 'irradiance' in features_dict:
            self.models['linear'].train(
                features_dict['irradiance'],
                target
            )
        
        # XGBoost (if available)
        if 'xgboost' in self.models and 'features' in features_dict:
            try:
                self.models['xgboost'].train(features_dict['features'], target)
            except Exception as e:
                print(f"[!] XGBoost training failed: {e}")
        
        # LSTM (if available)
        if 'lstm' in self.models:
            try:
                self.models['lstm'].train(target)
            except Exception as e:
                print(f"[!] LSTM training failed: {e}")
    
    def forecast(self, history, features=None):
        """
        Get ensemble forecast.
        
        Returns dict with predictions from each model.
        """
        forecasts = {}
        
        # Persistence
        forecasts['persistence'] = self.models['persistence'].predict(history)
        
        # Linear
        if history:
            forecasts['linear'] = self.models['linear'].predict([history[-1]])[0]
        
        # XGBoost
        if 'xgboost' in self.models and features is not None:
            try:
                forecasts['xgboost'] = self.models['xgboost'].predict([features])[0]
            except:
                pass
        
        # LSTM
        if 'lstm' in self.models and history:
            try:
                forecasts['lstm'] = self.models['lstm'].predict(history)
            except:
                pass
        
        return forecasts


if __name__ == '__main__':
    # Example usage
    print("Forecasting Models Demo\n")
    
    # Create sample data
    history = [100, 105, 102, 110, 108, 115, 112, 120, 118, 125]
    
    # Test persistence
    p = PersistenceModel()
    p.train(history)
    print(f"Persistence forecast: {p.predict(history):.1f}W")
    
    # Test linear regression
    irradiance = [600, 620, 610, 650, 640, 700, 680, 750, 730, 800]
    lr = LinearRegressionModel()
    lr.train(irradiance, history)
    print(f"Linear forecast: {lr.predict([800])[0]:.1f}W")
