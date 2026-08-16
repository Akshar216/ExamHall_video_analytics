import math
import logging
from typing import Dict, Any, Tuple
from django.conf import settings

logger = logging.getLogger(__name__)


class RiskScoringService:
    """
    Dedicated Multi-Factor Algorithmic Risk Scoring Service.
    Calculates numerical risk scores (0 - 100) and classifies incidents into
    LOW, MEDIUM, HIGH, and CRITICAL severity tiers.
    """

    # Base severity weights by irregularity category (out of 50 base points)
    BASE_TYPE_WEIGHTS = {
        'MOBILE_PHONE': 50.0,
        'UNAUTHORIZED_OBJECT': 42.0,
        'SUSPICIOUS_INTERACTION': 38.0,
        'ABNORMAL_MOVEMENT': 30.0,
        'PERSON': 5.0,
        'OTHER': 20.0,
    }

    # Sensitivity factor multipliers
    SENSITIVITY_MULTIPLIERS = {
        'LOW': 0.85,
        'STANDARD': 1.0,
        'HIGH': 1.18,
    }

    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.sensitivity = self.config.get('risk_sensitivity', 'STANDARD').upper()
        self.threshold_low = getattr(settings, 'RISK_THRESHOLD_LOW', 25)
        self.threshold_medium = getattr(settings, 'RISK_THRESHOLD_MEDIUM', 50)
        self.threshold_high = getattr(settings, 'RISK_THRESHOLD_HIGH', 75)

    def calculate_risk(
        self,
        incident_type: str,
        confidence: float,
        duration: float,
        detection_count: int = 1,
        custom_weights: Dict[str, float] = None,
    ) -> Tuple[int, str]:
        """
        Calculates composite risk score and severity level.

        Formula:
        Risk = Sensitivity * [
            (Base_Type_Weight * 0.45) +
            (Confidence_Score^1.2 * 30.0) +
            (min(Duration_Secs / 15.0, 1.0) * 15.0) +
            (min(Detection_Count / 6.0, 1.0) * 10.0)
        ]
        Clamped to [0, 100].
        """
        type_weight = (custom_weights or self.BASE_TYPE_WEIGHTS).get(
            incident_type.upper(), self.BASE_TYPE_WEIGHTS['OTHER']
        )

        # 1. Base category contribution (max 22.5 pts)
        cat_component = (type_weight / 50.0) * 22.5

        # 2. Confidence non-linear boost (max 30.0 pts)
        conf_clamped = max(0.0, min(float(confidence), 1.0))
        conf_component = math.pow(conf_clamped, 1.2) * 30.0

        # 3. Temporal duration contribution (max 25.0 pts)
        # Sustained events (> 15s) receive full temporal weight
        duration_factor = min(max(float(duration), 1.0) / 15.0, 1.0)
        duration_component = duration_factor * 25.0

        # 4. Repetition / Detection cluster density contribution (max 22.5 pts)
        density_factor = min(max(int(detection_count), 1) / 6.0, 1.0)
        density_component = density_factor * 22.5

        raw_score = cat_component + conf_component + duration_component + density_component

        # Apply configured sensitivity multiplier
        multiplier = self.SENSITIVITY_MULTIPLIERS.get(self.sensitivity, 1.0)
        adjusted_score = raw_score * multiplier

        # Clamped final integer score in range [0, 100]
        final_score = int(round(max(0.0, min(adjusted_score, 100.0))))
        severity = self.classify_severity(final_score)

        return final_score, severity

    def classify_severity(self, risk_score: int) -> str:
        """Classifies numerical risk score into standardized severity categories."""
        if risk_score >= self.threshold_high:
            return 'CRITICAL'
        elif risk_score >= self.threshold_medium:
            return 'HIGH'
        elif risk_score >= self.threshold_low:
            return 'MEDIUM'
        return 'LOW'
