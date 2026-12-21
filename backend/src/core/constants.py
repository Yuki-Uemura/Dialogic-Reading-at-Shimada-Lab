import enum

# Language Direction Enum
class Direction(enum.Enum):
    LTR = "ltr"
    RTL = "rtl"

class RateUnit(enum.Enum):
    WPM = "wpm"
    CPM = "cpm"

# Text-to-Speech
QWEN_TTS_LANGUAGES = {
    "zh": "Chinese",
    "en": "English",
    "ja": "Japanese",
    "ko": "Korean",
    "de": "German",
    "fr": "French",
    "ru": "Russian",
    "pt": "Portuguese",
    "es": "Spanish",
    "it": "Italian",
}

DEFAULT_QWEN_TTS_PARAMS = {
    "temperature": 0.9,
    "top_p": 1.0,
    "top_k": 50,
    "repetition_penalty": 1.05,
}

UNSPACED_LANGUAGES = {"zh", "ja"}

# Response Analysis
WPM_LANGUAGES = {"en"}
CPM_LANGUAGES = {"ja"}


LIVEPORTRAIT_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/bmp"}