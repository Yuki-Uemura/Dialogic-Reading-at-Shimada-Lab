from pydantic import BaseModel, ConfigDict

class WordCount(BaseModel):
    model_config = ConfigDict(frozen=True)

    word: str
    count: int
