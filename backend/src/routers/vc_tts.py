import asyncio
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import ValidationError

from src.core.constants import DEFAULT_QWEN_TTS_PARAMS, LIVEPORTRAIT_MIME_TYPES
from src.dependencies import get_lip_sync_service, get_vc_tts_service
from src.schemas.vc_tts import VCTTSRequest
from src.services.lip_sync_service import LipSyncService
from src.services.vc_tts_service import (
    AudioDataType,
    VCTTSParams,
    VcTtsService,
)

router = APIRouter(prefix="/vc_tts", tags=["vc_tts"])

ALLOWED_AUDIO_MIME_TYPES = {"audio/wav", "audio/mpeg", "audio/mp4", "audio/x-m4a"}
AUDIO_OUTPUT_MIME_TYPE = "audio/wav"
AUDIO_OUTPUT_FILE_EXT = ".wav"

ALLOWED_IMAGE_MIME_TYPES = LIVEPORTRAIT_MIME_TYPES

VIDEO_OUTPUT_MIME_TYPE = "video/mp4"
VIDEO_OUTPUT_FILE_EXT = ".mp4"


def vctts_request_from_form(
    text: Annotated[str, Form()],
    language_id: Annotated[str, Form()],
    reference_text: Annotated[str | None, Form()] = None,
    temperature: Annotated[float | None, Form()] = DEFAULT_QWEN_TTS_PARAMS[
        "temperature"
    ],
    top_p: Annotated[float | None, Form()] = DEFAULT_QWEN_TTS_PARAMS["top_p"],
    top_k: Annotated[int | None, Form()] = DEFAULT_QWEN_TTS_PARAMS["top_k"],
    repetition_penalty: Annotated[
        float | None, Form()
    ] = DEFAULT_QWEN_TTS_PARAMS["repetition_penalty"],
    target_upm: Annotated[float | None, Form()] = None,
    min_char_per_chunk: Annotated[int | None, Form()] = None,
) -> VCTTSRequest:
    try:
        return VCTTSRequest(
            text=text,
            language_id=language_id,
            reference_text=reference_text,
            temperature=temperature,
            repetition_penalty=repetition_penalty,
            top_p=top_p,
            top_k=top_k,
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
    service: Annotated[VcTtsService, Depends(get_vc_tts_service)]
):
    """
    Generate speech from text using Qwen3-TTS voice cloning.
    """
    # Validate audio prompt file types
    if audio_prompt_file.content_type not in ALLOWED_AUDIO_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Invalid audio file format. Only .wav and .mp3 are allowed.",
        )

    suffix = Path(audio_prompt_file.filename).suffix

    file_content = await audio_prompt_file.read()
    with NamedTemporaryFile(mode="wb", delete=False, suffix=suffix) as tmp:
        tmp.write(file_content)
        vctts_params = VCTTSParams(
            **vctts_request.model_dump(exclude_none=True),
            reference_audio_path=tmp.name,
        )

    try:
        with NamedTemporaryFile(delete=False, suffix=AUDIO_OUTPUT_FILE_EXT) as temp_audio_output_file:
            temp_audio_output_path = temp_audio_output_file.name

        background_tasks.add_task(os.remove, temp_audio_output_path)

        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None, lambda: service.generate_speech(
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
        os.remove(vctts_params.reference_audio_path)


@router.post("/generate-speech-stream", response_class=StreamingResponse)
async def generate_speech_stream_with_prompt(
    vctts_request: Annotated[VCTTSRequest, Depends(vctts_request_from_form)],
    audio_prompt_file: UploadFile,
    background_tasks: BackgroundTasks,
    service: Annotated[VcTtsService, Depends(get_vc_tts_service)]
):
    """
    Generate a speech stream using Qwen3-TTS voice cloning.
    """
    # Validate audio prompt file types
    if audio_prompt_file.content_type not in ALLOWED_AUDIO_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Invalid audio file format. Only .wav and .mp3 are allowed.",
        )

    suffix = Path(audio_prompt_file.filename).suffix

    file_content = await audio_prompt_file.read()
    with NamedTemporaryFile(mode="wb", delete=False, suffix=suffix) as tmp:
        tmp.write(file_content)
        vctts_params = VCTTSParams(
            **vctts_request.model_dump(exclude_none=True),
            reference_audio_path=tmp.name,
        )
        background_tasks.add_task(os.remove, tmp.name)


    try:
        return StreamingResponse(
            service.generate_speech_stream(vctts_params),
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


@router.post("/generate-video", response_class=FileResponse)
async def generate_video_with_prompt(
    vctts_request: Annotated[VCTTSRequest, Depends(vctts_request_from_form)],
    audio_prompt_file: UploadFile,
    image_prompt_file: UploadFile,
    background_tasks: BackgroundTasks,
    tts_service: Annotated[VcTtsService, Depends(get_vc_tts_service)],
    lip_sync_service: Annotated[LipSyncService, Depends(get_lip_sync_service)]
):
    """
    Generate speech from text using Qwen3-TTS voice cloning.
    """
    # Validate audio prompt file types
    if audio_prompt_file.content_type not in ALLOWED_AUDIO_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Invalid audio file format. Only .wav and .mp3 are allowed.",
        )

    if image_prompt_file.content_type not in ALLOWED_IMAGE_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file format. Only .jpg, .jpeg, .png, .webp, and .bmp are allowed.",
        )

    suffix = Path(audio_prompt_file.filename).suffix

    file_content = await audio_prompt_file.read()
    with NamedTemporaryFile(mode="wb", delete=False, suffix=suffix) as tmp:
        tmp.write(file_content)
        vctts_params = VCTTSParams(
            **vctts_request.model_dump(exclude_none=True),
            reference_audio_path=tmp.name,
        )

    suffix = Path(image_prompt_file.filename).suffix
    file_content = await image_prompt_file.read()
    with NamedTemporaryFile(mode="wb", delete=False, suffix=suffix) as tmp:
        tmp.write(file_content)
        reference_image_path = tmp.name


    try:
        with NamedTemporaryFile(delete=False, suffix=AUDIO_OUTPUT_FILE_EXT) as temp_audio_output_file:
            temp_audio_output_path = temp_audio_output_file.name

        with NamedTemporaryFile(delete=False, suffix=VIDEO_OUTPUT_FILE_EXT) as temp_video_output_file:
            temp_video_output_path = temp_video_output_file.name

        background_tasks.add_task(os.remove, temp_audio_output_path)
        background_tasks.add_task(os.remove, temp_video_output_path)

        loop = asyncio.get_running_loop()

        print("calling tts")

        await loop.run_in_executor(
            None, lambda: tts_service.generate_speech(
                vctts_params=vctts_params,
                output_type=AudioDataType.FILE,
                output_path=temp_audio_output_path
            ),
        )

        print("calling lipsync")

        await loop.run_in_executor(
            None, lambda: lip_sync_service.generate_lipsync(
                ref_audio=temp_audio_output_path,
                ref_image=reference_image_path,
                output_path=temp_video_output_path
            ),
        )

        return FileResponse(
            path=temp_video_output_path,
            filename="generated_video" + VIDEO_OUTPUT_FILE_EXT,
            media_type=VIDEO_OUTPUT_MIME_TYPE,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error generating speech from text. {e}"
        )
    finally:
        # Clean up temporary files
        os.remove(vctts_params.reference_audio_path)