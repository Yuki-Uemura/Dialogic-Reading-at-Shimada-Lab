from chatterbox import ChatterboxMultilingualTTS
from src.schemas.vc_tts import VCTTSRequest
import torch

mtltts = ChatterboxMultilingualTTS.from_pretrained(device="cuda" if torch.cuda.is_available() else "cpu")

def generate_speech(vctts_request: VCTTSRequest):
    return mtltts.generate(**vctts_request.model_dump())

