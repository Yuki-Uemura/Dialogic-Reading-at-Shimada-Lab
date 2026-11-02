import asyncio
import struct
import threading
from dataclasses import dataclass, asdict

import torch
import torchaudio as ta
from chatterbox import ChatterboxMultilingualTTS

from src.schemas.vc_tts import VCTTSRequest
from src.services.tts_text_processing_service import ChunkParams, chunk_by_sentences
from src.services.tts_voice_processing_service import calculate_upm_audio_tensor, calculate_time_stretch_rate, time_stretch_tensor
from src.services.text_analysis_service import get_unit_count


@dataclass
class ChatterboxTTSParams:
    def __init__(self, vctts_request: VCTTSRequest):
        self.text = vctts_request.text
        self.language_id = vctts_request.language_id
        self.audio_prompt_path = vctts_request.audio_prompt_path
        self.exaggeration = vctts_request.exaggeration
        self.cfg_weight = vctts_request.cfg_weight
        self.temperature = vctts_request.temperature
        self.repetition_penalty = vctts_request.repetition_penalty
        self.min_p = vctts_request.min_p
        self.top_p = vctts_request.top_p


def create_wav_header(
    data_size: int = 0xFFFFFFFF,
    sample_rate: int = 24000,
    channels: int = 1,
    bits_per_sample: int = 16,
) -> bytes:
    """Generates a standard 44-byte WAV header for audio data."""
    byte_rate = sample_rate * channels * (bits_per_sample // 8)
    block_align = channels * (bits_per_sample // 8)
    chunk_size = (
        36 + data_size if data_size != 0xFFFFFFFF else 0x7FFFFFFF
    )  # 4 + (8 + SubChunk1Size) + (8 + SubChunk2Size)

    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",  # ChunkID
        chunk_size,  # ChunkSize (File size - 8 bytes)
        b"WAVE",  # Format
        b"fmt ",  # Subchunk1ID
        16,  # Subchunk1Size (16 for PCM)
        1,  # AudioFormat (1 = PCM)
        channels,  # NumChannels
        sample_rate,  # SampleRate
        byte_rate,  # ByteRate
        block_align,  # BlockAlign
        bits_per_sample,  # BitsPerSample
        b"data",  # Subchunk2ID
        data_size,  # Subchunk2Size (Raw PCM data length)
    )
    return header


class TTSModelManager:
    """
    Manages uses of a model to prevent simultaneous calls
    """

    def __init__(self, tts_model: ChatterboxMultilingualTTS):
        self._lock = threading.RLock()
        self._tts_model: ChatterboxMultilingualTTS = tts_model

    def generate_speech(self, chatterbox_tts_params: ChatterboxTTSParams) -> torch.Tensor:
        with self._lock, torch.no_grad():
            return self._tts_model.generate(**asdict(chatterbox_tts_params))

    def get_model_sr(self):
        return self._tts_model.sr


print("Is CUDA available:", torch.cuda.is_available())
_mtltts = ChatterboxMultilingualTTS.from_pretrained(
    device="cuda" if torch.cuda.is_available() else "cpu"
)
_model_manager = TTSModelManager(_mtltts)

def adjust_speech_upm(text: str, language_id: str, audio_tensor: torch.Tensor, target_upm: float) -> torch.Tensor:
    original_upm = calculate_upm_audio_tensor(
        audio_tensor=audio_tensor, 
        units_spoken=get_unit_count(text, language_id), 
        sample_rate=_model_manager.get_model_sr()
    )
    rate = calculate_time_stretch_rate(target_upm=target_upm, original_upm=original_upm)
    return time_stretch_tensor(audio_tensor, rate=rate)


def generate_speech(vctts_request: VCTTSRequest) -> torch.Tensor:
    return _model_manager.generate_speech(ChatterboxTTSParams(vctts_request))


def generate_speech_to_file(vctts_request: VCTTSRequest, output_file_path: str):
    audio_data = generate_speech(ChatterboxTTSParams(vctts_request))
    ta.save(output_file_path, audio_data, sample_rate=_model_manager.get_model_sr())


def generate_speech_to_bytes(vctts_request: VCTTSRequest):
    audio_tensor = generate_speech(ChatterboxTTSParams(vctts_request))
    audio_tensor = (audio_tensor * 32767).to(torch.int16).cpu()
    return audio_tensor.numpy().tobytes()


async def generate_speech_stream(
    vctts_request: VCTTSRequest, chunk_params: ChunkParams
):

    # Generate a wav header first
    wav_header = create_wav_header(
        sample_rate=_model_manager.get_model_sr(),
    )
    yield wav_header

    loop = asyncio.get_running_loop()
    chunks = await loop.run_in_executor(None, chunk_by_sentences, chunk_params)
    chunk_vctts_request = vctts_request.model_copy()

    for chunk in chunks:
        chunk_vctts_request.text = chunk
        yield await loop.run_in_executor(
                None, generate_speech_to_bytes, chunk_vctts_request
            )
