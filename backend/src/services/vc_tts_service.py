import asyncio
import atexit
import json
import struct
import subprocess
import tempfile
import threading
from dataclasses import asdict, dataclass, replace
from enum import StrEnum
from os import PathLike
from pathlib import Path
from typing import BinaryIO, Literal, overload

import torch
import torchaudio as ta

from src.core.config import QWEN_TTS_WORKER_PYTHON
from src.core.constants import DEFAULT_QWEN_TTS_PARAMS
from src.core.model_slot import BaseModelManager, ModelSlot
from src.services.text_analysis_service import get_unit_count
from src.services.tts_text_processing_service import (
    DEFAULT_CHUNKING_MIN_CHAR,
    chunk_by_sentences,
)
from src.services.tts_voice_processing_service import (
    calculate_time_stretch_rate,
    calculate_upm_audio_tensor,
    time_stretch_tensor,
)


@dataclass
class QwenTTSParams:
    text: str
    language_id: str
    reference_audio_path: str
    reference_text: str | None = None
    temperature: float | None = DEFAULT_QWEN_TTS_PARAMS["temperature"]
    repetition_penalty: float | None = DEFAULT_QWEN_TTS_PARAMS[
        "repetition_penalty"
    ]
    top_p: float | None = DEFAULT_QWEN_TTS_PARAMS["top_p"]
    top_k: int | None = DEFAULT_QWEN_TTS_PARAMS["top_k"]


@dataclass(frozen=True)
class VCTTSParams:
    text: str
    language_id: str
    reference_audio_path: str
    reference_text: str | None = None
    temperature: float | None = DEFAULT_QWEN_TTS_PARAMS["temperature"]
    repetition_penalty: float | None = DEFAULT_QWEN_TTS_PARAMS[
        "repetition_penalty"
    ]
    top_p: float | None = DEFAULT_QWEN_TTS_PARAMS["top_p"]
    top_k: int | None = DEFAULT_QWEN_TTS_PARAMS["top_k"]
    target_upm: float | None = None
    min_char_per_chunk: int = DEFAULT_CHUNKING_MIN_CHAR

    @property
    def qwen_params(self) -> QwenTTSParams:
        return QwenTTSParams(
            language_id=self.language_id,
            text=self.text,
            reference_audio_path=self.reference_audio_path,
            reference_text=self.reference_text,
            temperature=self.temperature,
            repetition_penalty=self.repetition_penalty,
            top_p=self.top_p,
            top_k=self.top_k,
        )

    def __post_init__(self):
        for name, default in DEFAULT_QWEN_TTS_PARAMS.items():
            if getattr(self, name) is None:
                object.__setattr__(self, name, default)


# This was created to ensure that when multiple audio chunks require time stretching,
#   it would be smooth and less noticeable.
class AudioStretcher:
    """
    A class to stretch audio to match a target units per minute (UPM) rate.

    Attributes:
        language_id (str): The language ID for the text.
        target_upm (float): The target units per minute for the audio.
        sample_rate (float): The sample rate of the audio.
        percentage_tolerance (float): The percentage tolerance for the stretching rate.
        absolute_min (float): The minimum rate for time-stretching
        absolute_max (float): The maximum rate for time-stretching

    Methods:
        normalize_rate(rate: float) -> float: Normalizes the stretching rate within the defined limits.
        update_limits(rate: float): Updates the maximum and minimum stretching rate limits.
        stretch_audio(text: str, audio_tensor: torch.Tensor) -> torch.Tensor: Stretches the audio tensor to match the target UPM.
    """

    def __init__(
        self,
        language_id: str,
        target_upm: float,
        sample_rate: float,
        percentage_tolerance: float = 0.1,
        absolute_min: float = 0.5,
        absolute_max: float = 2,
    ):
        self.language_id = language_id
        self.target_upm = target_upm
        self.percentage_tolerance = percentage_tolerance
        self.sample_rate = sample_rate
        self.absolute_max = absolute_max
        self.absolute_min = absolute_min
        self._max_rate = None
        self._min_rate = None

    def normalize_rate(self, rate: float) -> float:
        if self._max_rate is not None and self._min_rate is not None:
            rate = max(self._min_rate, min(rate, self._max_rate))
        return max(self.absolute_min, min(self.absolute_max, rate))

    def update_limits(self, rate: float):
        self._max_rate = rate * (1/(1-self.percentage_tolerance))
        self._min_rate = rate * (1 - self.percentage_tolerance)

    def stretch_audio(self, text: str, audio_tensor: torch.Tensor) -> torch.Tensor:
        original_upm = calculate_upm_audio_tensor(
            audio_tensor=audio_tensor,
            units_spoken=get_unit_count(text, self.language_id),
            sample_rate=self.sample_rate,
        )

        rate = calculate_time_stretch_rate(
            target_upm=self.target_upm, original_upm=original_upm
        )

        rate = self.normalize_rate(rate)

        print("=============================")
        print("Time-stretching audio:")
        print(f"target_upm: {self.target_upm}")
        print(f"original_upm: {original_upm}")
        print(f"max_rate: {self._max_rate}")
        print(f"min_rate: {self._min_rate}")
        print(f"rate: {rate}")
        print(f"final upm: {original_upm*rate}")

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


