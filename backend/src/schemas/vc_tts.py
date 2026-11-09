from pydantic import BaseModel, Field, field_validator

from src.core.constants import DEFAULT_QWEN_TTS_PARAMS, QWEN_TTS_LANGUAGES


class VCTTSRequest(BaseModel):
    text: str = Field(..., description="The text to be converted to speech.")
    language_id: str = Field(..., description="The language ID for the TTS model.")
    reference_text: str | None = Field(
        default=None,
        description="Transcript of the uploaded voice prompt, if available.",
    )
    temperature: float | None = Field(
        default=DEFAULT_QWEN_TTS_PARAMS["temperature"],
        description="Temperature for randomness in generation.",
    )
    top_p: float | None = Field(
        default=DEFAULT_QWEN_TTS_PARAMS["top_p"],
        description="Top-p sampling threshold for token selection.",
    )
    top_k: int | None = Field(
        default=DEFAULT_QWEN_TTS_PARAMS["top_k"],
        description="Top-k sampling threshold for token selection.",
    )
    repetition_penalty: float | None = Field(
        default=DEFAULT_QWEN_TTS_PARAMS["repetition_penalty"],
        description="Penalty for repeated phrases in the output.",
    )
    target_upm: float | None = Field(
        default=None, description="Target units per minute for the generated speech."
    )
    min_char_per_chunk: int | None = Field(
        default=None,
        description="Minimum number of characters per chunk for text preprocessing.",
    )

    @field_validator("language_id")
    @classmethod
    def validate_language_id(cls, value):
        if value.lower() not in QWEN_TTS_LANGUAGES:
            supported_langs = ", ".join(QWEN_TTS_LANGUAGES.keys())
            raise ValueError(
                f"Unsupported language_id '{value}'. "
                f"Supported languages: {supported_langs}"
            )
        return value
    