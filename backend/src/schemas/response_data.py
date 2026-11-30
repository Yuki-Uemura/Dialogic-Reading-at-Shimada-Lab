from pydantic import BaseModel, ConfigDict

class WordCount(BaseModel):
    model_config = ConfigDict(frozen=True)

    word: str
    count: int


class VoiceActivityStat(BaseModel):
    """Voice activity statistic of a response

    Attributes:
        response_duration (float): Total duration from first to last voice activity
        va_duration (float): Total duration of voice activity
        time_to_response (float): Total duration before first voice activity
        pause_duration (float): The calculated pause duration within response
    """
    model_config = ConfigDict(frozen=True)

    response_duration: float
    va_duration: float
    time_to_response: float

    @property
    def pause_duration(self) -> float:
        """Calculates total pause duration during response"""
        return self.response_duration - self.va_duration