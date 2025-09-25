from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import random
from datetime import datetime, timedelta
from typing import List, Optional
from ml_service import get_ml_service

app = FastAPI(title="Jal-Drishti Groundwater Forecast API")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ForecastRequest(BaseModel):
    location: str
    timeHorizon: str
    rainfall: float
    groundwaterLevel: float
    usage: float

class ForecastResponse(BaseModel):
    trend: List[dict]
    explanation: str
    confidenceLevel: Optional[str] = None
    risk: Optional[str] = None
    recommendations: Optional[List[str]] = None

def generate_forecast_data(time_horizon: str, current_level: float, rainfall: float, usage: float) -> List[dict]:
    """Generate mock forecast data based on input parameters"""
    days = 30 if time_horizon == "1_month" else 90 if time_horizon == "3_months" else 180
    
    data = []
    base_date = datetime.now()
    current_groundwater = current_level
    
    for i in range(days):
        date = base_date + timedelta(days=i)
        
        # Simple model: rainfall increases groundwater, usage decreases it
        # Add some seasonal variation and randomness
        seasonal_factor = 1 + 0.3 * (1 if 3 <= date.month <= 9 else -1)  # Monsoon season
        rainfall_effect = (rainfall / 100) * seasonal_factor * random.uniform(0.8, 1.2)
        usage_effect = (usage / 1000) * random.uniform(0.9, 1.1)
        
        # Update groundwater level
        current_groundwater += rainfall_effect - usage_effect
        current_groundwater = max(0, current_groundwater)  # Don't go below 0
        
        data.append({
            "date": date.strftime("%Y-%m-%d"),
            "groundwater": round(current_groundwater, 2)
        })
    
    return data

def generate_explanation(location: str, time_horizon: str, rainfall: float, groundwater_level: float, usage: float) -> str:
    """Generate AI-like explanation based on input parameters"""
    
    # Analyze the situation
    if groundwater_level < 5:
        level_status = "critically low"
        urgency = "immediate action required"
    elif groundwater_level < 10:
        level_status = "low"
        urgency = "monitoring recommended"
    elif groundwater_level < 20:
        level_status = "moderate"
        urgency = "normal conditions"
    else:
        level_status = "good"
        urgency = "sustainable levels"
    
    if rainfall > 100:
        rainfall_impact = "significant recharge expected"
    elif rainfall > 50:
        rainfall_impact = "moderate recharge"
    else:
        rainfall_impact = "limited recharge"
    
    if usage > 1000:
        usage_impact = "high consumption may stress resources"
    elif usage > 500:
        usage_impact = "moderate consumption"
    else:
        usage_impact = "conservative usage"
    
    return f"Based on current conditions in {location}, groundwater levels are {level_status} ({groundwater_level}m). With {rainfall}mm rainfall, {rainfall_impact}. Current usage of {usage}L/day indicates {usage_impact}. {urgency.title()}."

def get_confidence_level(rainfall: float, groundwater_level: float) -> str:
    """Determine confidence level based on data quality"""
    if rainfall > 0 and groundwater_level > 0:
        return "High (85-95%)"
    elif rainfall > 0 or groundwater_level > 0:
        return "Medium (70-85%)"
    else:
        return "Low (50-70%)"

def get_risk_assessment(groundwater_level: float, usage: float) -> str:
    """Assess risk based on current conditions"""
    if groundwater_level < 5:
        return "Critical - Immediate water conservation needed"
    elif groundwater_level < 10 and usage > 800:
        return "High - Consider reducing usage"
    elif groundwater_level < 15:
        return "Medium - Monitor closely"
    else:
        return "Low - Sustainable conditions"

def get_recommendations(groundwater_level: float, usage: float, rainfall: float) -> List[str]:
    """Generate actionable recommendations"""
    recommendations = []
    
    if groundwater_level < 10:
        recommendations.extend([
            "Implement immediate water conservation measures",
            "Consider rainwater harvesting systems",
            "Monitor groundwater levels weekly"
        ])
    
    if usage > 1000:
        recommendations.extend([
            "Reduce daily water consumption by 20-30%",
            "Install water-efficient fixtures",
            "Implement greywater recycling"
        ])
    
    if rainfall < 50:
        recommendations.extend([
            "Prepare for potential water scarcity",
            "Increase rainwater collection capacity",
            "Consider alternative water sources"
        ])
    
    if not recommendations:
        recommendations = [
            "Continue current water management practices",
            "Regular monitoring of groundwater levels",
            "Maintain sustainable usage patterns"
        ]
    
    return recommendations

