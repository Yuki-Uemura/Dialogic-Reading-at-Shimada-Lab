from src.services.speech_analysis_service import get_active_speech_duration


def test_active_speech_duration(data_dir):

    speech_dur, total_dur = get_active_speech_duration(data_dir / "test_en_female_audio_prompt.mp3", 2)
    assert speech_dur > 36 and speech_dur < 40
    assert total_dur > 47.8 and total_dur < 49