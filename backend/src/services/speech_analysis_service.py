from pathlib import Path
from dataclasses import dataclass, asdict

import silero_vad
import webrtcvad
from pydub import AudioSegment


@dataclass()
class SileroVadParams():
    threshold: float = 0.5
    min_speech_duration_ms: int = 250
    max_speech_duration_s: float = float('inf')
    min_silence_duration_ms: int = 100


def get_audio_segment(audio_path_or_bytes: Path | bytes):
    if isinstance(audio_path_or_bytes, Path):
        return AudioSegment.from_file(audio_path_or_bytes)
    
    elif isinstance(audio_path_or_bytes, bytes):
        return AudioSegment(audio_path_or_bytes)

    else:
        raise TypeError(f"Expected audio_path_or_bytes to be instance of Path or bytes, but got {type(audio_path_or_bytes)}")
    

def get_speech_volume(audio_path_or_bytes: Path | bytes):
    audio = get_audio_segment(audio_path_or_bytes)
    
    return {
        "avg": audio.dBFS,
        "max": audio.max_dBFS,
        "rms": audio.rms
    }


def get_active_speech_duration(audio_path_or_bytes: Path | bytes, aggressiveness: int = 2):
    """Calculate the active speech duration of an audio.

    Args:
        Aggressiveness (float): 0 (least) to 3 (most), aggressiveness of filtering

    Returns:
        float: Duration of active speech in seconds
        float: Duration of total audio in seconds
    """
    SAMPLE_WIDTH = 2 # 2 bytes per sample
    SAMPLE_RATE = 16000 # 16kHz (16k samples/s)

    VAD_FRAME_DURATION_MS = 30 # 30ms Duration of each frame for VAD
    # Bytes per vad frame
    VAD_FRAME_SIZE = int(SAMPLE_RATE * (VAD_FRAME_DURATION_MS / 1000) * SAMPLE_WIDTH) 

    audio = get_audio_segment(audio_path_or_bytes)
    
    # Converts audio so that webrtcvad can parse it
    audio = audio.set_frame_rate(SAMPLE_RATE).set_channels(1).set_sample_width(SAMPLE_WIDTH)
    vad = webrtcvad.Vad(aggressiveness)
    
    raw_data = audio.raw_data
    
    speech_duration_ms = 0
    
    for i in range(0, len(raw_data) - VAD_FRAME_SIZE, VAD_FRAME_SIZE):
        frame = raw_data[i:i + VAD_FRAME_SIZE]
        if vad.is_speech(frame, SAMPLE_RATE):
            speech_duration_ms += VAD_FRAME_DURATION_MS
            
    total_duration_sec = len(audio) / 1000.0
    speech_duration_sec = speech_duration_ms / 1000.0
    
    return speech_duration_sec, total_duration_sec


def get_voice_activity(audio_path: str | Path, vad_params: SileroVadParams):

    SAMPLE_RATE = 16000 # silero_vad supports 8k or 16k

    vad = silero_vad.load_silero_vad(sampling_rate=SAMPLE_RATE)
    audio_data = silero_vad.read_audio(audio_path, sampling_rate=SAMPLE_RATE)

    speech_timestamps = silero_vad.get_speech_timestamps(audio_data, vad, return_seconds=True, **asdict(vad_params))
    return speech_timestamps