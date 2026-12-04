import pytest

from app.config import get_settings


@pytest.fixture(autouse=True)
def _sin_api_key(monkeypatch):
    """Los tests no dependen del API_KEY del .env local; el que prueba la clave la fija por su cuenta."""
    monkeypatch.setattr(get_settings(), "api_key", "")