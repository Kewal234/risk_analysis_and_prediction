"""FastAPI application for RapidQuake."""

import asyncio
import logging
import sys
from datetime import datetime
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend import alert_service, database, models, region_service, schemas, usgs_service
from backend.ai_service import ai_risk_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="RapidQuake",
    description="AI-based earthquake risk analysis and alert system",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    models.init_db()
    asyncio.create_task(sync_earthquakes_background())
    logger.info("RapidQuake backend started")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("RapidQuake backend stopped")


@app.get("/health", response_model=schemas.HealthResponse)
async def health_check(db: Session = Depends(models.get_db)):
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    sync_status = await usgs_service.get_sync_status()
    return {
        "status": "healthy",
        "database": db_status,
        "api_version": "1.0.0",
        "usgs_sync_active": True,
        "last_sync": sync_status["last_sync"],
    }


@app.post("/predict", response_model=schemas.PredictResponse)
async def predict_risk(earthquake: schemas.PredictRequest):
    """
    Classify earthquake severity risk from known seismic parameters.

    RapidQuake does not predict earthquakes before they occur.
    """
    try:
        prediction = ai_risk_service.predict(earthquake.model_dump())
        alert_data = alert_service.build_alert_response(prediction["risk_level"])
        return {**prediction, **alert_data}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.error(f"Prediction failed: {exc}")
        raise HTTPException(status_code=500, detail="Prediction failed") from exc


@app.get("/earthquakes", response_model=list[schemas.EarthquakeResponse])
async def get_earthquakes(limit: int = 100, db: Session = Depends(models.get_db)):
    return database.EarthquakeDB.get_all_earthquakes(db, limit=limit)


@app.get("/latest", response_model=list[schemas.EarthquakeResponse])
async def get_latest_earthquakes(
    hours: int = 24,
    limit: int = 10,
    db: Session = Depends(models.get_db),
):
    return database.EarthquakeDB.get_latest_earthquakes(db, hours=hours, limit=limit)


@app.get("/high-risk", response_model=list[schemas.HighRiskEarthquake])
async def get_high_risk_earthquakes(limit: int = 50, db: Session = Depends(models.get_db)):
    earthquakes = database.EarthquakeDB.get_high_risk_earthquakes(db, limit=limit)

    result = []
    for eq in earthquakes:
        reason = []
        if eq.magnitude > 5.5:
            reason.append(f"High magnitude ({eq.magnitude})")
        if eq.ai_risk_level == "HIGH":
            reason.append(f"High ML risk ({int(eq.confidence)}%)")

        result.append(
            schemas.HighRiskEarthquake(
                id=eq.id,
                magnitude=eq.magnitude,
                location=eq.location,
                latitude=eq.latitude,
                longitude=eq.longitude,
                depth=eq.depth,
                timestamp=eq.timestamp,
                reason=" + ".join(reason) if reason else "High risk",
            )
        )

    return result


@app.get("/statistics")
async def get_statistics(db: Session = Depends(models.get_db)):
    stats = database.EarthquakeDB.get_statistics(db)
    stats["last_updated"] = datetime.utcnow()
    return stats


@app.get("/region-statistics", response_model=list[schemas.RegionStats])
async def get_region_statistics(sort_by: str = "events", limit: int = 10):
    region_stats = region_service.get_region_stats()

    if sort_by == "magnitude":
        sorted_stats = sorted(region_stats, key=lambda item: item["avg_magnitude"], reverse=True)
    else:
        sorted_stats = sorted(region_stats, key=lambda item: item["events"], reverse=True)

    return sorted_stats[:limit]


@app.get("/region-analytics", response_model=list[schemas.RegionAnalytics])
async def get_region_analytics(sort_by: str = "risk", limit: int = 12):
    """
    Analyze historical regional seismic activity from earthquake_dataset.csv.

    This endpoint estimates regional risk tendencies from existing records only.
    It does not predict future earthquakes before occurrence.
    """
    region_analytics = region_service.get_region_analytics()

    if sort_by == "events":
        sorted_analytics = sorted(region_analytics, key=lambda item: item["events"], reverse=True)
    elif sort_by == "magnitude":
        sorted_analytics = sorted(region_analytics, key=lambda item: item["max_magnitude"], reverse=True)
    else:
        sorted_analytics = sorted(
            region_analytics,
            key=lambda item: (
                region_service.RISK_RANK.get(item["risk_trend"], 0),
                item["high_risk_frequency"],
                item["events"],
                item["avg_magnitude"],
            ),
            reverse=True,
        )

    return sorted_analytics[:limit]


