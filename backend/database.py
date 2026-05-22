"""Database operations for stored earthquake records."""

from datetime import datetime, timedelta
import logging
import math

from sqlalchemy import and_, desc
from sqlalchemy.orm import Session

from backend import models

logger = logging.getLogger(__name__)


class EarthquakeDB:
    """Small data-access layer for earthquake records."""

    @staticmethod
    def create_earthquake(db: Session, earthquake_data: dict) -> models.Earthquake:
        existing = db.query(models.Earthquake).filter(
            models.Earthquake.usgs_id == earthquake_data["usgs_id"]
        ).first()

        if existing:
            existing.updated_at = datetime.utcnow()
            db.commit()
            return existing

        earthquake = models.Earthquake(
            usgs_id=earthquake_data["usgs_id"],
            magnitude=earthquake_data["magnitude"],
            location=earthquake_data["location"],
            timestamp=earthquake_data["timestamp"],
            depth=earthquake_data["depth"],
            latitude=earthquake_data["latitude"],
            longitude=earthquake_data["longitude"],
            is_high_risk=(
                earthquake_data["magnitude"] > 5.5
                or earthquake_data.get("ai_risk_level", "").upper() == "HIGH"
            ),
            ai_risk_level=earthquake_data.get("ai_risk_level", "LOW"),
            confidence=earthquake_data.get("confidence", 0.0),
        )

        db.add(earthquake)
        db.commit()
        db.refresh(earthquake)

        logger.info(
            "Saved earthquake: %s (magnitude %.1f)",
            earthquake.location,
            earthquake.magnitude,
        )
        return earthquake

    @staticmethod
    def get_all_earthquakes(db: Session, limit: int = 100) -> list[models.Earthquake]:
        return db.query(models.Earthquake).order_by(
            desc(models.Earthquake.timestamp)
        ).limit(limit).all()

    @staticmethod
    def get_latest_earthquakes(
        db: Session,
        hours: int = 24,
        limit: int = 10,
    ) -> list[models.Earthquake]:
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        return db.query(models.Earthquake).filter(
            models.Earthquake.timestamp >= cutoff_time
        ).order_by(desc(models.Earthquake.timestamp)).limit(limit).all()

    @staticmethod
    def get_high_risk_earthquakes(
        db: Session,
        limit: int = 50,
    ) -> list[models.Earthquake]:
        return db.query(models.Earthquake).filter(
            (models.Earthquake.is_high_risk == True)
            | (models.Earthquake.ai_risk_level == "HIGH")
        ).order_by(desc(models.Earthquake.magnitude)).limit(limit).all()

    @staticmethod
    def get_earthquake_by_id(
        db: Session,
        earthquake_id: int,
    ) -> models.Earthquake | None:
        return db.query(models.Earthquake).filter(
            models.Earthquake.id == earthquake_id
        ).first()

    @staticmethod
    def get_earthquakes_by_location(
        db: Session,
        latitude: float,
        longitude: float,
        radius_km: float = 100,
    ) -> list[models.Earthquake]:
        """Return records near a coordinate using a simple bounding box."""
        lat_offset = radius_km / 111.0
        lon_offset = radius_km / (111.0 * abs(math.cos(math.radians(latitude))))

        return db.query(models.Earthquake).filter(
            and_(
                models.Earthquake.latitude >= latitude - lat_offset,
                models.Earthquake.latitude <= latitude + lat_offset,
                models.Earthquake.longitude >= longitude - lon_offset,
                models.Earthquake.longitude <= longitude + lon_offset,
            )
        ).order_by(desc(models.Earthquake.timestamp)).all()

    @staticmethod
    def get_statistics(db: Session) -> dict:
        total = db.query(models.Earthquake).count()
        high_risk = db.query(models.Earthquake).filter(
            models.Earthquake.is_high_risk == True
        ).count()

        magnitudes = [
            earthquake.magnitude
            for earthquake in db.query(models.Earthquake).all()
        ]

        return {
            "total_earthquakes": total,
            "high_risk_count": high_risk,
            "average_magnitude": sum(magnitudes) / len(magnitudes)
            if magnitudes
            else 0,
            "max_magnitude": max(magnitudes) if magnitudes else 0,
            "min_magnitude": min(magnitudes) if magnitudes else 0,
        }
