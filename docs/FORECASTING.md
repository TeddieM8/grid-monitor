# Forecasting & Machine Learning - Grid Monitor

Energy predictions using persistence, linear regression, XGBoost, and LSTM.

---

## Models Overview

| Model | Complexity | Accuracy | Training Data | Use Case |
|-------|-----------|----------|---------------|----------|
| **Persistence** | Trivial | Baseline | None | Reference benchmark |
| **Linear Regression** | Simple | 75–85% | 7 days | Trend analysis |
| **Random Forest** | Medium | 85–90% | 14 days | Multi-feature patterns |
| **XGBoost** | Medium | 88–93% | 14 days | Production forecasting |
| **LSTM** | Complex | 90–95% | 30+ days | Long-term patterns |

---

## 1. Persistence Model

Simplest baseline: next value = last value.

```python
class PersistenceModel:
    def predict(self, history):
        """Return last observed value."""
        return history[-1]

# Example
history = [100, 105, 102, 110, 108]
forecast = PersistenceModel().predict(history)
# forecast = 108W
```

Use this as a benchmark. If your fancy model isn't better than persistence, it's overfit.

---

## 2. Linear Regression

Fit a line to irradiance → power relationship.

```python
from sklearn.linear_model import LinearRegression
import numpy as np

class LinearForecastModel:
    def __init__(self):
        self.model = LinearRegression()
    
    def train(self, irradiance, power):
        """
        Args:
            irradiance: array of [W/m²]
            power: array of [W]
        """
        X = irradiance.reshape(-1, 1)
        self.model.fit(X, power)
    
    def predict(self, irradiance):
        X = np.array(irradiance).reshape(-1, 1)
        return self.model.predict(X)

# Train
model = LinearForecastModel()
model.train(irradiance_history, power_history)

# Forecast for next hour
forecast_power = model.predict([600, 620, 640])  # 3 readings
```

---

## 3. Random Forest

Captures nonlinear relationships (temperature, time-of-day, cloud cover).

```python
from sklearn.ensemble import RandomForestRegressor

class RandomForestForecastModel:
    def __init__(self, n_trees=100):
        self.model = RandomForestRegressor(n_estimators=n_trees)
    
    def train(self, features, target):
        """
        Args:
            features: DataFrame with columns:
              - irradiance_w_m2
              - temperature_c
              - hour_of_day
              - day_of_week
              - cloud_cover_pct
            target: power in watts
        """
        self.model.fit(features, target)
    
    def predict(self, features):
        return self.model.predict(features)

# Feature engineering
def create_features(df):
    df['hour'] = df['timestamp'].dt.hour
    df['day_of_week'] = df['timestamp'].dt.dayofweek
    df['cloud_cover_pct'] = (1 - df['irradiance_w_m2'] / 1000) * 100
    return df[['irradiance_w_m2', 'temperature_c', 'hour', 'day_of_week', 'cloud_cover_pct']]

features = create_features(df)
model = RandomForestForecastModel()
model.train(features[:-1], df['power_w'].values[:-1])
forecast = model.predict(features[-1:])
```

---

## 4. XGBoost (Gradient Boosting)

State-of-the-art for tabular data. Better than Random Forest on real datasets.

```python
from xgboost import XGBRegressor

class XGBoostForecastModel:
    def __init__(self):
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
        return self.model.predict(features)

# Train/test split
from sklearn.model_selection import train_test_split

features = create_features(df)
X_train, X_test, y_train, y_test = train_test_split(
    features, df['power_w'], test_size=0.2, random_state=42
)

model = XGBoostForecastModel()
model.train(X_train, y_train, eval_set=[(X_test, y_test)])

# Evaluate
from sklearn.metrics import mean_absolute_percentage_error
mape = mean_absolute_percentage_error(y_test, model.predict(X_test))
print(f"Test MAPE: {mape:.2%}")  # Typical: 10–15%
```

---

## 5. LSTM (Long Short-Term Memory)

Deep learning for time-series. Learns long-term dependencies.

```python
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.optimizers import Adam

class LSTMForecastModel:
    def __init__(self, lookback=24):
        """
        Args:
            lookback: how many historical hours to use
        """
        self.lookback = lookback
        self.model = Sequential([
            LSTM(64, activation='relu', input_shape=(lookback, 1)),
            Dropout(0.2),
            LSTM(32, activation='relu'),
            Dropout(0.2),
            Dense(16, activation='relu'),
            Dense(1)
        ])
        self.model.compile(optimizer=Adam(0.001), loss='mse')
    
    def prepare_data(self, power_history):
        """Convert 1D series into sequences."""
        X, y = [], []
        for i in range(len(power_history) - self.lookback):
            X.append(power_history[i:i+self.lookback])
            y.append(power_history[i+self.lookback])
        return np.array(X).reshape(-1, self.lookback, 1), np.array(y)
    
    def train(self, power_history, epochs=50):
        X, y = self.prepare_data(power_history)
        self.model.fit(X, y, epochs=epochs, batch_size=32, verbose=0)
    
    def predict(self, power_history):
        X, _ = self.prepare_data(power_history)
        return self.model.predict(X[-1:], verbose=0)[0, 0]

# Train
model = LSTMForecastModel(lookback=24)  # Use 24 hours of history
model.train(power_history_wh, epochs=100)

# Forecast next hour
forecast_wh = model.predict(power_history_wh[-48:])  # Last 48 hours
```

