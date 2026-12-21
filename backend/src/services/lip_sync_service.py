import shutil
import subprocess
import tempfile
from pathlib import Path
from uuid import uuid4

from src.core.config import (
    LATENTSYNC_PYTHON_COMMAND,
    LATENTSYNC_ROOT,
    LIVEPORTRAIT_PYTHON_COMMAND,
    LIVEPORTRAIT_ROOT,
    ROOT_DIR,
)
from src.core.model_slot import BaseModelManager, ModelSlot

class LipSyncModelManager(BaseModelManager):

    def __init__(self, model_slot: ModelSlot):
        super().__init__(model_slot)

    def generate_lipsync(
        self, ref_audio: str | Path, ref_image: str | Path, output_path: str | Path
    ) -> Path:


        DRIVING_VIDEO = (
            ROOT_DIR / "data" / "ref_video.pkl"
        )
        audio_path = Path(ref_audio).resolve()
        image_path = Path(ref_image).resolve()
        output_path = Path(output_path).resolve()

        if not audio_path.is_file():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        if not image_path.is_file():
            raise FileNotFoundError(f"Image file not found: {image_path}")
        if not DRIVING_VIDEO.is_file():
            raise FileNotFoundError(f"LivePortrait driving video not found: {DRIVING_VIDEO}")

        with self.model_slot.use(self), tempfile.TemporaryDirectory(
            prefix="lipsync-"
        ) as temp_dir:
            working_dir = Path(temp_dir)
            liveportrait_output_dir = working_dir / "liveportrait"
            liveportrait_output_dir.mkdir()
            staged_audio_path = working_dir / "input.wav"
            shutil.copyfile(audio_path, staged_audio_path)

            subprocess.run(
                [
                    *LIVEPORTRAIT_PYTHON_COMMAND,
                    "inference.py",
                    "-s",
                    str(image_path),
                    "-d",
                    str(DRIVING_VIDEO),
                    "-o",
                    str(liveportrait_output_dir),
                ],
                cwd=LIVEPORTRAIT_ROOT,
                check=True,
            )

            ref_video_path = liveportrait_output_dir / (
                f"{image_path.stem}--{DRIVING_VIDEO.stem}.mp4"
            )

            if not ref_video_path.is_file():
                raise FileNotFoundError(
                    f"LivePortrait did not produce the reference video: {ref_video_path}"
                )

            subprocess.run(
                [
                    *LATENTSYNC_PYTHON_COMMAND,
                    "-m",
                    "scripts.inference",
                    "--unet_config_path",
                    "configs/unet/stage2.yaml",
                    "--inference_ckpt_path",
                    "checkpoints/latentsync_unet.pt",
                    "--guidance_scale",
                    "2.0",
                    "--video_path",
                    str(ref_video_path),
                    "--audio_path",
                    str(staged_audio_path),
                    "--video_out_path",
                    str(output_path),
                ],
                cwd=LATENTSYNC_ROOT,
                check=True,
            )

        return output_path
    
    # No need to load and unload model as done after each generation
    def load_model(self) -> None:
        pass
    
    def unload_model(self) -> None:
        pass


class LipSyncService:
    def __init__(self, model_manager: LipSyncModelManager):
        self._model_manager = model_manager

    def generate_lipsync(self, ref_audio: str | Path, ref_image: str | Path, output_path: str | Path):
        return self._model_manager.generate_lipsync(ref_audio=ref_audio, ref_image=ref_image, output_path=output_path)