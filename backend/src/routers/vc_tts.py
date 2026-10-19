import asyncio
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import ValidationError

from src.schemas.vc_tts import VCTTSRequest
from src.services.vc_tts_service import generate_speech_to_file, generate_speech_stream
from src.services.tts_text_processing_service import ChunkParams

router = APIRouter(prefix="/vc_tts", tags=["vc_tts"])

ALLOWED_AUDIO_MIME_TYPES = {"audio/wav", "audio/mpeg"}
AUDIO_OUTPUT_MIME_TYPE = "audio/wav"
AUDIO_OUTPUT_FILE_EXT = ".wav"

def vctts_request_from_form(
    text: Annotated[str, Form()],
    language_id: Annotated[str, Form()],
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
            audio_prompt_path=None,
            exaggeration=exaggeration,
            cfg_weight=cfg_weight,
            temperature=temperature,
            repetition_penalty=repetition_penalty,
            min_p=min_p,
            top_p=top_p,
        )
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=f"Invalid request: {e}")


@router.post("/generate-speech", response_class=FileResponse)
async def generate_speech_with_prompt(
    vctts_request: Annotated[VCTTSRequest, Depends(vctts_request_from_form)],
    audio_prompt_file: UploadFile,
    background_tasks: BackgroundTasks,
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

    suffix = Path(audio_prompt_file.filename).suffix

    file_content = await audio_prompt_file.read()
    with NamedTemporaryFile(mode="wb", delete=False, suffix=suffix) as tmp:
        tmp.write(file_content)
        vctts_request.audio_prompt_path = tmp.name

    try:
        with NamedTemporaryFile(delete=False, suffix=AUDIO_OUTPUT_FILE_EXT) as temp_audio_output_file:
            temp_audio_output_path = temp_audio_output_file.name

        background_tasks.add_task(os.remove, temp_audio_output_path)

        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None, generate_speech_to_file, vctts_request, temp_audio_output_path
        )

        return FileResponse(
            path=temp_audio_output_path,
            filename="generated_speech" + AUDIO_OUTPUT_FILE_EXT,
            media_type=audio_prompt_file.content_type,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error generating speech from text. {e}"
        )
    finally:
        # Clean up temporary files
        os.remove(vctts_request.audio_prompt_path)


@router.post("/generate-speech-stream", response_class=StreamingResponse)
async def generate_speech_stream_with_prompt(
    vctts_request: Annotated[VCTTSRequest, Depends(vctts_request_from_form)],
    audio_prompt_file: UploadFile,
    background_tasks: BackgroundTasks
):
    """
    Generate a speech StreamingResponse from text using the Chatterbox Multilingual TTS model.
    """
    # Validate audio prompt file types
    if not audio_prompt_file.content_type in ALLOWED_AUDIO_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Invalid audio file format. Only .wav and .mp3 are allowed.",
        )

    suffix = Path(audio_prompt_file.filename).suffix

    file_content = await audio_prompt_file.read()
    with NamedTemporaryFile(mode="wb", delete=False, suffix=suffix) as tmp:
        tmp.write(file_content)
        vctts_request.audio_prompt_path = tmp.name
        background_tasks.add_task(os.remove, tmp.name)

    chunk_params = ChunkParams(vctts_request.text, vctts_request.language_id)

    try:
        return StreamingResponse(
            generate_speech_stream(vctts_request, chunk_params),
            media_type=AUDIO_OUTPUT_MIME_TYPE,
            headers={
            "Content-Disposition": "attachment; filename=speech_stream" + AUDIO_OUTPUT_FILE_EXT,
            "Transfer-Encoding": "chunked",
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"  # Disable nginx buffering for true streaming
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error generating speech from text. {e}"
        )
