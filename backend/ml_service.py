"""
ML Service for Groundwater Forecasting
Handles model loading, prediction, and data preprocessing
"""

import joblib
import json
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import os

class GroundwaterMLService:
    def __init__(self, models_dir: str = "models"):
        self.models_dir = models_dir
        self.models = {}
        self.metadata = {}
        self.load_models()
    
    def load_models(self):
        """Load all trained models and metadata"""
        try:
            # Load metadata
            with open(os.path.join(self.models_dir, 'metadata.json'), 'r') as f:
                self.metadata = json.load(f)
            
            # Load models
            model_files = {
                'groundwater_forecast': 'groundwater_forecast.joblib',
                'recharge_classifier': 'recharge_classifier.joblib',
                'critical_risk': 'critical_risk.joblib',
                'rainfall_impact': 'rainfall_impact.joblib',
                'pumping_impact': 'pumping_impact.joblib'
            }
            
            for name, filename in model_files.items():
                model_path = os.path.join(self.models_dir, filename)
                if os.path.exists(model_path):
                    self.models[name] = joblib.load(model_path)
                    print(f"✅ Loaded {name} model")
                else:
                    print(f"⚠️  Model {name} not found at {model_path}")
            
            print(f"🚀 ML Service initialized with {len(self.models)} models")
            
        except Exception as e:
            print(f"❌ Error loading models: {e}")
            raise
    
    def prepare_features(self, 
                        groundwater_level: float,
                        rainfall: float,
                        usage: float,
                        temperature: float = 25.0) -> Dict[str, np.ndarray]:
        """Prepare feature vectors for all models"""
        
        # For simplicity, we'll use current values as lag values
        # In a real system, you'd have historical data
        features = {
            'groundwater_forecast': np.array([[
                groundwater_level,  # gwl_lag1
                rainfall,           # rain_lag1
                temperature,        # temp_lag1
                rainfall,           # rain_7d (using current as proxy)
                temperature,        # temp_7d (using current as proxy)
                usage              # pumping_rate
            ]]),
            
            'recharge_classifier': np.array([[
                groundwater_level,  # gwl_lag1
                rainfall,           # rain_lag1
                temperature,        # temp_lag1
                usage              # pumping_rate
            ]]),
            
            'critical_risk': np.array([[
                groundwater_level,  # gwl_lag1
                rainfall,           # rain_lag1
                temperature,        # temp_lag1
                usage              # pumping_rate
            ]]),
            
            'rainfall_impact': np.array([[
                rainfall,           # rain_lag1
                rainfall            # rain_7d
            ]]),
            
            'pumping_impact': np.array([[
                usage              # pumping_rate
            ]])
        }
        
        return features
    
    def predict_groundwater_forecast(self, 
                                   groundwater_level: float,
                                   rainfall: float,
                                   usage: float,
                                   time_horizon: str,
                                   temperature: float = 25.0) -> List[Dict]:
        """Generate groundwater level forecast"""
        
        if 'groundwater_forecast' not in self.models:
            return self._generate_fallback_forecast(groundwater_level, rainfall, usage, time_horizon)
        
        # Determine forecast period
        days = 30 if time_horizon == "1_month" else 90 if time_horizon == "3_months" else 180
        
        # Generate forecast data points
        forecast_data = []
        current_gwl = groundwater_level
        
        for i in range(days):
            date = datetime.now() + timedelta(days=i)
            
            # Prepare features for prediction
            features = self.prepare_features(current_gwl, rainfall, usage, temperature)
            X = features['groundwater_forecast']
            
            # Make prediction
            try:
                predicted_gwl = self.models['groundwater_forecast'].predict(X)[0]
                current_gwl = max(0, predicted_gwl)  # Ensure non-negative
            except:
                # Fallback to simple model
                seasonal_factor = 1 + 0.1 * np.sin(2 * np.pi * date.dayofyear / 365)
                rainfall_effect = (rainfall / 100) * seasonal_factor
                usage_effect = (usage / 1000)
                current_gwl += rainfall_effect - usage_effect
                current_gwl = max(0, current_gwl)
            
            forecast_data.append({
                "date": date.strftime("%Y-%m-%d"),
                "groundwater": round(current_gwl, 2)
            })
        
        return forecast_data
    
    def predict_recharge_probability(self, 
                                   groundwater_level: float,
                                   rainfall: float,
                                   usage: float,
                                   temperature: float = 25.0) -> float:
        """Predict probability of groundwater recharge"""
        
        if 'recharge_classifier' not in self.models:
            # Simple heuristic fallback
            return min(1.0, max(0.0, (rainfall - usage/100) / 50))
        
        try:
            features = self.prepare_features(groundwater_level, rainfall, usage, temperature)
            X = features['recharge_classifier']
            
            # Get probability of recharge (class 1)
            proba = self.models['recharge_classifier'].predict_proba(X)[0]
            return float(proba[1]) if len(proba) > 1 else 0.5
            
        except:
            return 0.5
    
    def predict_critical_risk(self, 
                            groundwater_level: float,
                            rainfall: float,
                            usage: float,
                            temperature: float = 25.0) -> Tuple[bool, float]:
        """Predict critical groundwater risk"""
        
        if 'critical_risk' not in self.models:
            # Simple heuristic fallback
            is_critical = groundwater_level < 5
            risk_score = max(0, (5 - groundwater_level) / 5)
            return is_critical, risk_score
        
        try:
            features = self.prepare_features(groundwater_level, rainfall, usage, temperature)
            X = features['critical_risk']
            
            # Get probability of critical risk (class 1)
            proba = self.models['critical_risk'].predict_proba(X)[0]
            risk_score = float(proba[1]) if len(proba) > 1 else 0.0
            is_critical = risk_score > 0.5
            
            return is_critical, risk_score
            
        except:
            is_critical = groundwater_level < 5
            risk_score = max(0, (5 - groundwater_level) / 5)
            return is_critical, risk_score
    
    def predict_rainfall_impact(self, rainfall: float) -> float:
        """Predict groundwater level change due to rainfall"""
        
        if 'rainfall_impact' not in self.models:
            # Simple heuristic fallback
            return rainfall * 0.01  # 1mm rainfall = 0.01m groundwater increase
        
        try:
            X = np.array([[rainfall, rainfall]])  # rain_lag1, rain_7d
            impact = self.models['rainfall_impact'].predict(X)[0]
            return float(impact)
            
        except:
            return rainfall * 0.01
    
    def predict_pumping_impact(self, usage: float) -> float:
        """Predict groundwater level change due to pumping"""
        
        if 'pumping_impact' not in self.models:
            # Simple heuristic fallback
            return -(usage * 0.001)  # 1000L usage = 1m groundwater decrease
        
        try:
            X = np.array([[usage]])
            impact = self.models['pumping_impact'].predict(X)[0]
            return float(impact)
            
        except:
            return -(usage * 0.001)
    
    def _generate_fallback_forecast(self, 
                                  groundwater_level: float,
                                  rainfall: float,
                                  usage: float,
                                  time_horizon: str) -> List[Dict]:
        """Generate fallback forecast when models are not available"""
        
        days = 30 if time_horizon == "1_month" else 90 if time_horizon == "3_months" else 180
        forecast_data = []
        current_gwl = groundwater_level
        
        for i in range(days):
            date = datetime.now() + timedelta(days=i)
            
            # Simple seasonal model
            seasonal_factor = 1 + 0.2 * np.sin(2 * np.pi * date.dayofyear / 365)
            rainfall_effect = (rainfall / 100) * seasonal_factor * np.random.uniform(0.8, 1.2)
            usage_effect = (usage / 1000) * np.random.uniform(0.9, 1.1)
            
            current_gwl += rainfall_effect - usage_effect
            current_gwl = max(0, current_gwl)
            
            forecast_data.append({
                "date": date.strftime("%Y-%m-%d"),
                "groundwater": round(current_gwl, 2)
            })
        
        return forecast_data
    
    def get_model_info(self) -> Dict:
        """Get information about loaded models"""
        return {
            'loaded_models': list(self.models.keys()),
            'metadata': self.metadata,
            'model_count': len(self.models)
        }

# Global instance
ml_service = None

def get_ml_service() -> GroundwaterMLService:
    """Get or create the global ML service instance"""
    global ml_service
    if ml_service is None:
        ml_service = GroundwaterMLService()
    return ml_service
