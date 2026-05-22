"""Region-wise analytics from the local earthquake dataset CSV."""

from collections import defaultdict
import csv
from functools import lru_cache
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / "data" / "earthquake_dataset.csv"

REGION_ALIASES = {
    "CA": "California",
    "AK": "Alaska",
    "HI": "Hawaii",
    "NV": "Nevada",
    "UT": "Utah",
    "TX": "Texas",
    "WA": "Washington",
    "OR": "Oregon",
    "ID": "Idaho",
    "OK": "Oklahoma",
}

RISK_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3}


def extract_region(location: str) -> str:
    """Extract a readable region from USGS-style location text."""
    if not location:
        return "Unknown"

    parts = [part.strip() for part in location.split(",") if part.strip()]
    if len(parts) > 1:
        region = parts[-1]
    else:
        region = location.strip()

    return REGION_ALIASES.get(region, region)


def normalize_region_query(value: str) -> str:
    """Normalize region names for user search and alias matching."""
    normalized = (value or "").strip()
    return REGION_ALIASES.get(normalized.upper(), normalized).casefold()


def classify_risk(magnitude: float, depth: float) -> str:
    """Simple severity classification matching the training script rules."""
    if magnitude >= 6.0 or (magnitude >= 5.5 and depth <= 70):
        return "HIGH"
    if magnitude >= 4.5:
        return "MEDIUM"
    return "LOW"


def classify_region_risk(events: int, avg_magnitude: float, max_magnitude: float, high_risk_frequency: int) -> str:
    """Estimate regional risk tendency from historical dataset patterns."""
    if (
        high_risk_frequency >= 3
        or max_magnitude >= 6.5
        or (events >= 20 and avg_magnitude >= 4.5)
        or (events >= 40 and high_risk_frequency >= 1)
    ):
        return "HIGH"
    if high_risk_frequency >= 1 or max_magnitude >= 5.5 or avg_magnitude >= 4.2 or events >= 15:
        return "MEDIUM"
    return "LOW"


def build_region_insight(region: str, events: int, avg_magnitude: float, max_magnitude: float, high_risk_frequency: int, risk_trend: str) -> str:
    """Create a concise, realistic AI-style regional insight without forecasting."""
    if risk_trend == "HIGH":
        if high_risk_frequency >= 3:
            return f"{region} shows repeated high-risk earthquake activity in the historical dataset."
        if max_magnitude >= 6.5:
            return f"{region} has recorded severe magnitude events and needs close emergency readiness review."
        return f"{region} shows consistently active seismic patterns with elevated historical risk."

    if risk_trend == "MEDIUM":
        if events >= 15:
            return f"{region} shows moderate but frequent earthquake patterns in recorded data."
        if max_magnitude >= 5.5:
            return f"{region} has occasional stronger events, even though most records are moderate."
        return f"{region} has moderate historical seismic activity based on magnitude and event count."

    if events <= 2:
        return f"{region} has limited recorded activity in this dataset."
    return f"{region} shows lower historical seismic risk compared with more active regions."


