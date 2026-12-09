import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
QWEN_TTS_WORKER_PYTHON = os.getenv("QWEN_TTS_WORKER_PYTHON")
