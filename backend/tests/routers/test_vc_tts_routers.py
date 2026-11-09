from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from src.main import app


def test_generate_speech_endpoint(
    client: TestClient, data_dir: Path, fake_qwen_model
):
    # Prepare the request data
    vctts_request = {
        "text": "Hello, this is a test.",
        "language_id": "en",
    }
    audio_prompt_file_path = data_dir / "test_en_female_audio_prompt.mp3"
    with open(audio_prompt_file_path, "rb") as audio_prompt_file:
        response = client.post(
            "/vc_tts/generate-speech",
            data=vctts_request,
            files={
                "audio_prompt_file": (
                    "test_en_female_audio_prompt.mp3",
                    audio_prompt_file,
                    "audio/mpeg",
                )
            },
        )
    # print(response.json())
    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"
    assert fake_qwen_model.calls[-1]["language"] == "English"
    assert fake_qwen_model.calls[-1]["x_vector_only_mode"] is True

@pytest.mark.anyio
async def test_generate_speech_stream_endpoint(data_dir: Path, fake_qwen_model):
    # Prepare the request data
    text: str = (
        "Hello, this is a test and there are going to be 4 sentences in total. "
        "This is sentence 2 of 4 total."
        "This is sentence 3 of 4 total."
        "This is sentence 4 of 4 total."
    )
    vctts_request = {
        "text": text,
        "language_id": "en",
    }

    audio_prompt_file_path = data_dir / "test_en_female_audio_prompt.mp3"

    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        with open(audio_prompt_file_path, "rb") as audio_prompt_file:
            async with client.stream(
                "POST",
                "/vc_tts/generate-speech-stream",
                data=vctts_request,
                files={
                    "audio_prompt_file": (
                        "test_en_female_audio_prompt.mp3",
                        audio_prompt_file,
                        "audio/mpeg",
                    )
                },
            ) as response:
                assert response.status_code == 200
                assert response.headers["content-type"] == "audio/wav"

                audio_data = await response.aread()
                assert audio_data.startswith(b"RIFF")
                assert len(audio_data) > 44
                assert fake_qwen_model.calls