@lru_cache(maxsize=1)
def get_region_stats() -> list[dict]:
    """Aggregate earthquake counts, average magnitude, and highest risk by region."""
    regions = defaultdict(lambda: {"events": 0, "magnitude_sum": 0.0, "highest_risk": "LOW"})

    with DATASET_PATH.open("r", encoding="utf-8", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            try:
                magnitude = float(row["magnitude"])
                depth = float(row["depth"])
            except (KeyError, TypeError, ValueError):
                continue

            region = extract_region(row.get("location", "Unknown"))
            risk = classify_risk(magnitude, depth)
            current = regions[region]
            current["events"] += 1
            current["magnitude_sum"] += magnitude

            if RISK_RANK[risk] > RISK_RANK[current["highest_risk"]]:
                current["highest_risk"] = risk

    return [
        {
            "region": region,
            "events": values["events"],
            "avg_magnitude": round(values["magnitude_sum"] / values["events"], 2),
            "highest_risk": values["highest_risk"],
        }
        for region, values in regions.items()
        if values["events"] > 0
    ]


@lru_cache(maxsize=1)
def get_region_analytics() -> list[dict]:
    """Analyze historical seismic trends by parsed region from the local CSV dataset."""
    regions = defaultdict(
        lambda: {
            "events": 0,
            "magnitude_sum": 0.0,
            "max_magnitude": 0.0,
            "depth_sum": 0.0,
            "high_risk_frequency": 0,
        }
    )

    with DATASET_PATH.open("r", encoding="utf-8", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            try:
                magnitude = float(row["magnitude"])
                depth = float(row["depth"])
            except (KeyError, TypeError, ValueError):
                continue

            region = extract_region(row.get("location", "Unknown"))
            values = regions[region]
            values["events"] += 1
            values["magnitude_sum"] += magnitude
            values["max_magnitude"] = max(values["max_magnitude"], magnitude)
            values["depth_sum"] += depth

            if classify_risk(magnitude, depth) == "HIGH":
                values["high_risk_frequency"] += 1

    analytics = []
    for region, values in regions.items():
        events = values["events"]
        if events == 0:
            continue

        avg_magnitude = round(values["magnitude_sum"] / events, 2)
        max_magnitude = round(values["max_magnitude"], 2)
        avg_depth = round(values["depth_sum"] / events, 2)
        high_risk_frequency = values["high_risk_frequency"]
        risk_trend = classify_region_risk(events, avg_magnitude, max_magnitude, high_risk_frequency)

        analytics.append(
            {
                "region": region,
                "events": events,
                "avg_magnitude": avg_magnitude,
                "max_magnitude": max_magnitude,
                "avg_depth": avg_depth,
                "high_risk_frequency": high_risk_frequency,
                "risk_trend": risk_trend,
                "insight": build_region_insight(
                    region,
                    events,
                    avg_magnitude,
                    max_magnitude,
                    high_risk_frequency,
                    risk_trend,
                ),
            }
        )

    return analytics


def get_region_analysis(region_query: str) -> dict | None:
    """Find and analyze historical records matching a user-entered region name."""
    query = normalize_region_query(region_query)
    if not query:
        return None

    region_label = None
    events = 0
    magnitude_sum = 0.0
    max_magnitude = 0.0
    depth_sum = 0.0
    high_risk_frequency = 0

    with DATASET_PATH.open("r", encoding="utf-8", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            location = row.get("location", "")
            parsed_region = extract_region(location)
            searchable_region = parsed_region.casefold()
            searchable_location = location.casefold()

            if query not in searchable_region and query not in searchable_location:
                continue

            try:
                magnitude = float(row["magnitude"])
                depth = float(row["depth"])
            except (KeyError, TypeError, ValueError):
                continue

            region_label = parsed_region
            events += 1
            magnitude_sum += magnitude
            max_magnitude = max(max_magnitude, magnitude)
            depth_sum += depth

            if classify_risk(magnitude, depth) == "HIGH":
                high_risk_frequency += 1

    if events == 0:
        return None

    avg_magnitude = round(magnitude_sum / events, 2)
    max_magnitude = round(max_magnitude, 2)
    avg_depth = round(depth_sum / events, 2)
    risk_trend = classify_region_risk(events, avg_magnitude, max_magnitude, high_risk_frequency)

    return {
        "region": region_label or region_query.strip(),
        "events": events,
        "avg_magnitude": avg_magnitude,
        "max_magnitude": max_magnitude,
        "avg_depth": avg_depth,
        "high_risk_frequency": high_risk_frequency,
        "risk_trend": risk_trend,
        "insight": build_region_insight(
            region_label or region_query.strip(),
            events,
            avg_magnitude,
            max_magnitude,
            high_risk_frequency,
            risk_trend,
        ),
    }