QWEN_TTS_SAMPLE_RATE = 24000


class TTSModelManager(BaseModelManager):
    """Runs TTS inference in a dedicated subprocess."""

    def __init__(self, model_slot: ModelSlot):
        super().__init__(model_slot)
        self._worker: subprocess.Popen | None = None
        atexit.register(self.close)

    @staticmethod
    def _stop_worker(worker: subprocess.Popen):
        if worker.stdin is not None:
            try:
                worker.stdin.close()
            except (BrokenPipeError, OSError):
                pass
        try:
            worker.wait(timeout=5)
        except subprocess.TimeoutExpired:
            worker.terminate()
            worker.wait()
        if worker.stdout is not None:
            worker.stdout.close()

    @staticmethod
    def _get_worker_python_path(backend_root: Path) -> Path:
        if not QWEN_TTS_WORKER_PYTHON:
            raise RuntimeError(
                "QWEN_TTS_WORKER_PYTHON is not configured in the environment."
            )

        worker_python_path = Path(QWEN_TTS_WORKER_PYTHON)
        if not worker_python_path.is_absolute():
            worker_python_path = backend_root / worker_python_path
        if not worker_python_path.is_file():
            raise FileNotFoundError(
                "QWEN_TTS_WORKER_PYTHON does not point to a Python executable: "
                f"{worker_python_path}"
            )
        return worker_python_path

    def _ensure_worker(self) -> subprocess.Popen:
        if self._worker is not None and self._worker.poll() is None:
            return self._worker
        if self._worker is not None:
            self._stop_worker(self._worker)

        backend_root = Path(__file__).resolve().parents[2]
        worker_python_path = self._get_worker_python_path(backend_root)
        self._worker = subprocess.Popen(
            [
                str(worker_python_path),
                "-m",
                "workers.vc_tts_model_worker",
            ],
            cwd=backend_root,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        return self._worker

    def _send_worker_request(
        self, worker: subprocess.Popen, request: dict
    ) -> dict:
        if worker.stdin is None or worker.stdout is None:
            raise RuntimeError("TTS model worker streams are unavailable.")

        try:
            worker.stdin.write(json.dumps(request) + "\n")
            worker.stdin.flush()
            response_line = worker.stdout.readline()
        except (BrokenPipeError, OSError) as exc:
            self._worker = None
            self._stop_worker(worker)
            raise RuntimeError("TTS model worker stopped unexpectedly.") from exc

        if not response_line:
            return_code = worker.poll()
            self._worker = None
            self._stop_worker(worker)
            raise RuntimeError(
                "TTS model worker exited without a response"
                + (
                    f" (exit code {return_code})."
                    if return_code is not None
                    else "."
                )
            )

        try:
            response = json.loads(response_line)
        except json.JSONDecodeError as exc:
            self._worker = None
            self._stop_worker(worker)
            raise RuntimeError(
                f"TTS model worker returned invalid JSON: {response_line.rstrip()!r}"
            ) from exc

        if not isinstance(response, dict):
            self._worker = None
            self._stop_worker(worker)
            raise TypeError(f"Invalid response from TTS model worker: {response!r}")
        if "error" in response:
            raise RuntimeError(f"TTS model worker failed: {response['error']}")
        if response.get("ok") is not True:
            self._worker = None
            self._stop_worker(worker)
            raise RuntimeError(f"Invalid response from TTS model worker: {response!r}")
        return response

    def generate_speech(self, qwen_tts_params: QwenTTSParams) -> torch.Tensor:
        with self.model_slot.use(self):
            worker = self._ensure_worker()
            with tempfile.NamedTemporaryFile(suffix=".pt", delete=False) as audio_tensor_file:
                audio_tensor_path = Path(audio_tensor_file.name)

            try:
                request = {
                    "params": asdict(qwen_tts_params),
                    "output_path": str(audio_tensor_path),
                }
                self._send_worker_request(worker, request)
                return torch.load(audio_tensor_path, map_location="cpu", weights_only=True)
            finally:
                audio_tensor_path.unlink(missing_ok=True)

    def load_model(self):
        #  Worker loads model lazily
        pass

    def unload_model(self):
        worker = self._worker
        if worker is None:
            return
        if worker.poll() is not None:
            self._worker = None
            self._stop_worker(worker)
            return

        response = self._send_worker_request(worker, {"action": "unload"})
        if response.get("unloaded") is not True:
            self._worker = None
            self._stop_worker(worker)
            raise RuntimeError(
                f"Worker did not confirm model unload: {response!r}"
                )

    def close(self):
        worker = self._worker
        self._worker = None
        if worker is None:
            return
        self._stop_worker(worker)

    def get_model_sr(self):
        return QWEN_TTS_SAMPLE_RATE

class AudioDataType(StrEnum):
    TENSOR = "tensor"
    BYTES = "bytes"
    FILE = "file"

class VcTtsService:
    def __init__(self, model_manager: TTSModelManager):
        self._model_manager = model_manager

    @overload
    def generate_speech(self, vctts_params: VCTTSParams, stretch_audio: bool = True, audio_stretcher: AudioStretcher | None = None, output_type = Literal[AudioDataType.TENSOR] | Literal["tensor"]) -> torch.Tensor: ...
    @overload
    def generate_speech(self, vctts_params: VCTTSParams, stretch_audio: bool = True, audio_stretcher: AudioStretcher | None = None, output_type = Literal[AudioDataType.BYTES] | Literal["bytes"]) -> bytes: ...
    @overload
    def generate_speech(self, vctts_params: VCTTSParams, stretch_audio: bool = True, audio_stretcher: AudioStretcher | None = None, output_type = Literal[AudioDataType.FILE] | Literal["file"], *, output_path: BinaryIO | str | PathLike) -> None: ...

    def generate_speech(
        self,
        vctts_params: VCTTSParams,
        stretch_audio: bool = True,
        audio_stretcher: AudioStretcher | None = None,
        output_type: AudioDataType | str = AudioDataType.TENSOR,
        *,
        output_path: BinaryIO | str | PathLike = None
    ) -> torch.Tensor:

        try:
            output_type = AudioDataType(output_type)
        except ValueError:
            raise ValueError(f"Invalid output_type. Expected one of {list(AudioDataType)}, got '{output_type}'")

        # Creates an audio stretcher if there is a target UPM and no audio_stretcher is provided
        if (
            vctts_params.target_upm is not None
            and audio_stretcher is None
            and stretch_audio
        ):
            audio_stretcher = AudioStretcher(
                language_id=vctts_params.language_id,
                target_upm=vctts_params.target_upm,
                sample_rate=self._model_manager.get_model_sr(),
            )

        audio_tensor = self._model_manager.generate_speech(vctts_params.qwen_params)
        if audio_stretcher and stretch_audio:
            audio_tensor = audio_stretcher.stretch_audio(vctts_params.text, audio_tensor)

        match output_type:
            case AudioDataType.TENSOR:
                return audio_tensor
            case AudioDataType.BYTES:
                audio_tensor = (audio_tensor * 32767).to(torch.int16).cpu()
                return audio_tensor.numpy().tobytes()
            case AudioDataType.FILE:
                ta.save(output_path, audio_tensor, sample_rate=self._model_manager.get_model_sr())
                return 
            case _:
                raise NotImplementedError(f"generate_speech is not implemented for output_type: {output_type}.")


    async def generate_speech_stream(
            self,
            vctts_params: VCTTSParams):

        # Generate a wav header first
        wav_header = create_wav_header(
            sample_rate=self._model_manager.get_model_sr(),
        )
        yield wav_header

        loop = asyncio.get_running_loop()
        chunks = await loop.run_in_executor(
            None,
            chunk_by_sentences,
            vctts_params.text,
            vctts_params.language_id,
            vctts_params.min_char_per_chunk,
        )
        audio_stretcher = None

        if vctts_params.target_upm is not None:
            audio_stretcher = AudioStretcher(
                language_id=vctts_params.language_id,
                target_upm=vctts_params.target_upm,
                sample_rate=self._model_manager.get_model_sr(),
            )

        for chunk in chunks:
            chunk_vctts_params = replace(vctts_params, text=chunk)
            yield await loop.run_in_executor(
                None,
                lambda: self.generate_speech(
                    vctts_params=chunk_vctts_params, 
                    audio_stretcher=audio_stretcher,
                    output_type=AudioDataType.BYTES
                ),
            )
