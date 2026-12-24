import threading

import torch
import torchaudio as ta
from chatterbox import ChatterboxMultilingualTTS

from src.schemas.vc_tts import VCTTSRequest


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
