from chatterbox.mtl_tts import SUPPORTED_LANGUAGES
from pydantic import BaseModel, Field, field_validator


class VCTTSRequest(BaseModel):
    text: str = Field(..., description="The text to be converted to speech.")
    language_id: str = Field(..., description="The language ID for the TTS model.")
    audio_prompt_path: str | None = Field(
        default=None, description="Optional path to an audio prompt for voice style."
    )
    exaggeration: float = Field(
        0.5, description="Exaggeration factor for the generated speech."
    )
    cfg_weight: float = Field(
        0.5, description="CFG weight for controlling the output style."
    )
    temperature: float = Field(
        0.8, description="Temperature for randomness in generation."
    )
    repetition_penalty: float = Field(
        2.0, description="Penalty for repeated phrases in the output."
    )
    min_p: float = Field(
        0.05, description="Minimum probability threshold for token selection."
    )
    top_p: float = Field(
        1.0, description="Top-p sampling threshold for token selection."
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
