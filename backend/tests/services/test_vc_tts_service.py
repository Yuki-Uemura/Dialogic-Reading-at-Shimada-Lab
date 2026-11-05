from src.services.vc_tts_service import VCTTSParams
from src.services.vc_tts_service import generate_speech


def test_generate_en_speech():
    vctts_request = VCTTSParams(text="Hello, this is a test.", language_id="en")
    audio_data = generate_speech(vctts_request)
    assert audio_data is not None
    assert audio_data.shape[0] > 0


def test_generate_jp_speech():
    vctts_request = VCTTSParams(
        text="こんにちは、これはテストです。", language_id="ja"
    )
    audio_data = generate_speech(vctts_request)
    assert audio_data is not None
    assert audio_data.shape[0] > 0


def test_generate_speech_to_file(tmp_path):
    vctts_request = VCTTSParams(text="Hello, this is a test.", language_id="en")
    output_file_path = tmp_path / "test_output.wav"
    generate_speech(vctts_params=vctts_request, output_type="file", output_path=output_file_path)
    assert output_file_path.exists()