@app.get("/region-analysis", response_model=schemas.RegionAnalytics)
async def search_region_analysis(region: str):
    """
    Search one region and analyze historical seismic risk intelligence.

    This endpoint uses existing earthquake_dataset.csv records only.
    It does not predict future earthquakes before occurrence.
    """
    analysis = region_service.get_region_analysis(region)
    if not analysis:
        raise HTTPException(status_code=404, detail=f"No historical records found for region '{region}'")
    return analysis


@app.get("/earthquakes/{earthquake_id}", response_model=schemas.EarthquakeResponse)
async def get_earthquake(earthquake_id: int, db: Session = Depends(models.get_db)):
    earthquake = database.EarthquakeDB.get_earthquake_by_id(db, earthquake_id)
    if not earthquake:
        raise HTTPException(status_code=404, detail="Earthquake not found")
    return earthquake


@app.get("/search/location")
async def search_by_location(
    latitude: float,
    longitude: float,
    radius_km: float = 100,
    db: Session = Depends(models.get_db),
):
    return database.EarthquakeDB.get_earthquakes_by_location(db, latitude, longitude, radius_km)


@app.post("/sync-usgs")
async def manual_sync(db: Session = Depends(models.get_db)):
    try:
        earthquakes = await usgs_service.fetch_earthquakes()
        predictions = ai_risk_service.predict_many(earthquakes)

        saved_count = 0
        for eq_data, prediction in zip(earthquakes, predictions):
            eq_data["ai_risk_level"] = prediction["risk_level"]
            eq_data["confidence"] = prediction["confidence"]
            database.EarthquakeDB.create_earthquake(db, eq_data)
            saved_count += 1

        return {
            "status": "success",
            "fetched": len(earthquakes),
            "saved": saved_count,
            "last_sync": datetime.utcnow(),
        }
    except Exception as exc:
        logger.error(f"USGS sync failed: {exc}")
        raise HTTPException(status_code=500, detail="USGS sync failed") from exc


@app.get("/sync-status")
async def get_sync_status():
    return await usgs_service.get_sync_status()


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": datetime.utcnow().isoformat(),
        },
    )


@app.get("/")
async def root():
    return {
        "name": "RapidQuake",
        "version": "1.0.0",
        "description": (
            "Classifies earthquake severity risk from known seismic parameters. "
            "It does not predict earthquakes before they occur."
        ),
        "endpoints": {
            "POST /predict": "Classify earthquake severity risk",
            "GET /health": "Health check",
            "GET /earthquakes": "Get stored USGS earthquakes",
            "GET /latest": "Get latest stored earthquakes",
            "GET /high-risk": "Get high-risk stored earthquakes",
            "GET /region-analytics": "Analyze historical regional seismic risk tendencies",
            "GET /region-analysis": "Search one region for historical seismic intelligence",
            "POST /sync-usgs": "Fetch latest USGS data",
            "GET /docs": "Interactive API documentation",
        },
    }


async def sync_earthquakes_background():
    """Fetch USGS data and store records with Random Forest risk classification."""
    while True:
        try:
            if await usgs_service.should_sync():
                earthquakes = await usgs_service.fetch_earthquakes()
                predictions = ai_risk_service.predict_many(earthquakes)

                db = models.SessionLocal()
                try:
                    for eq_data, prediction in zip(earthquakes, predictions):
                        eq_data["ai_risk_level"] = prediction["risk_level"]
                        eq_data["confidence"] = prediction["confidence"]
                        database.EarthquakeDB.create_earthquake(db, eq_data)
                    logger.info(f"Saved {len(earthquakes)} USGS records")
                finally:
                    db.close()

                await asyncio.sleep(5 * 60)
            else:
                await asyncio.sleep(30)
        except Exception as exc:
            logger.error(f"Background sync failed: {exc}")
            await asyncio.sleep(60)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info",
    )
