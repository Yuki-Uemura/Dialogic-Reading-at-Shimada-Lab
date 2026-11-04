from audiotsm.io.array import ArrayReader, ArrayWriter
from audiotsm import phasevocoder
import torch

def calculate_audio_tensor_duration(
    audio_tensor: torch.Tensor, sample_rate: int
) -> float:
    """Calculates the duration of an audio tensor in seconds.

    Args:
        audio_tensor (torch.Tensor): The audio tensor.
        sample_rate (int): The sample rate of the audio.

    Returns:
        float: The duration of the audio in seconds.
    """
    num_samples = audio_tensor.shape[-1]
    duration_seconds = num_samples / sample_rate
    return duration_seconds


def calculate_upm_audio_tensor(
    units_spoken: int, audio_tensor: torch.Tensor, sample_rate: int
) -> float:
    return units_spoken / calculate_audio_tensor_duration(audio_tensor, sample_rate) * 60


def calculate_time_stretch_rate(target_upm: float, original_upm: float) -> float:
    """Calculates the time-stretch rate needed to adjust the audio to the target UPM.

    Args:
        original_upm (float): The original units per minute of the audio.
        target_upm (float): The target units per minute for the audio.

    Returns:
        float: The time-stretch rate.
    """
    if target_upm <= 0 or original_upm <= 0:
        raise ValueError("Both original_upm and target_upm must be positive values.")
    return target_upm / original_upm


def time_stretch(audio, rate):
    """Time-stretch an audio signal by a given rate.

    Args:
        audio (numpy.ndarray): The input audio signal.
        rate (float): The rate by which to stretch the audio.

    Returns:
        numpy.ndarray: The time-stretched audio signal.
    """
    reader = ArrayReader(audio)
    writer = ArrayWriter(channels=reader.channels)
    tsm = phasevocoder(reader.channels, speed=rate, frame_length=512, synthesis_hop=32)
    tsm.run(reader, writer)
    return writer.data


def time_stretch_tensor(audio_tensor: torch.Tensor, rate: float) -> torch.Tensor:
    """Time-stretch an audio tensor by a given rate.

    Args:
        audio_tensor (torch.Tensor): The input audio tensor.
        rate (float): The rate by which to stretch the audio.

    Returns:
        torch.Tensor: The time-stretched audio tensor.
    """

    audio_np = audio_tensor.cpu().numpy()
    stretched_audio_np = time_stretch(audio_np, rate)
    stretched_audio_tensor = torch.from_numpy(stretched_audio_np).float()

    return stretched_audio_tensor
