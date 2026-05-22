"""Pydantic schemas for RapidQuake API requests and responses."""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class EarthquakeBase(BaseModel):
    """Base earthquake schema with common fields"""
    magnitude: float
    depth: float
    latitude: float
    longitude: float
    location: str
    timestamp: datetime


class PredictRequest(BaseModel):
    """Request body for seismic risk classification."""
    magnitude: float = Field(..., ge=-2, le=10)
    depth: float = Field(..., ge=0)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class PredictResponse(BaseModel):
    """Risk classification response."""
    risk_level: str
    confidence: int
    alert: str


class EarthquakeResponse(EarthquakeBase):
    """Schema for returning earthquake data in API responses"""
    id: int
    usgs_id: str
    is_high_risk: bool
    ai_risk_level: str
    confidence: float
    created_at: datetime

    class Config:
        from_attributes = True


class HighRiskEarthquake(BaseModel):
    """Schema for high-risk earthquakes"""
    id: int
    magnitude: float
    location: str
    latitude: float
    longitude: float
    depth: float
    timestamp: datetime
    reason: str  # Why it's high risk


class EarthquakeStats(BaseModel):
    """Schema for statistics"""
    total_earthquakes: int
    high_risk_count: int
    average_magnitude: float
    max_magnitude: float
    last_updated: datetime


class RegionStats(BaseModel):
    """Schema for region-wise earthquake analytics."""
    region: str
    events: int
    avg_magnitude: float
    highest_risk: str


class RegionAnalytics(BaseModel):
    """Schema for AI-assisted regional seismic intelligence."""
    region: str
    events: int
    avg_magnitude: float
    max_magnitude: float
    avg_depth: float
    high_risk_frequency: int
    risk_trend: str
    insight: str


class HealthResponse(BaseModel):
    """Schema for health check"""
    status: str
    database: str
    api_version: str
    usgs_sync_active: bool
    last_sync: Optional[datetime]
