import os
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import FileResponse

from src.schemas.vc_tts import VCTTSRequest
from src.services.vc_tts_service import generate_speech, generate_speech_to_file

router = APIRouter(prefix="/vc_tts", tags=["vc_tts"])

ALLOWED_AUDIO_MIME_TYPES = {"audio/wav", "audio/mpeg"}


@router.post("/generate_speech", response_class=FileResponse)
def generate_speech_with_audio_prompt_endpoint(
    vctts_request: VCTTSRequest, audio_prompt_file: UploadFile
):
    """
    Generate speech from text using the Chatterbox Multilingual TTS model.
    """
    # Validate audio prompt file types
    if not audio_prompt_file.content_type in ALLOWED_AUDIO_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Invalid audio file format. Only .wav and .mp3 are allowed.",
        )

    if vctts_request.audio_prompt_path is not None:
        raise HTTPException(
            status_code=400,
            detail="audio_prompt_path should not be provided.",
        )

    suffix = Path(audio_prompt_file.filename).suffix

    with NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(audio_prompt_file.file, tmp)
        vctts_request.audio_prompt_path = tmp.name

    try:
        with NamedTemporaryFile(mode="wb", suffix=suffix) as temp_audio_output_file:
            temp_audio_output_path = temp_audio_output_file.name
            generate_speech_to_file(vctts_request, temp_audio_output_path)
            return FileResponse(
                path=temp_audio_output_path,
                filename="generated_speech." + suffix.lstrip("."),
                media_type="audio/wav"
            ) 

    except Exception:
        raise HTTPException(
            status_code=500, detail="Error generating speech from text."
        )
    finally:
        os.remove(vctts_request.audio_prompt_path)  # Clean up the temporary file
