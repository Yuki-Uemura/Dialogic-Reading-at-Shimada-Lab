import asyncio
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import ValidationError

from src.schemas.vc_tts import VCTTSRequest
from src.services.vc_tts_service import AudioDataType, VCTTSParams, generate_speech, generate_speech_stream

router = APIRouter(prefix="/vc_tts", tags=["vc_tts"])

ALLOWED_AUDIO_MIME_TYPES = {"audio/wav", "audio/mpeg"}
AUDIO_OUTPUT_MIME_TYPE = "audio/wav"
AUDIO_OUTPUT_FILE_EXT = ".wav"


def vctts_request_from_form(
    text: Annotated[str, Form()],
    language_id: Annotated[str, Form()],
    exaggeration: Annotated[float, Form()] = None,
    cfg_weight: Annotated[float, Form()] = None,
    temperature: Annotated[float, Form()] = None,
    repetition_penalty: Annotated[float, Form()] = None,
    min_p: Annotated[float, Form()] = None,
    top_p: Annotated[float, Form()] = None,
    target_upm: Annotated[float, Form()] = None,
    min_char_per_chunk: Annotated[float, Form()] = None
) -> VCTTSRequest:
    try:
        return VCTTSRequest(
            text=text,
            language_id=language_id,
            exaggeration=exaggeration,
            cfg_weight=cfg_weight,
            temperature=temperature,
            repetition_penalty=repetition_penalty,
            min_p=min_p,
            top_p=top_p,
            target_upm=target_upm,
            min_char_per_chunk=min_char_per_chunk,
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
        vctts_params = VCTTSParams(**vctts_request.model_dump(), audio_prompt_path=tmp.name)

    try:
        with NamedTemporaryFile(delete=False, suffix=AUDIO_OUTPUT_FILE_EXT) as temp_audio_output_file:
            temp_audio_output_path = temp_audio_output_file.name

        background_tasks.add_task(os.remove, temp_audio_output_path)

        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None, lambda: generate_speech(
                vctts_params=vctts_params,
                output_type=AudioDataType.FILE,
                output_path=temp_audio_output_path
            ),
        )

        return FileResponse(
            path=temp_audio_output_path,
            filename="generated_speech" + AUDIO_OUTPUT_FILE_EXT,
            media_type=AUDIO_OUTPUT_MIME_TYPE,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error generating speech from text. {e}"
        )
    finally:
        # Clean up temporary files
        os.remove(vctts_params.audio_prompt_path)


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
        vctts_params = VCTTSParams(**vctts_request.model_dump(), audio_prompt_path=tmp.name)
        background_tasks.add_task(os.remove, tmp.name)


    try:
        return StreamingResponse(
            generate_speech_stream(vctts_params),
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
