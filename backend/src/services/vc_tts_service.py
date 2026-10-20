import asyncio
import io
import struct
import threading

import torch
import torchaudio as ta
from chatterbox import ChatterboxMultilingualTTS

from src.schemas.vc_tts import VCTTSRequest
from src.services.tts_text_processing_service import ChunkParams, chunk_by_sentences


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

    def generate_speech(self, vctts_request: VCTTSRequest) -> torch.Tensor:
        with self._lock, torch.no_grad():
            return self._tts_model.generate(**vctts_request.model_dump())

    def get_model_sr(self):
        return self._tts_model.sr


print("Is CUDA available:", torch.cuda.is_available())
_mtltts = ChatterboxMultilingualTTS.from_pretrained(
    device="cuda" if torch.cuda.is_available() else "cpu"
)
_model_manager = TTSModelManager(_mtltts)


def generate_speech(vctts_request: VCTTSRequest) -> torch.Tensor:
    return _model_manager.generate_speech(vctts_request)


def generate_speech_to_file(vctts_request: VCTTSRequest, output_file_path: str):
    audio_data = generate_speech(vctts_request)
    ta.save(output_file_path, audio_data, sample_rate=_model_manager.get_model_sr())


def generate_speech_to_bytes(vctts_request: VCTTSRequest):
    audio_tensor = generate_speech(vctts_request)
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
