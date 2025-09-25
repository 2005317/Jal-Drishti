"""
Export trained ML models from the Jupyter notebook
This script recreates the model training pipeline and saves the models
"""

import pandas as pd
import numpy as np
import joblib
import json
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.metrics import r2_score, classification_report
import os

def create_mock_dataset():
    """Create a mock dataset similar to what would be in groundwater_mock_dataset.csv"""
    np.random.seed(42)
    
    # Generate mock data for multiple stations
    stations = ['ST001', 'ST002', 'ST003', 'ST004', 'ST005']
    dates = pd.date_range('2020-01-01', '2023-12-31', freq='D')
    
    data = []
    for station in stations:
        for date in dates:
            # Generate realistic groundwater data with seasonal patterns
            seasonal_factor = 1 + 0.3 * np.sin(2 * np.pi * date.dayofyear / 365)
            base_gwl = 15 + 5 * np.sin(2 * np.pi * date.dayofyear / 365) + np.random.normal(0, 2)
            
            # Generate correlated rainfall and temperature
            rainfall = max(0, np.random.exponential(5) * seasonal_factor)
            temperature = 25 + 10 * np.sin(2 * np.pi * date.dayofyear / 365) + np.random.normal(0, 3)
            pumping_rate = np.random.uniform(100, 1000)
            
            data.append({
                'station_id': station,
                'date': date,
                'gwl_m': max(0, base_gwl),
                'rainfall_mm': rainfall,
                'temperature_c': temperature,
                'pumping_rate': pumping_rate
            })
    
    return pd.DataFrame(data)

def train_models():
    """Train all the ML models from the notebook"""
    print("Creating mock dataset...")
    df = create_mock_dataset()
    
    print("Feature engineering...")
    # Feature Engineering (same as notebook)
    df["gwl_lag1"] = df.groupby("station_id")["gwl_m"].shift(1)
    df["rain_lag1"] = df.groupby("station_id")["rainfall_mm"].shift(1)
    df["temp_lag1"] = df.groupby("station_id")["temperature_c"].shift(1)
    
    # Recharge/Depletion (delta groundwater)
    df["delta_gwl"] = df.groupby("station_id")["gwl_m"].diff()
    
    # Rolling averages
    df["rain_7d"] = df.groupby("station_id")["rainfall_mm"].rolling(7, min_periods=1).mean().reset_index(0,drop=True)
    df["temp_7d"] = df.groupby("station_id")["temperature_c"].rolling(7, min_periods=1).mean().reset_index(0,drop=True)
    
    df.dropna(inplace=True)
    
    print("Training models...")
    models = {}
    
    # 1. Groundwater Forecast using RandomForest
    print("  - Training groundwater forecast model...")
    X = df[["gwl_lag1","rain_lag1","temp_lag1","rain_7d","temp_7d","pumping_rate"]]
    y = df["gwl_m"]
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, shuffle=False)
    
    rf = RandomForestRegressor(n_estimators=100, random_state=42)
    rf.fit(X_train, y_train)
    y_pred = rf.predict(X_test)
    
    models['groundwater_forecast'] = {
        'model': rf,
        'features': list(X.columns),
        'r2_score': r2_score(y_test, y_pred),
        'test_data': (X_test, y_test, y_pred)
    }
    
    # 2. Recharge vs Depletion Classification
    print("  - Training recharge/depletion classifier...")
    df["recharge_flag"] = (df["delta_gwl"] > 0).astype(int)
    X2 = df[["gwl_lag1","rain_lag1","temp_lag1","pumping_rate"]]
    y2 = df["recharge_flag"]
    
    X2_train, X2_test, y2_train, y2_test = train_test_split(X2, y2, test_size=0.2, shuffle=False)
    clf = RandomForestClassifier(n_estimators=100, random_state=42)
    clf.fit(X2_train, y2_train)
    y2_pred = clf.predict(X2_test)
    
    models['recharge_classifier'] = {
        'model': clf,
        'features': list(X2.columns),
        'classification_report': classification_report(y2_test, y2_pred, output_dict=True)
    }
    
    # 3. Critical Risk Classification
    print("  - Training critical risk classifier...")
    df["critical_flag"] = (df["gwl_m"] < 5).astype(int)
    X3 = df[["gwl_lag1","rain_lag1","temp_lag1","pumping_rate"]]
    y3 = df["critical_flag"]
    
    X3_train, X3_test, y3_train, y3_test = train_test_split(X3, y3, test_size=0.2, shuffle=False)
    logr = LogisticRegression(max_iter=500, random_state=42)
    logr.fit(X3_train, y3_train)
    y3_pred = logr.predict(X3_test)
    
    models['critical_risk'] = {
        'model': logr,
        'features': list(X3.columns),
        'classification_report': classification_report(y3_test, y3_pred, output_dict=True)
    }
    
    # 4. Rainfall Impact Model
    print("  - Training rainfall impact model...")
    X4 = df[["rain_lag1","rain_7d"]]
    y4 = df["delta_gwl"]
    
    X4_train, X4_test, y4_train, y4_test = train_test_split(X4, y4, test_size=0.2, shuffle=False)
    lr = LinearRegression()
    lr.fit(X4_train, y4_train)
    y4_pred = lr.predict(X4_test)
    
    models['rainfall_impact'] = {
        'model': lr,
        'features': list(X4.columns),
        'r2_score': r2_score(y4_test, y4_pred)
    }
    
    # 5. Pumping Impact Model
    print("  - Training pumping impact model...")
    X5 = df[["pumping_rate"]]
    y5 = df["delta_gwl"]
    
    X5_train, X5_test, y5_train, y5_test = train_test_split(X5, y5, test_size=0.2, shuffle=False)
    rf2 = RandomForestRegressor(n_estimators=100, random_state=42)
    rf2.fit(X5_train, y5_train)
    y5_pred = rf2.predict(X5_test)
    
    models['pumping_impact'] = {
        'model': rf2,
        'features': list(X5.columns),
        'r2_score': r2_score(y5_test, y5_pred)
    }
    
    return models, df

def save_models(models, df):
    """Save trained models and metadata"""
    print("Saving models...")
    
    # Create models directory
    os.makedirs('models', exist_ok=True)
    
    # Save each model
    for name, model_data in models.items():
        model_path = f'models/{name}.joblib'
        joblib.dump(model_data['model'], model_path)
        print(f"  - Saved {name} to {model_path}")
    
    # Save model metadata
    metadata = {}
    for name, model_data in models.items():
        metadata[name] = {
            'features': model_data['features'],
            'r2_score': model_data.get('r2_score'),
            'classification_report': model_data.get('classification_report')
        }
    
    with open('models/metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2)
    
    # Save sample data for testing
    sample_data = df.sample(100).to_dict('records')
    with open('models/sample_data.json', 'w') as f:
        json.dump(sample_data, f, indent=2, default=str)
    
    print("✅ All models exported successfully!")
    print(f"📁 Models saved in: {os.path.abspath('models')}")
    
    return metadata

if __name__ == "__main__":
    print("🚀 Exporting ML models from notebook...")
    models, df = train_models()
    metadata = save_models(models, df)
    
    print("\n📊 Model Performance Summary:")
    for name, meta in metadata.items():
        if meta.get('r2_score'):
            print(f"  {name}: R² = {meta['r2_score']:.3f}")
        else:
            print(f"  {name}: Classification model")