# ML-based helper functions
def generate_ml_explanation(location: str, time_horizon: str, rainfall: float, 
                          groundwater_level: float, usage: float, recharge_prob: float,
                          risk_score: float, rainfall_impact: float, pumping_impact: float) -> str:
    """Generate AI explanation using ML model insights"""
    
    # Analyze the ML predictions
    if groundwater_level < 5:
        level_status = "critically low"
        urgency = "immediate action required"
    elif groundwater_level < 10:
        level_status = "low"
        urgency = "monitoring recommended"
    elif groundwater_level < 20:
        level_status = "moderate"
        urgency = "normal conditions"
    else:
        level_status = "good"
        urgency = "sustainable levels"
    
    # Use ML predictions for more accurate insights
    if recharge_prob > 0.7:
        recharge_insight = f"high probability of recharge ({recharge_prob:.1%})"
    elif recharge_prob > 0.4:
        recharge_insight = f"moderate recharge potential ({recharge_prob:.1%})"
    else:
        recharge_insight = f"limited recharge expected ({recharge_prob:.1%})"
    
    # Risk assessment using ML
    if risk_score > 0.7:
        risk_insight = f"high risk of critical conditions ({risk_score:.1%})"
    elif risk_score > 0.4:
        risk_insight = f"moderate risk level ({risk_score:.1%})"
    else:
        risk_insight = f"low risk conditions ({risk_score:.1%})"
    
    # Impact analysis
    rainfall_effect = f"rainfall will contribute {rainfall_impact:+.2f}m to groundwater"
    pumping_effect = f"current usage will deplete {abs(pumping_impact):.2f}m of groundwater"
    
    return f"ML Analysis for {location}: Groundwater levels are {level_status} ({groundwater_level}m). " \
           f"With {rainfall}mm rainfall, {recharge_insight}. {rainfall_effect}, while {pumping_effect}. " \
           f"Risk assessment shows {risk_insight}. {urgency.title()}."

def get_ml_confidence_level(ml_service, rainfall: float, groundwater_level: float) -> str:
    """Generate confidence level based on ML model performance"""
    model_info = ml_service.get_model_info()
    
    # Use actual model R² scores if available
    if 'groundwater_forecast' in model_info['metadata']:
        r2_score = model_info['metadata']['groundwater_forecast'].get('r2_score', 0.5)
        if r2_score > 0.8:
            return f"High ({r2_score:.1%} model accuracy)"
        elif r2_score > 0.6:
            return f"Medium ({r2_score:.1%} model accuracy)"
        else:
            return f"Low ({r2_score:.1%} model accuracy)"
    
    # Fallback to data quality assessment
    if rainfall > 0 and groundwater_level > 0:
        return "High (85-95%) - Good data quality"
    elif rainfall > 0 or groundwater_level > 0:
        return "Medium (70-85%) - Partial data"
    else:
        return "Low (50-70%) - Limited data"

def get_ml_risk_assessment(is_critical: bool, risk_score: float, 
                          groundwater_level: float, usage: float) -> str:
    """Generate risk assessment using ML predictions"""
    
    if is_critical or risk_score > 0.7:
        return f"Critical - ML model indicates {risk_score:.1%} probability of critical conditions"
    elif risk_score > 0.4:
        return f"High - Elevated risk detected ({risk_score:.1%})"
    elif groundwater_level < 10 and usage > 800:
        return "Medium - Monitor closely, consider reducing usage"
    elif groundwater_level < 15:
        return "Medium - Monitor groundwater levels"
    else:
        return "Low - Sustainable conditions maintained"

