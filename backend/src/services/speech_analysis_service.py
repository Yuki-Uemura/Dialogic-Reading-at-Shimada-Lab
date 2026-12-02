from dataclasses import asdict, dataclass
from pathlib import Path
from typing import overload
import math

import librosa
import torch
import silero_vad
from pydub import AudioSegment

from src.schemas.response_data import VoiceActivityStat, VoiceLevel

@dataclass
class SileroVadParams:
    """Parameters to use for Silero VAD

    Attributes:
        threshold (float): Probability of a chunk to be considered voice activity. Defaults to 0.5.
        min_speech_duration_ms (int): Minimum voice activity duration in milliseconds to be considered voice activity. Defaults to 250.
        max_speech_duration_s (float): Maximum voice activity duration in milliseconds to be considered voice activity. Defaults to inf.
        min_silence_duration_ms (int): Minimum duration of no voice activity to be considered silence. Defaults to 100.
        return_seconds (bool): Whether to return timestamps in seconds instead of samples. Defaults to True
        silero_vad_kwargs (dict[str, Any]): Generated kwargs from attributes.
    """

    threshold: float = 0.5
    min_speech_duration_ms: int = 250
    max_speech_duration_s: float = float("inf")
    min_silence_duration_ms: int = 100
    return_seconds: bool = True

    @property
    def silero_vad_kwargs(self):
        overriden_keys = ["return_seconds"] 
        arg_dict = asdict(self)
        for k in overriden_keys:
            arg_dict.pop(k)
        return arg_dict
     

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


def get_speech_volume(audio_path_or_bytes: Path | bytes, va_timestamps_seconds: list[dict[str, float]] | None = None
                      ) -> VoiceLevel:
    """Gets the average, maximum and root mean square decibels relative to full scale"""
    if va_timestamps_seconds is None:
        filtered_audio = get_audio_segment(audio_path_or_bytes)
        va_timestamps_seconds = []
    else:
        filtered_audio = AudioSegment.empty()
        audio = get_audio_segment(audio_path_or_bytes)

    # Get speaking part
    for ts in va_timestamps_seconds:
        filtered_audio += audio[int(ts["start"] * 1000): int(ts["end"] * 1000)]

    return VoiceLevel(avg_dbfs=filtered_audio.dBFS, max_dbfs=filtered_audio.max_dBFS)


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
        return VoiceActivityStat(
            response_duration=0,
            va_duration=0,
            time_to_response=0,
        )

    return VoiceActivityStat(
        response_duration=timestamps[-1]["end"] - timestamps[0]["start"],
        va_duration=sum([ts["end"] - ts["start"] for ts in timestamps]),
        time_to_response=timestamps[0]["start"],
    )


@overload
def get_voice_activity(
    audio_data: str | Path, vad_params: SileroVadParams
) -> list[dict]: ...
@overload
def get_voice_activity(
    audio_data: torch.Tensor, vad_params: SileroVadParams, *, sample_rate: int = 16000
) -> list[dict]: ...


def get_voice_activity(
    audio_data: str | Path | torch.Tensor,
    vad_params: SileroVadParams,
    *,
    sample_rate: int = 16000,
) -> list[dict]:
    """Gets timestamps of voice activity from audio using Silero VAD

    Args:
        audio_data (str | Path | torch.Tensor): Path to audio file or audio data.
        vad_params (SileroVadParams): Params that Silero VAD will use.
        sample_rate (int): Sample rate of audio data. Only required when audio_data is a torch.Tensor.

    Returns:
        list of dicts containing ends and beginnings of voice activity in seconds
    """
    SILERO_SAMPLE_RATE = 16000  # silero_vad supports 8k or 16k

    total_samples = None
    if isinstance(audio_data, (str, Path)):
        audio_data = silero_vad.read_audio(audio_data, sampling_rate=SILERO_SAMPLE_RATE)
        sample_rate = SILERO_SAMPLE_RATE

    elif isinstance(audio_data, torch.Tensor):
        total_samples = audio_data.shape[-1]
        if sample_rate != SILERO_SAMPLE_RATE:
            audio_data = torch.from_numpy(
                librosa.resample(
                    audio_data.detach().cpu().numpy(),
                    orig_sr=sample_rate,
                    target_sr=SILERO_SAMPLE_RATE,
                )
            )
        if audio_data.abs().max() > 1:
            audio_data = audio_data.to(torch.float32) / 32768.0

    else:
        raise TypeError(
            f"Expected 'audio_data' to be of type str, Path or torch.Tensor ,"
            f"but got '{type(audio_data).__name__}'"
        )

    vad = silero_vad.load_silero_vad(sampling_rate=SILERO_SAMPLE_RATE)

    speech_timestamps = silero_vad.get_speech_timestamps(
        audio_data, vad, **vad_params.silero_vad_kwargs
    )

    if SILERO_SAMPLE_RATE == sample_rate and not vad_params.return_seconds:
        return speech_timestamps
    
    for timestamp in speech_timestamps:
        # Recalculate the samples found to match seconds
        if vad_params.return_seconds:
            timestamp["start"] /= SILERO_SAMPLE_RATE
            timestamp["end"] /= SILERO_SAMPLE_RATE

        # Recalculates the samples found to match original sample_rate
        else:
            timestamp["start"] = math.floor(timestamp["start"] * sample_rate / SILERO_SAMPLE_RATE)
            timestamp["end"] = math.ceil(timestamp["end"] * sample_rate / SILERO_SAMPLE_RATE)

        # Prevents overflow
        if total_samples:
            timestamp["end"] = min(timestamp["end"], total_samples)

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
    if voice_activity_stat.response_duration == 0:
        return (0, 0)
    
    return (
        unit_count / voice_activity_stat.response_duration * 60,
        unit_count / voice_activity_stat.va_duration * 60,
    )
