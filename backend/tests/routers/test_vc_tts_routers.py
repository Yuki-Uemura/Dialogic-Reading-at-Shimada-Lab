from pathlib import Path

from fastapi.testclient import TestClient


def test_generate_speech_endpoint(client: TestClient, data_dir: Path):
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
    assert response.headers["content-type"] == "audio/mpeg"
