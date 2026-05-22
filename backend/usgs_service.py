"""Fetch live earthquake data from the USGS API."""

from datetime import datetime, timedelta
from typing import Optional
import logging

import httpx

logger = logging.getLogger(__name__)

USGS_API_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"


class USGSService:
    """Service responsible only for retrieving and parsing USGS data."""

    def __init__(self) -> None:
        self.api_url = USGS_API_URL
        self.last_sync: Optional[datetime] = None
        self.sync_interval_minutes = 5

    async def fetch_earthquakes(self) -> list[dict]:
        try:
            logger.info("Fetching earthquakes from USGS API")
            async with httpx.AsyncClient() as client:
                response = await client.get(self.api_url, timeout=30.0)
                response.raise_for_status()

            earthquakes = self._parse_usgs_response(response.json())
            self.last_sync = datetime.utcnow()
            logger.info(f"Fetched {len(earthquakes)} earthquakes from USGS")
            return earthquakes
        except httpx.HTTPError as exc:
            logger.error(f"HTTP error fetching from USGS: {exc}")
            return []
        except Exception as exc:
            logger.error(f"Error fetching earthquakes: {exc}")
            return []

    def _parse_usgs_response(self, geojson_data: dict) -> list[dict]:
        earthquakes = []

        for feature in geojson_data.get("features", []):
            props = feature.get("properties", {})
            coords = feature.get("geometry", {}).get("coordinates", [])
            magnitude = props.get("mag")

            if magnitude is None:
                continue

            earthquakes.append({
                "usgs_id": feature.get("id", ""),
                "magnitude": magnitude,
                "location": props.get("place", "Unknown"),
                "timestamp": datetime.fromtimestamp((props.get("time") or 0) / 1000),
                "depth": coords[2] if len(coords) > 2 else 0,
                "latitude": coords[1] if len(coords) > 1 else 0,
                "longitude": coords[0] if len(coords) > 0 else 0,
            })

        return earthquakes

    async def should_sync(self) -> bool:
        if self.last_sync is None:
            return True

        return datetime.utcnow() - self.last_sync >= timedelta(minutes=self.sync_interval_minutes)

    async def get_sync_status(self) -> dict:
        return {
            "last_sync": self.last_sync,
            "sync_interval_minutes": self.sync_interval_minutes,
            "next_sync": (
                self.last_sync + timedelta(minutes=self.sync_interval_minutes)
                if self.last_sync
                else datetime.utcnow()
            ),
        }


usgs_service = USGSService()


async def fetch_earthquakes() -> list[dict]:
    return await usgs_service.fetch_earthquakes()


async def get_sync_status() -> dict:
    return await usgs_service.get_sync_status()


async def should_sync() -> bool:
    return await usgs_service.should_sync()
