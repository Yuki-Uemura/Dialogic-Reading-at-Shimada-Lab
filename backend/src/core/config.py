import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]


def _verify_python(python_path: str | None) -> str | None:
    if not python_path:
        return None

    resolved_path = Path(python_path)
    if not resolved_path.is_absolute():
        resolved_path = ROOT_DIR / resolved_path

    resolved_path = resolved_path.resolve()
    if not resolved_path.is_file():
        raise FileNotFoundError(
            f"Configured Python executable does not exist: {resolved_path}"
        )

    return str(resolved_path)


def _verify_conda(conda_environment: str | None) -> str | None:
    if not conda_environment:
        return None

    conda_executable = os.getenv("CONDA_EXE") or "conda"
    try:
        subprocess.run(
            [
                conda_executable,
                "run",
                "--no-capture-output",
                "-n",
                conda_environment,
                "python",
                "--version",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as error:
        raise FileNotFoundError(
            f"Could not find Conda executable: {conda_executable}"
        ) from error
    except subprocess.CalledProcessError as error:
        # conda not available or installed 
        details = (error.stderr or error.stdout or "").strip()
        raise ValueError(
            f"Conda environment '{conda_environment}' is not available"
            + (f": {details}" if details else ".")
        ) from error

    return conda_environment


def _python_command(
    name: str, python_path: str | None, conda_environment: str | None
) -> list[str]:
    if python_path is None and conda_environment is None:
        raise ValueError(
            f"Python and Conda not configured for {name}."
        )

    if conda_environment:
        return [
            os.getenv("CONDA_EXE") or "conda",
            "run",
            "--no-capture-output",
            "-n",
            conda_environment,
            "python",
        ]
    return [python_path]


load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

QWEN_TTS_WORKER_PYTHON = _verify_python(os.getenv("QWEN_TTS_WORKER_PYTHON"))
LIVEPORTRAIT_PYTHON = _verify_python(os.getenv("LIVEPORTRAIT_PYTHON"))
LATENTSYNC_PYTHON = _verify_python(os.getenv("LATENTSYNC_PYTHON"))

QWEN_TTS_WORKER_CONDA_ENV = None
LIVEPORTRAIT_CONDA_ENV = _verify_conda(os.getenv("LIVEPORTRAIT_CONDA_ENV"))
LATENTSYNC_CONDA_ENV = _verify_conda(os.getenv("LATENTSYNC_CONDA_ENV"))

QWEN_TTS_WORKER_COMMAND = _python_command(
    "QWEN_TTS", QWEN_TTS_WORKER_PYTHON, QWEN_TTS_WORKER_CONDA_ENV
)

LIVEPORTRAIT_PYTHON_COMMAND = _python_command(
    "LivePortrait", LIVEPORTRAIT_PYTHON, LIVEPORTRAIT_CONDA_ENV
)
LATENTSYNC_PYTHON_COMMAND = _python_command(
    "LatentSync", LATENTSYNC_PYTHON, LATENTSYNC_CONDA_ENV
)

EXTERNAL_DIR = ROOT_DIR / "external"
LIVEPORTRAIT_ROOT = EXTERNAL_DIR / "LivePortrait"
LATENTSYNC_ROOT = EXTERNAL_DIR / "LatentSync"
