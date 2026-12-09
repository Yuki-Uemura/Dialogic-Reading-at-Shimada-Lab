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
    from src.core.constants import QWEN_TTS_LANGUAGES
    from src.services import vc_tts_service

    class FakeQwenTTSModel:
        def __init__(self):
            self.calls = []

        def generate_voice_clone(self, **kwargs):
            self.calls.append(kwargs)
            return [torch.zeros(2400).numpy()], 24000

    class FakeModelManager:
        def generate_speech(self, params):
            generation_options = {
                name: value
                for name, value in (
                    ("temperature", params.temperature),
                    ("repetition_penalty", params.repetition_penalty),
                    ("top_p", params.top_p),
                    ("top_k", params.top_k),
                )
                if value is not None
            }
            audio, _ = model.generate_voice_clone(
                text=params.text,
                language=QWEN_TTS_LANGUAGES[params.language_id.lower()],
                ref_audio=params.reference_audio_path,
                ref_text=params.reference_text,
                x_vector_only_mode=params.reference_text is None,
                **generation_options,
            )
            return torch.as_tensor(audio[0], dtype=torch.float32).unsqueeze(0)

        def get_model_sr(self):
            return vc_tts_service.QWEN_TTS_SAMPLE_RATE

    model = FakeQwenTTSModel()
    monkeypatch.setattr(
        vc_tts_service, "_model_manager", FakeModelManager()
    )
    return model