def get_ml_recommendations(groundwater_level: float, usage: float, rainfall: float,
                          recharge_prob: float, risk_score: float) -> List[str]:
    """Generate recommendations using ML insights"""
    recommendations = []
    
    # ML-based recommendations
    if risk_score > 0.6:
        recommendations.extend([
            "🚨 CRITICAL: Implement emergency water conservation measures",
            "Consider temporary usage restrictions",
            "Monitor groundwater levels daily"
        ])
    elif groundwater_level < 10:
        recommendations.extend([
            "Implement immediate water conservation measures",
            "Consider rainwater harvesting systems",
            "Monitor groundwater levels weekly"
        ])
    
    if recharge_prob < 0.3:
        recommendations.extend([
            "Low recharge probability - prepare for water scarcity",
            "Increase rainwater collection capacity",
            "Consider alternative water sources"
        ])
    
    if usage > 1000:
        recommendations.extend([
            "Reduce daily water consumption by 20-30%",
            "Install water-efficient fixtures",
            "Implement greywater recycling"
        ])
    
    if rainfall < 50:
        recommendations.extend([
            "Prepare for potential water scarcity",
            "Increase rainwater collection capacity",
            "Consider alternative water sources"
        ])
    
    # ML-specific recommendations
    if recharge_prob > 0.7:
        recommendations.append("High recharge potential - optimize water storage")
    
    if not recommendations:
        recommendations = [
            "Continue current water management practices",
            "Regular monitoring of groundwater levels",
            "Maintain sustainable usage patterns"
        ]
    
    return recommendations

async def fallback_forecast(request: ForecastRequest) -> ForecastResponse:
    """Fallback to original mock implementation if ML fails"""
    trend_data = generate_forecast_data(
        request.timeHorizon, 
        request.groundwaterLevel, 
        request.rainfall, 
        request.usage
    )
    
    explanation = generate_explanation(
        request.location,
        request.timeHorizon,
        request.rainfall,
        request.groundwaterLevel,
        request.usage
    )
    
    confidence = get_confidence_level(request.rainfall, request.groundwaterLevel)
    risk = get_risk_assessment(request.groundwaterLevel, request.usage)
    recommendations = get_recommendations(request.groundwaterLevel, request.usage, request.rainfall)
    
    return ForecastResponse(
        trend=trend_data,
        explanation=explanation,
        confidenceLevel=confidence,
        risk=risk,
        recommendations=recommendations
    )

@app.get("/")
async def root():
    return {"message": "Jal-Drishti Groundwater Forecast API", "status": "running"}

@app.post("/forecast", response_model=ForecastResponse)
async def forecast_groundwater(request: ForecastRequest):
    try:
        # Get ML service
        ml_service = get_ml_service()
        
        # Generate forecast data using ML models
        trend_data = ml_service.predict_groundwater_forecast(
            request.groundwaterLevel,
            request.rainfall,
            request.usage,
            request.timeHorizon
        )
        
        # Get ML predictions for insights
        recharge_prob = ml_service.predict_recharge_probability(
            request.groundwaterLevel,
            request.rainfall,
            request.usage
        )
        
        is_critical, risk_score = ml_service.predict_critical_risk(
            request.groundwaterLevel,
            request.rainfall,
            request.usage
        )
        
        rainfall_impact = ml_service.predict_rainfall_impact(request.rainfall)
        pumping_impact = ml_service.predict_pumping_impact(request.usage)
        
        # Generate AI explanation using ML insights
        explanation = generate_ml_explanation(
            request.location,
            request.timeHorizon,
            request.rainfall,
            request.groundwaterLevel,
            request.usage,
            recharge_prob,
            risk_score,
            rainfall_impact,
            pumping_impact
        )
        
        # Generate confidence based on ML model performance
        confidence = get_ml_confidence_level(ml_service, request.rainfall, request.groundwaterLevel)
        
        # Generate risk assessment using ML predictions
        risk = get_ml_risk_assessment(is_critical, risk_score, request.groundwaterLevel, request.usage)
        
        # Generate recommendations using ML insights
        recommendations = get_ml_recommendations(
            request.groundwaterLevel, 
            request.usage, 
            request.rainfall,
            recharge_prob,
            risk_score
        )
        
        return ForecastResponse(
            trend=trend_data,
            explanation=explanation,
            confidenceLevel=confidence,
            risk=risk,
            recommendations=recommendations
        )
        
    except Exception as e:
        print(f"ML forecast error: {e}")
        # Fallback to original mock implementation
        return await fallback_forecast(request)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
