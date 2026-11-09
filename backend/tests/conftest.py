from collections.abc import Generator
from pathlib import Path

import pytest
import torch
from fastapi.testclient import TestClient

from src.main import app


@pytest.fixture(scope="function")
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as c:
        yield c


@pytest.fixture
def data_dir():
    return Path(__file__).parent / "data"


@pytest.fixture
def fake_qwen_model(monkeypatch):
    from src.services import vc_tts_service

    class FakeQwenTTSModel:
        def __init__(self):
            self.calls = []

        def generate_voice_clone(self, **kwargs):
            self.calls.append(kwargs)
            return [torch.zeros(2400).numpy()], 24000

    model = FakeQwenTTSModel()
    monkeypatch.setattr(
        vc_tts_service, "_model_manager", vc_tts_service.TTSModelManager(model)
    )
    return model
