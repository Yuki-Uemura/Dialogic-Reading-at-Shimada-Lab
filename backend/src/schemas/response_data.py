from __future__ import annotations

import datetime

from pydantic import BaseModel, ConfigDict, computed_field


class WordCount(BaseModel):
    model_config = ConfigDict(frozen=True)

    word: str
    count: int

class BaseVoiceActivity(BaseModel):
    """
    Base voice activity statistic
    基本音声活動統計
    
    Attributes:
        response_duration (float): Total duration from first to last voice activity
        va_duration (float): Total duration of voice activity from first voice activity
        time_to_response (float): Total duration before first voice activity
        pause_duration (float): The calculated pause duration within response
        total_duration (float): The calculated total duration of response

    属性：
        response_duration (float): 最初の音声活動から最後の音声活動までの合計時間
        va_duration (float): 最初の音声活動からの音声活動の合計時間
        time_to_response (float): 最初の音声活動が始まるまでの合計時間
        pause_duration (float): 応答内の計算された休止時間
        total_duration (float): 計算された応答の合計時間
    """
    response_duration: float = 0.0
    va_duration: float = 0.0
    time_to_response: float = 0.0

    @computed_field
    @property
    def pause_duration(self) -> float:
        """Calculates total pause duration"""
        return self.response_duration - self.va_duration

    @computed_field
    @property
    def total_duration(self) -> float:
        """Calculates total duration"""
        return self.response_duration + self.time_to_response

# Separate classes used to separate functionality clearly,
#  however functionally they are the same
# 機能を明確に区別するために別々のクラスが使用されているが、
#  機能的には同じものである

class VoiceActivityStat(BaseVoiceActivity):
    """
    Represents voice activity statistic of a response
    応答の音声活動統計を表す
    """
    model_config = ConfigDict(frozen=True)

class VoiceActivityAverage(BaseVoiceActivity):
    """
    Represents average voice activity statistic
    平均音声アクティビティ統計を表す
    """
    model_config = ConfigDict(frozen=True)

class VoiceActivityAggregate(BaseVoiceActivity):
    """
    Represent aggregated voice activity statistics of responses
    応答の集計された音声アクティビティ統計を表す
    """
    response_count: int = 0

    @classmethod
    def from_voice_activity_stats(
        cls, 
        stats: (
            list[VoiceActivityStat | VoiceActivityAggregate] |
            VoiceActivityStat | VoiceActivityAggregate
        ) 
    ) -> VoiceActivityAggregate:
        return cls().add_voice_activity(stats)

    def add_voice_activity(
        self,
        voice_activities: (
            list[VoiceActivityStat | VoiceActivityAggregate]
            | VoiceActivityStat
            | VoiceActivityAggregate
        ),
    ) -> VoiceActivityAggregate:

        if isinstance(voice_activities, (VoiceActivityStat, VoiceActivityAggregate)):
            voice_activities = [voice_activities]

        for va in voice_activities:
            if (
                va.response_duration == 0
                and va.va_duration == 0
                and va.time_to_response == 0
            ):
                continue

            self.response_duration += va.response_duration
            self.va_duration += va.va_duration
            self.time_to_response += va.time_to_response
            self.response_count += va.response_count if isinstance(va, VoiceActivityAggregate) else 1

        return self

    @computed_field
    @property
    def average(self) -> VoiceActivityAverage:
        if self.response_count == 0:
            return VoiceActivityAverage()
        return VoiceActivityAverage(
            response_duration=self.response_duration/self.response_count,
            va_duration=self.va_duration/self.response_count,
            time_to_response=self.time_to_response/self.response_count
        )


class BaseVoiceLevel(BaseModel):
    """
    Base voice level statistics
    基本音声レベル統計
    """
    avg_dbfs: float | None = None
    max_dbfs: float | None = None    

class VoiceLevel(BaseVoiceLevel):
    """
    Represents voice level statistics of a response
    応答の音声レベル統計を表す
    """
    model_config = ConfigDict(frozen=True)

class AggregateVoiceLevel(BaseVoiceLevel):
    """
    Represents aggregated voice level statistics of responses
    応答の集計された音声レベル統計を表す
    """
    
    
class ResponseRead(BaseModel):
    voice_activity_stat: VoiceActivityStat
    voice_level: VoiceLevel
    units_spoken: int
    created_at: datetime.datetime