"""
PHASE 2: DOWNLOAD HISTORICAL EARTHQUAKE DATASET
earthquake_complete_system/phase2_download_dataset.py

This script downloads 10 years of historical earthquake data from USGS
and saves it as earthquake_dataset.csv

Run this AFTER Phase 1 is working:
    python phase2_download_dataset.py
"""

import httpx
import pandas as pd
import requests
import json
import logging
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==================== CONFIGURATION ====================

# USGS API endpoint for historical data
USGS_API_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"

# How many years back to download
YEARS_BACK = 1

# Output file
OUTPUT_FILE = "data/earthquake_dataset.csv"


# ==================== PHASE 2: DATASET DOWNLOAD ====================

class EarthquakeDatasetDownloader:
    """Download historical earthquake data from USGS"""

    def __init__(self, years_back: int = 10):
        self.years_back = years_back
        self.api_url = USGS_API_URL
        self.earthquakes = []

    def download_by_year(self) -> list:
        """
        Download earthquakes year by year
        USGS has a 20,000 result limit per query, so we download in chunks
        """
        logger.info(f"📥 Starting download of {self.years_back} years of earthquake data...")
        
        all_earthquakes = []
        
        # Calculate date range
        end_date = datetime.now()
        
        for year_offset in range(self.years_back):
            start_date = end_date - timedelta(days=365)
            
            logger.info(f"📅 Downloading {start_date.year} data...")
            
            earthquakes = self._fetch_earthquakes(start_date, end_date)
            all_earthquakes.extend(earthquakes)
            
            logger.info(f"   ✅ Found {len(earthquakes)} earthquakes in {start_date.year}")
            
            end_date = start_date

        return all_earthquakes

    def _fetch_earthquakes(self, start_date: datetime, end_date: datetime) -> list:
        """
        Fetch earthquakes for a date range from USGS API
        
        USGS Query format:
        https://earthquake.usgs.gov/fdsnws/event/1/query?starttime=2023-01-01&endtime=2024-01-01&format=geojson&limit=20000
        """
        params = {
            "starttime": start_date.strftime("%Y-%m-%d"),
            "endtime": end_date.strftime("%Y-%m-%d"),
            "format": "geojson",
            "limit": 20000,  # Max allowed by USGS
            "orderby": "time"
        }

        try:
            logger.info(f"   🔄 Fetching from USGS API...")
            response = requests.get(self.api_url, params=params, timeout=60.0)
            response.raise_for_status()

            data = response.json()
            features = data.get("features", [])

            earthquakes = []
            for feature in features:
                try:
                    earthquake = self._parse_feature(feature)
                    if earthquake:
                        earthquakes.append(earthquake)
                except Exception as e:
                    logger.warning(f"   ⚠️  Could not parse earthquake: {e}")
                    continue

            return earthquakes

        except requests.HTTPError as e:
            logger.error(f"   ❌ HTTP Error: {e}")
            return []
        except Exception as e:
            logger.error(f"   ❌ Error fetching data: {e}")
            return []

    def _parse_feature(self, feature: dict) -> dict:
        """Parse GeoJSON feature to earthquake data"""
        try:
            props = feature.get("properties", {})
            coords = feature.get("geometry", {}).get("coordinates", [])

            magnitude = props.get("mag")
            
            # Skip if no magnitude
            if magnitude is None:
                return None

            # Extract coordinates
            longitude = coords[0] if len(coords) > 0 else None
            latitude = coords[1] if len(coords) > 1 else None
            depth = coords[2] if len(coords) > 2 else None

            # Convert timestamp
            timestamp_ms = props.get("time", 0)
            timestamp = datetime.fromtimestamp(timestamp_ms / 1000)

            return {
                "usgs_id": feature.get("id", ""),
                "magnitude": magnitude,
                "depth": depth,
                "latitude": latitude,
                "longitude": longitude,
                "location": props.get("place", "Unknown"),
                "timestamp": timestamp,
                "felt_reports": props.get("felt"),
                "tsunami": props.get("tsunami", 0),
                "mmi": props.get("mmi"),
                "alert": props.get("alert", "None")
            }

        except Exception as e:
            logger.warning(f"Parse error: {e}")
            return None

    def download_and_save(self, output_file: str):
        """Download all data and save to CSV"""
        logger.info(f"🎯 Starting Phase 2: Dataset Download")
        logger.info(f"📊 Target: {self.years_back} years of earthquake data")
        logger.info(f"💾 Output: {output_file}")
        logger.info("")

        # Download data
        earthquakes = self.download_by_year()

        if not earthquakes:
            logger.error("❌ No earthquakes downloaded! Check your internet connection.")
            return

        # Create DataFrame
        logger.info(f"\n📊 Processing {len(earthquakes)} earthquakes...")
        df = pd.DataFrame(earthquakes)

        # Data cleaning
        logger.info("🧹 Cleaning data...")
        
        # Remove duplicates
        df = df.drop_duplicates(subset=['usgs_id'])
        
        # Handle missing values
        df['felt_reports'] = df['felt_reports'].fillna(0)
        df['tsunami'] = df['tsunami'].fillna(0)
        df['mmi'] = df['mmi'].fillna(0)
        df['alert'] = df['alert'].fillna('None')

        # Sort by timestamp
        df = df.sort_values('timestamp', ascending=False)

        # Save to CSV
        logger.info(f"💾 Saving to {output_file}...")
        df.to_csv(output_file, index=False)

        # Display summary
        logger.info("\n✅ PHASE 2 COMPLETE!\n")
        logger.info(f"📊 Dataset Summary:")
        logger.info(f"   Total records: {len(df)}")
        logger.info(f"   Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
        logger.info(f"   Magnitude range: {df['magnitude'].min():.1f} to {df['magnitude'].max():.1f}")
        logger.info(f"   Locations: {df['location'].nunique()}")
        logger.info(f"   Countries: Multiple regions worldwide")
        logger.info(f"\n💾 File saved: {output_file}")
        logger.info(f"📦 File size: {df.memory_usage(deep=True).sum() / 1024:.2f} KB")
        
        # Show sample data
        logger.info(f"\n📋 Sample Data (first 5 rows):")
        logger.info(f"\n{df.head().to_string()}")

        return df


# ==================== MAIN EXECUTION ====================

def main():
    """Run Phase 2 dataset download"""
    
    downloader = EarthquakeDatasetDownloader(years_back=YEARS_BACK)
    downloader.download_and_save(OUTPUT_FILE)


if __name__ == "__main__":
    logger.info("""
╔════════════════════════════════════════════════════════════╗
║        PHASE 2: EARTHQUAKE DATASET DOWNLOAD                ║
║                                                            ║
║   This will download 10 years of historical earthquake    ║
║   data from USGS and save as earthquake_dataset.csv      ║
║                                                            ║
║   Time: ~5-10 minutes (depends on internet speed)        ║
║   Size: ~20-30 MB                                         ║
╚════════════════════════════════════════════════════════════╝
""")

    main()

    logger.info("""
╔════════════════════════════════════════════════════════════╗
║              NEXT STEPS                                    ║
║                                                            ║
║  1. Check data/earthquake_dataset.csv                     ║
║  2. Move to Phase 3: AI Model Training                    ║
║                                                            ║
║  Run:  python phase3_train_ai_model.py                   ║
╚════════════════════════════════════════════════════════════╝
""")