---

## Forecasting Pipeline

### Training Workflow

```python
import pandas as pd
from datetime import datetime, timedelta

class ForecastingPipeline:
    def __init__(self, db_connection):
        self.db = db_connection
        self.models = {}
    
    def fetch_training_data(self, days=30):
        """Get 30 days of historical data."""
        start = datetime.now() - timedelta(days=days)
        df = self.db.query(f"""
            SELECT timestamp, power_w, irradiance_w_m2, temperature_c
            FROM readings
            WHERE timestamp > {start}
            ORDER BY timestamp
        """)
        return pd.DataFrame(df)
    
    def train_all_models(self):
        """Train all forecasting models."""
        df = self.fetch_training_data(days=30)
        features = create_features(df)
        target = df['power_w'].values
        
        # 1. Linear
        self.models['linear'] = LinearForecastModel()
        self.models['linear'].train(df['irradiance_w_m2'].values, target)
        
        # 2. Random Forest
        self.models['rf'] = RandomForestForecastModel(n_trees=100)
        self.models['rf'].train(features, target)
        
        # 3. XGBoost
        self.models['xgboost'] = XGBoostForecastModel()
        self.models['xgboost'].train(features, target)
        
        # 4. LSTM
        self.models['lstm'] = LSTMForecastModel(lookback=24)
        self.models['lstm'].train(target)
    
    def forecast_1h(self, current_conditions):
        """Forecast next hour."""
        forecasts = {}
        for name, model in self.models.items():
            if name == 'linear':
                forecasts[name] = model.predict([current_conditions['irradiance']])[0]
            elif name == 'lstm':
                forecasts[name] = model.predict(self.db.get_last_48h())
            else:
                forecasts[name] = model.predict([current_conditions])[0]
        
        # Ensemble: average top 3 models
        avg = np.mean(list(forecasts.values()))
        return avg

# Schedule training daily
import schedule

pipeline = ForecastingPipeline(db)
schedule.every().day.at("02:00").do(pipeline.train_all_models)
```

---

## Evaluation Metrics

```python
from sklearn.metrics import mean_absolute_error, mean_squared_error

def evaluate_forecast(actual, predicted):
    mae = mean_absolute_error(actual, predicted)
    rmse = np.sqrt(mean_squared_error(actual, predicted))
    mape = mean_absolute_percentage_error(actual, predicted)
    
    print(f"MAE:  {mae:.2f} W")
    print(f"RMSE: {rmse:.2f} W")
    print(f"MAPE: {mape:.2%}")
    
    return {'mae': mae, 'rmse': rmse, 'mape': mape}
```

Typical accuracy targets:
- **1-hour ahead:** <10% MAPE
- **24-hour ahead:** <15% MAPE
- **7-day ahead:** <25% MAPE

---

## Feature Engineering

Key features for forecasting:

```python
def engineer_features(df):
    df = df.copy()
    
    # Time features
    df['hour'] = df['timestamp'].dt.hour
    df['day_of_week'] = df['timestamp'].dt.dayofweek
    df['month'] = df['timestamp'].dt.month
    df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
    
    # Solar features
    df['sin_hour'] = np.sin(2 * np.pi * df['hour'] / 24)  # Cyclical encoding
    df['cos_hour'] = np.cos(2 * np.pi * df['hour'] / 24)
    
    # Lagged features (power 1h, 24h, 7d ago)
    df['power_lag_1h'] = df['power_w'].shift(60)  # 60 mins
    df['power_lag_24h'] = df['power_w'].shift(1440)
    df['power_lag_7d'] = df['power_w'].shift(10080)
    
    # Rolling statistics
    df['rolling_mean_24h'] = df['power_w'].rolling(1440).mean()
    df['rolling_std_24h'] = df['power_w'].rolling(1440).std()
    
    return df.dropna()
```

---

## Hyperparameter Tuning

```python
from sklearn.model_selection import GridSearchCV

# Example: tune XGBoost
params = {
    'max_depth': [3, 5, 7],
    'learning_rate': [0.01, 0.05, 0.1],
    'n_estimators': [100, 200, 300]
}

grid = GridSearchCV(
    XGBRegressor(),
    params,
    cv=5,
    scoring='neg_mean_absolute_percentage_error',
    n_jobs=-1
)

grid.fit(X_train, y_train)
print(f"Best params: {grid.best_params_}")
print(f"Best CV score: {-grid.best_score_:.2%}")
```

---

## Production Deployment

Save trained models:

```python
import joblib

# Save
joblib.dump(model, 'xgboost_model.pkl')

# Load
model = joblib.load('xgboost_model.pkl')
forecast = model.predict(new_features)
```

---

## References

- **XGBoost:** https://xgboost.readthedocs.io/
- **LSTM tutorial:** https://machinelearningmastery.com/time-series-forecasting-with-lstm/
- **Scikit-learn:** https://scikit-learn.org/
- **TensorFlow/Keras:** https://www.tensorflow.org/

---

**Forecasts improve as you collect more data. Start simple, add complexity only when needed.**
