import asyncio
import dataclasses
import struct
import threading
from dataclasses import dataclass, asdict, fields, replace

import torch
import torchaudio as ta
from chatterbox import ChatterboxMultilingualTTS

from src.services.tts_text_processing_service import DEFAULT_CHUNKING_MIN_CHAR, chunk_by_sentences
from src.services.tts_voice_processing_service import calculate_upm_audio_tensor, calculate_time_stretch_rate, time_stretch_tensor
from src.services.text_analysis_service import get_unit_count

DEFAULT_CHATTERBOX_PARAMS = {
    "audio_prompt_path": None,
    "exaggeration": 0.5,
    "cfg_weight": 0.5,
    "temperature": 0.8,
    "repetition_penalty": 2.0,
    "min_p": 0.05,
    "top_p": 1.0,
}

@dataclass
class ChatterboxTTSParams:
    text: str
    language_id: str
    audio_prompt_path: str | None = DEFAULT_CHATTERBOX_PARAMS["audio_prompt_path"]
    exaggeration: float = DEFAULT_CHATTERBOX_PARAMS["exaggeration"]
    cfg_weight: float = DEFAULT_CHATTERBOX_PARAMS["cfg_weight"]
    temperature: float = DEFAULT_CHATTERBOX_PARAMS["temperature"]
    repetition_penalty: float = DEFAULT_CHATTERBOX_PARAMS["repetition_penalty"]
    min_p: float = DEFAULT_CHATTERBOX_PARAMS["min_p"]
    top_p: float = DEFAULT_CHATTERBOX_PARAMS["top_p"]


@dataclass(frozen=True)
class VCTTSParams:
    text: str
    language_id: str
    audio_prompt_path: str | None = DEFAULT_CHATTERBOX_PARAMS["audio_prompt_path"]
    exaggeration: float = DEFAULT_CHATTERBOX_PARAMS["exaggeration"]
    cfg_weight: float = DEFAULT_CHATTERBOX_PARAMS["cfg_weight"]
    temperature: float = DEFAULT_CHATTERBOX_PARAMS["temperature"]
    repetition_penalty: float = DEFAULT_CHATTERBOX_PARAMS["repetition_penalty"]
    min_p: float = DEFAULT_CHATTERBOX_PARAMS["min_p"]
    top_p: float = DEFAULT_CHATTERBOX_PARAMS["top_p"]
    target_upm: float | None = None
    min_char_per_chunk: int = DEFAULT_CHUNKING_MIN_CHAR

    def __post_init__(self):
        for field in fields(self):
            if not isinstance(field.default, dataclasses._MISSING_TYPE) and getattr(self, field.name) is None:
                object.__setattr__(self, field.name, field.default)

    @property
    def chatterbox_params(self) -> ChatterboxTTSParams:
        return ChatterboxTTSParams(
            language_id=self.language_id, 
            text=self.text, 
            audio_prompt_path=self.audio_prompt_path, 
            exaggeration=self.exaggeration, 
            cfg_weight=self.cfg_weight, 
            temperature=self.temperature, 
            repetition_penalty=self.repetition_penalty, 
            min_p=self.min_p, 
            top_p=self.top_p
        )


class AudioStretcher:
    def __init__(self, language_id: str, target_upm: float, percentage_tolerance: float = 0.05):
        self.language_id = language_id
        self.target_upm = target_upm
        self.percentage_tolerance = percentage_tolerance
        self._max_rate = None
        self._min_rate = None

    def normalize_rate(self, rate: float) -> float:
        if self._max_rate is not None and self._min_rate is not None:
            return max(self._min_rate, min(rate, self._max_rate))
        return rate

    def update_limits(self, rate: float):
        self._max_rate = rate * (1 + self.percentage_tolerance)
        self._min_rate = rate * (1 - self.percentage_tolerance)

    def stretch_audio(self, text: str, audio_tensor: torch.Tensor) -> torch.Tensor:
        original_upm = calculate_upm_audio_tensor(
            audio_tensor=audio_tensor, 
            units_spoken=get_unit_count(text, self.language_id), 
            sample_rate=_model_manager.get_model_sr()
        )
        
        rate = calculate_time_stretch_rate(target_upm=self.target_upm, original_upm=original_upm)
        rate = self.normalize_rate(rate)
        self.update_limits(rate)

        return time_stretch_tensor(audio_tensor, rate=rate)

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


def generate_speech(vctts_params: VCTTSParams) -> torch.Tensor:
    audio_tensor = _model_manager.generate_speech(vctts_params.chatterbox_params)
    return adjust_speech_upm(
        text=vctts_params.text,
        language_id=vctts_params.language_id,
        audio_tensor=audio_tensor,
        target_upm=vctts_params.target_upm
    ) if vctts_params.target_upm is not None else audio_tensor 


def generate_speech_to_file(vctts_params: VCTTSParams, output_file_path: str):
    audio_data = generate_speech(vctts_params)
    ta.save(output_file_path, audio_data, sample_rate=_model_manager.get_model_sr())


def generate_speech_to_bytes(vctts_params: VCTTSParams):
    audio_tensor = generate_speech(vctts_params)
    audio_tensor = (audio_tensor * 32767).to(torch.int16).cpu()
    return audio_tensor.numpy().tobytes()


async def generate_speech_stream(
    vctts_params: VCTTSParams
):

    # Generate a wav header first
    wav_header = create_wav_header(
        sample_rate=_model_manager.get_model_sr(),
    )
    yield wav_header

    loop = asyncio.get_running_loop()
    chunks = await loop.run_in_executor(None, chunk_by_sentences, vctts_params.text, vctts_params.language_id, vctts_params.min_char_per_chunk)

    for chunk in chunks:
        chunk_vctts_params = replace(vctts_params, text=chunk)
        yield await loop.run_in_executor(
                None, generate_speech_to_bytes, chunk_vctts_params
            )
