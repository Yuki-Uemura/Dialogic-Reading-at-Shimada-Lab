import math
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import BinaryIO, overload

import librosa
import silero_vad
import torch
from pydub import AudioSegment
from torchcodec.decoders import AudioDecoder

from src.schemas.response_data import SpeechTempo, VoiceActivityStat, VoiceLevel


@contextmanager
def _rewound_file(audio_file: BinaryIO) -> Generator[BinaryIO]:
    audio_file.seek(0)
    try:
        yield audio_file
    finally:
        audio_file.seek(0)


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
     

def get_audio_segment(audio_path_or_bytes: Path | bytes | BinaryIO):
    """
    Creates an AudioSegment from a path, bytes, or file-like audio source.
    """
    if isinstance(audio_path_or_bytes, Path):
        return AudioSegment.from_file(audio_path_or_bytes)

    elif isinstance(audio_path_or_bytes, bytes):
        return AudioSegment(audio_path_or_bytes)

    elif hasattr(audio_path_or_bytes, "read"):
        with _rewound_file(audio_path_or_bytes):
            return AudioSegment.from_file(audio_path_or_bytes)

    else:
        raise TypeError(
            "Expected audio source to be a Path, bytes, or file-like object, "
            f"but got {type(audio_path_or_bytes)}"
        )


def get_speech_volume(
    audio_path_or_bytes: Path | bytes | BinaryIO,
    va_timestamps_seconds: list[dict[str, float]] | None = None,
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
        
        # Prevent index errors
        audio_start = min(int(ts["start"] * 1000), len(audio))
        audio_end = min(int(ts["end"] * 1000), len(audio))
        filtered_audio += audio[audio_start:audio_end]
        if audio_end == len(audio):
            break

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
    audio_data: BinaryIO, vad_params: SileroVadParams
) -> list[dict]: ...
@overload
def get_voice_activity(
    audio_data: torch.Tensor, vad_params: SileroVadParams, *, sample_rate: int = 16000
) -> list[dict]: ...


def get_voice_activity(
    audio_data: str | Path | BinaryIO | torch.Tensor,
    vad_params: SileroVadParams,
    *,
    sample_rate: int = 16000,
) -> list[dict]:
    """Gets timestamps of voice activity from audio using Silero VAD

    Args:
        audio_data (str | Path | BinaryIO | torch.Tensor): Audio path, file, or tensor.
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
        with _rewound_file(audio_data):
            audio_data = AudioDecoder(
                audio_data,
                sample_rate=SILERO_SAMPLE_RATE,
            ).get_all_samples().data
        if audio_data.ndim > 1 and audio_data.size(0) > 1:
            audio_data = audio_data.mean(dim=0, keepdim=True)
        audio_data = audio_data.squeeze(0)
        total_samples = audio_data.shape[-1]
        sample_rate = SILERO_SAMPLE_RATE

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

