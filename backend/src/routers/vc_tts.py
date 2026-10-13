import os
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import ValidationError

from src.schemas.vc_tts import VCTTSRequest
from src.services.vc_tts_service import generate_speech_to_file

router = APIRouter(prefix="/vc_tts", tags=["vc_tts"])

ALLOWED_AUDIO_MIME_TYPES = {"audio/wav", "audio/mpeg"}


def vctts_request_from_form(
    text: Annotated[str, Form()],
    language_id: Annotated[str, Form()],
    audio_prompt_path: Annotated[str | None, Form()] = None,
    exaggeration: Annotated[float, Form()] = 0.5,
    cfg_weight: Annotated[float, Form()] = 0.5,
    temperature: Annotated[float, Form()] = 0.8,
    repetition_penalty: Annotated[float, Form()] = 2.0,
    min_p: Annotated[float, Form()] = 0.05,
    top_p: Annotated[float, Form()] = 1.0,
) -> VCTTSRequest:
    try:
        return VCTTSRequest(
            text=text,
            language_id=language_id,
            audio_prompt_path=audio_prompt_path,
            exaggeration=exaggeration,
            cfg_weight=cfg_weight,
            temperature=temperature,
            repetition_penalty=repetition_penalty,
            min_p=min_p,
            top_p=top_p,
        )
    except ValidationError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid request: {e}"
        )


@router.post("/generate-speech", response_class=FileResponse)
def generate_speech_with_audio_prompt_endpoint(
    vctts_request: Annotated[VCTTSRequest, Depends(vctts_request_from_form)],
    audio_prompt_file: UploadFile,
    background_tasks: BackgroundTasks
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
        with NamedTemporaryFile(delete=False, suffix=suffix) as temp_audio_output_file:
            temp_audio_output_path = temp_audio_output_file.name

        generate_speech_to_file(vctts_request, temp_audio_output_path)
        background_tasks.add_task(os.remove, temp_audio_output_path)

        return FileResponse(
            path=temp_audio_output_path,
            filename="generated_speech." + suffix.lstrip("."),
            media_type=audio_prompt_file.content_type
        ) 
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error generating speech from text. {vctts_request.audio_prompt_path}. {e}"
        )
    finally:
        # Clean up temporary files
        os.remove(vctts_request.audio_prompt_path)
