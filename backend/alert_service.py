"""Alert messages for classified earthquake risk levels."""

ALERT_MESSAGES = {
    "LOW": "No emergency alert required.",
    "MEDIUM": "Caution advised. Monitor official updates.",
    "HIGH": "Emergency precautions recommended",
}


def build_alert_response(risk_level: str) -> dict[str, str]:
    """Create alert text for a risk level."""
    normalized_risk = risk_level.upper()
    return {
        "alert": ALERT_MESSAGES.get(normalized_risk, ALERT_MESSAGES["LOW"]),
    }
