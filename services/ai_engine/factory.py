from django.conf import settings
from .base import BaseAIEngineAdapter
from .mock_adapter import MockAIEngineAdapter
from .http_adapter import HttpAIEngineAdapter


def get_ai_engine_adapter() -> BaseAIEngineAdapter:
    """
    Factory function providing the configured AI Video Intelligence Adapter.
    Toggles between Mock simulation (default offline mode) and HTTP microservice adapter.
    """
    mode = getattr(settings, 'AI_ENGINE_MODE', 'mock').lower()
    version = getattr(settings, 'AI_ENGINE_VERSION', 'RF-DETR-SAM2-v2.4.0')

    if mode == 'http':
        url = getattr(settings, 'AI_ENGINE_URL', 'http://127.0.0.1:8001/api/v1/analyze')
        timeout = getattr(settings, 'AI_ENGINE_TIMEOUT_SECONDS', 300)
        return HttpAIEngineAdapter(base_url=url, timeout_seconds=timeout, version=version)

    return MockAIEngineAdapter(version=version)
