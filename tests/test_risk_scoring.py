import pytest
from services.risk_scoring import RiskScoringService


class TestRiskScoringService:
    def test_mobile_phone_critical_scoring(self):
        service = RiskScoringService(config={'risk_sensitivity': 'STANDARD'})
        # High confidence, sustained duration (15s), multiple detections
        score, severity = service.calculate_risk(
            incident_type='MOBILE_PHONE',
            confidence=0.96,
            duration=16.0,
            detection_count=6,
        )
        assert 75 <= score <= 100
        assert severity == 'CRITICAL'

    def test_short_glance_low_risk(self):
        service = RiskScoringService(config={'risk_sensitivity': 'STANDARD'})
        # Abnormal movement, low duration, low confidence
        score, severity = service.calculate_risk(
            incident_type='ABNORMAL_MOVEMENT',
            confidence=0.60,
            duration=1.5,
            detection_count=1,
        )
        assert score < 50
        assert severity in ['LOW', 'MEDIUM']

    def test_boundary_clamping(self):
        service = RiskScoringService(config={'risk_sensitivity': 'HIGH'})
        # Even with extreme multipliers, score must never exceed 100
        score, _ = service.calculate_risk(
            incident_type='MOBILE_PHONE',
            confidence=1.0,
            duration=60.0,
            detection_count=20,
        )
        assert score == 100

        score_zero, _ = service.calculate_risk(
            incident_type='OTHER',
            confidence=0.0,
            duration=0.0,
            detection_count=0,
        )
        assert 0 <= score_zero <= 25

    def test_severity_classification_tiers(self):
        service = RiskScoringService()
        assert service.classify_severity(90) == 'CRITICAL'
        assert service.classify_severity(65) == 'HIGH'
        assert service.classify_severity(35) == 'MEDIUM'
        assert service.classify_severity(15) == 'LOW'
