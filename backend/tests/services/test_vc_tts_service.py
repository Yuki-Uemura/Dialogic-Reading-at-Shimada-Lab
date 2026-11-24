from src.services.vc_tts_service import VCTTSParams, generate_speech


def test_generate_en_speech(fake_qwen_model, tmp_path):
    prompt_path = tmp_path / "prompt.wav"
    prompt_path.touch()
    vctts_request = VCTTSParams(
        text="Hello, this is a test.",
        language_id="en",
        reference_audio_path=str(prompt_path),
    )
    audio_data = generate_speech(vctts_request)
    assert audio_data is not None
    assert audio_data.shape == (1, 2400)
    assert fake_qwen_model.calls[-1]["language"] == "English"
    assert fake_qwen_model.calls[-1]["x_vector_only_mode"] is True


def test_generate_jp_speech(fake_qwen_model, tmp_path):
    prompt_path = tmp_path / "prompt.wav"
    prompt_path.touch()
    vctts_request = VCTTSParams(
        text="こんにちは、これはテストです。",
        language_id="ja",
        reference_audio_path=str(prompt_path),
        reference_text="こんにちは。",
    )
    audio_data = generate_speech(vctts_request)
    assert audio_data is not None
    assert audio_data.shape[0] > 0
    assert fake_qwen_model.calls[-1]["language"] == "Japanese"
    assert fake_qwen_model.calls[-1]["ref_text"] == "こんにちは。"
    assert fake_qwen_model.calls[-1]["x_vector_only_mode"] is False


def test_generate_speech_to_file(fake_qwen_model, tmp_path):
    prompt_path = tmp_path / "prompt.wav"
    prompt_path.touch()
    vctts_request = VCTTSParams(
        text="Hello, this is a test.",
        language_id="en",
        reference_audio_path=str(prompt_path),
    )
    output_file_path = tmp_path / "test_output.wav"
    generate_speech(
        vctts_params=vctts_request,
        output_type="file",
        output_path=output_file_path,
    )
    assert output_file_path.exists()
