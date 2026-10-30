from dataclasses import asdict, dataclass
from pathlib import Path

import silero_vad
from pydub import AudioSegment


@dataclass
class SileroVadParams:
    """Parameters to use for Silero VAD
    
    Attributes:
        threshold (float): Probability of a chunk to be considered voice activity. Defaults to 0.5.
        min_speech_duration_ms (int): Minimum voice activity duration in milliseconds to be considered voice activity. Defaults to 250.
        max_speech_duration_s (float): Maximum voice activity duration in milliseconds to be considered voice activity. Defaults to inf.
        min_silence_duration_ms (int): Minimum duration of no voice activity to be considered silence. Defaults to 100.
    """
    
    threshold: float = 0.5
    min_speech_duration_ms: int = 250
    max_speech_duration_s: float = float("inf")
    min_silence_duration_ms: int = 100


@dataclass
class VoiceActivityStat:
    """Voice activity statistic of a response

    Attributes:
        response_duration (float): Total duration from first to last voice activity
        va_duration (float): Total duration of voice activity
        time_to_response (float): Total duration before first voice activity
        pause_duration (float): The calculated pause duration within response
    """
    response_duration: float
    va_duration: float
    time_to_response: float

    @property
    def pause_duration(self) -> float:
        """Calculates total pause duration during response"""
        return self.response_duration - self.va_duration


def get_audio_segment(audio_path_or_bytes: Path | bytes):
    """
    Creates instance of AudioSegment from Path or bytes.
    """
    if isinstance(audio_path_or_bytes, Path):
        return AudioSegment.from_file(audio_path_or_bytes)

    elif isinstance(audio_path_or_bytes, bytes):
        return AudioSegment(audio_path_or_bytes)

    else:
        raise TypeError(
            f"Expected audio_path_or_bytes to be instance of Path or bytes, but got {type(audio_path_or_bytes)}"
        )


def get_speech_volume(audio_path_or_bytes: Path | bytes):
    """Gets the average, maximum and root mean square decibels relative to full scale"""
    audio = get_audio_segment(audio_path_or_bytes)

    return {"avg": audio.dBFS, "max": audio.max_dBFS, "rms": audio.rms}


def calculate_voice_activity_stats(
    timestamps: list[dict[str, float]],
) -> VoiceActivityStat:
    """Calculate the voice activity statistics from timestamps.

    Args:
        timestamps (list[dict[str, float]]): timestamps of voice activity

    Returns:
        VoiceActivityStat: Calculated voice activity statistics
    """
    if len(timestamps) == 0:
        return VoiceActivityStat(0, 0, 0)

    return VoiceActivityStat(
        response_duration=timestamps[-1]["end"] - timestamps[0]["start"],
        va_duration=sum([ts["end"] - ts["start"] for ts in timestamps]),
        time_to_response=timestamps[0]["start"],
    )


def get_voice_activity(audio_path: str | Path, vad_params: SileroVadParams) -> list[dict]:
    """Gets timestamps of voice activity from audio using Silero VAD
    
    Args:
        audio_path (str | Path): Path to audio file.
        vad_params (SileroVadParams): Params that Silero VAD will use.
    
    Returns:
        list of dicts containing ends and beginnings of voice activity in seconds
    """
    SAMPLE_RATE = 16000  # silero_vad supports 8k or 16k

    vad = silero_vad.load_silero_vad(sampling_rate=SAMPLE_RATE)
    audio_data = silero_vad.read_audio(audio_path, sampling_rate=SAMPLE_RATE)

    speech_timestamps = silero_vad.get_speech_timestamps(
        audio_data, vad, return_seconds=True, **asdict(vad_params)
    )
    return speech_timestamps


def calculate_speech_tempo(voice_activity_stat: VoiceActivityStat, unit_count: int):
    """Calculate the units spoken per minute

    Args:
        voice_activity_stat (VoiceActivityStat): Voice activity statistic of speech
        unit_count (int): Number of units said, usually words or characters
    
    Returns:
        float: speaking rate in units/minute (wpm/cpm)
        float: articulation rate in units/minute (wpm/cpm)
    """
    return unit_count/voice_activity_stat.response_duration * 60, unit_count/voice_activity_stat.va_duration * 60