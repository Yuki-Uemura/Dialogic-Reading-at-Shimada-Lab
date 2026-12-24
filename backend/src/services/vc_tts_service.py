import torch
import torchaudio as ta
from chatterbox import ChatterboxMultilingualTTS

from src.schemas.vc_tts import VCTTSRequest

# print("Is CUDA available:", torch.cuda.is_available())
mtltts = ChatterboxMultilingualTTS.from_pretrained(
    device="cuda" if torch.cuda.is_available() else "cpu"
)


def generate_speech(vctts_request: VCTTSRequest) -> torch.Tensor:
    with torch.no_grad():
        return mtltts.generate(**vctts_request.model_dump())


def generate_speech_to_file(vctts_request: VCTTSRequest, output_file_path: str):
    audio_data = generate_speech(vctts_request)
    ta.save(output_file_path, audio_data, sample_rate=mtltts.sr)
