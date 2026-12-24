from chatterbox.mtl_tts import SUPPORTED_LANGUAGES
from pydantic import BaseModel, Field, field_validator


class VCTTSRequest(BaseModel):
    text: str = Field(..., description="The text to be converted to speech.")
    language_id: str = Field(..., description="The language ID for the TTS model.")
    exaggeration: float | None = Field(
        default=None, description="Exaggeration factor for the generated speech."
    )
    cfg_weight: float | None = Field(
        default=None, description="CFG weight for controlling the output style."
    )
    temperature: float | None = Field(
        default=None, description="Temperature for randomness in generation."
    )
    repetition_penalty: float | None = Field(
        default=None, description="Penalty for repeated phrases in the output."
    )
    min_p: float | None = Field(
        default=None, description="Minimum probability threshold for token selection."
    )
    top_p: float | None = Field(
        default=None, description="Top-p sampling threshold for token selection."
    )
    target_upm: float | None = Field(
        default=None, description="Target units per minute for the generated speech."
    )
    min_char_per_chunk: int | None = Field(
        default=None, description="Minimum number of characters per chunk for text preprocessing."
    )

    @field_validator("language_id")
    @classmethod
    def validate_language_id(cls, value):
        if value.lower() not in SUPPORTED_LANGUAGES:
            supported_langs = ", ".join(SUPPORTED_LANGUAGES.keys())
            raise ValueError(
                f"Unsupported language_id '{value}'. "
                f"Supported languages: {supported_langs}"
            )
        return value
    