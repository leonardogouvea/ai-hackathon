"""Shared test fixtures.

Patches detection_service.load() to a no-op for all tests so that importing
app.main never triggers the torch import (which can SIGBUS on some platforms
when the ROCm/CUDA torch binary isn't built for the current OS/arch).
"""
from unittest.mock import patch

import pytest


@pytest.fixture(autouse=True)
def _no_model_load():
    with patch("app.services.detection.detection_service.load"):
        yield
