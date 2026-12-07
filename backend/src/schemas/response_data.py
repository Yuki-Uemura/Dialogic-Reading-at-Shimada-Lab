from __future__ import annotations

import datetime
import math
import uuid
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    model_validator,
)


class WordCount(BaseModel):
    model_config = ConfigDict(frozen=True, from_attributes=True)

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
    response_count: int = Field(default=0, exclude=True)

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

class VoiceLevelAggregate(BaseModel):
    """
    Represents duration-weighted and per-response voice level averages.
    応答の集計された音声レベル統計を表す
    """
    max_dbfs: float | None = None
    total_duration: float = Field(default=0.0, exclude=True)
    response_count: int = Field(default=0, exclude=True)
    overall_power_sum: float = Field(default=0.0, exclude=True)
    response_power_sum: float = Field(default=0.0, exclude=True)

    @classmethod
    def from_voice_levels(
        cls,
        voice_levels: list[VoiceLevel],
        durations: list[float | None],
    ) -> VoiceLevelAggregate:
        return cls().add_voice_levels(voice_levels, durations)

    def add_voice_levels(
        self,
        voice_levels: list[VoiceLevel],
        durations: list[float | None],
    ) -> VoiceLevelAggregate:
        for voice_level, duration in zip(voice_levels, durations):
            if duration is None or duration <= 0:
                continue

            if voice_level.max_dbfs is not None and (
                self.max_dbfs is None or voice_level.max_dbfs > self.max_dbfs
            ):
                self.max_dbfs = voice_level.max_dbfs

            if voice_level.avg_dbfs is None:
                continue

            power = 10 ** (voice_level.avg_dbfs / 10)
            self.overall_power_sum += power * duration
            self.response_power_sum += power
            self.total_duration += duration
            self.response_count += 1

        return self

    def add_voice_level_aggregates(
        self,
        aggregates: VoiceLevelAggregate | list[VoiceLevelAggregate],
    ) -> VoiceLevelAggregate:
        if isinstance(aggregates, VoiceLevelAggregate):
            aggregates = [aggregates]

        for aggregate in aggregates:
            self.total_duration += aggregate.total_duration
            self.response_count += aggregate.response_count
            self.overall_power_sum += aggregate.overall_power_sum
            self.response_power_sum += aggregate.response_power_sum
            if aggregate.max_dbfs is not None and (
                self.max_dbfs is None or aggregate.max_dbfs > self.max_dbfs
            ):
                self.max_dbfs = aggregate.max_dbfs

        return self

    @computed_field
    @property
    def avg_dbfs(self) -> float | None:
        if self.total_duration == 0:
            return None
        return self._power_to_dbfs(self.overall_power_sum / self.total_duration)

    @computed_field
    @property
    def avg_dbfs_per_response(self) -> float | None:
        if self.response_count == 0:
            return None
        return self._power_to_dbfs(self.response_power_sum / self.response_count)

    @staticmethod
    def _power_to_dbfs(average_power: float) -> float:
        if average_power == 0:
            return -math.inf
        return 10 * math.log10(average_power)


class SpeechTempo(BaseModel):
    response_duration: float = Field(default=0.0, exclude=True)
    va_duration: float = Field(default=0.0, exclude=True)
    total_units: int = Field(default=0, exclude=True)

    @classmethod
    def from_voice_activity(cls, voice_activity: BaseVoiceActivity | list[BaseVoiceActivity], unit_count: int | list[int]
                            ) -> SpeechTempo:
        return cls().add_voice_activity(voice_activity, unit_count)
    
    def add_voice_activity(self, voice_activity: BaseVoiceActivity | list[BaseVoiceActivity], unit_count: int | list[int]
                           ) -> SpeechTempo:
        if isinstance(voice_activity, BaseVoiceActivity):
            voice_activity = [voice_activity]
        if isinstance(unit_count, int):
            unit_count = [unit_count]
                
        for va in voice_activity:
            self.response_duration += va.response_duration
            self.va_duration += va.va_duration
        
        self.total_units += sum(unit_count)
        return self

    def add_speech_tempo(self, speech_tempo: SpeechTempo | list[SpeechTempo]):
        if isinstance(speech_tempo, SpeechTempo):
            speech_tempo = [speech_tempo]

        for st in speech_tempo:
            self.response_duration += st.response_duration
            self.va_duration += st.va_duration
            self.total_units += st.total_units
        return self

    @computed_field
    @property
    def speaking_rate(self) -> float:
        """speaking rate in units/minute (wpm/cpm)"""
        if self.response_duration == 0:
            return 0.0
        return self.total_units / self.response_duration * 60
        
    @computed_field
    @property
    def articulation_rate(self) -> float: 
        """articulation rate in units/minute (wpm/cpm)"""
        if self.va_duration == 0:
            return 0.0
        return self.total_units / self.va_duration * 60
        

class SessionAggregate(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    voice_activity: VoiceActivityAggregate
    voice_level: VoiceLevelAggregate
    speech_tempo: SpeechTempo
    units_spoken: int
    word_counts: list[WordCount]
    language_code: str
    started_at: datetime.datetime
    ended_at: datetime.datetime | None

    @computed_field
    @property
    def duration(self) -> datetime.timedelta | None:
        if self.ended_at is None:
            return None
        return self.ended_at - self.started_at


class SessionAggregateList(BaseModel):
    aggregates: list[SessionAggregate]


class MultiSessionFilter(BaseModel):
    user_id: uuid.UUID = Field(description="Required filter by user id.")
    language_code: str | None = Field(
        default=None, description="Filter by language.")
    is_completed: bool | None = Field(
        default=None, description="Filter by completed sessions.")
    start_date: datetime.date | None = Field(
        default=None, description="Inclusive start date of aggregation period.")
    end_date: datetime.date | None = Field(
        default=None, description="Inclusive end date of aggregation period.")
    include_session_ids: list[uuid.UUID] | None = Field(
        default=None, description="Only include these session IDs.")
    exclude_session_ids: list[uuid.UUID] | None = Field(
        default=None, description="Exclude these session IDs.")
    extra_session_ids: list[uuid.UUID] | None = Field(
        default=None, description="Additionally include these session IDs with filtered IDs.")


class MultiSessionPageFilter(MultiSessionFilter):
    limit: int = Field(
        default=20, gt=0, le=200, description="Maximum number of sessions to return.",)
    offset: int = Field(
        default=0, ge=0, description="Number of matching sessions to skip.",)
    sort_by: Literal["started_at", "ended_at"] = Field(
        default="started_at", description="Session field to sort by.")
    sort_order: Literal["ascending", "descending"] = Field(
        default="descending", description="Direction to sort sessions.")


class MultiSessionAggregateFilter(MultiSessionFilter):
    language_code: str = Field(description="Required filter by language")

# Aggregate for >1 sessions, language must be the same
class MultiSessionAggregate(BaseModel):
    filter: MultiSessionAggregateFilter
    session_ids: list[uuid.UUID]
    session_count: int
    voice_activity: VoiceActivityAggregate
    voice_level: VoiceLevelAggregate
    speech_tempo: SpeechTempo
    units_spoken: int
    word_counts: list[WordCount]


class SessionCreate(BaseModel):
    user_id: uuid.UUID = Field(description="Id of the user.")
    language_code: str = Field(description="Language of session in ISO 639-1 format.")


class SessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    language_code: str
    started_at: datetime.datetime
    ended_at: datetime.datetime | None
    created_at: datetime.datetime
    updated_at: datetime.datetime


class ResponseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    voice_activity_stat: VoiceActivityStat
    voice_level: VoiceLevel
    speech_tempo: SpeechTempo
    units_spoken: int
    word_counts: list[WordCount]
    created_at: datetime.datetime
    updated_at: datetime.datetime

    @model_validator(mode="before")
    @classmethod
    def validate_response(cls, value: Any) -> Any:
        if isinstance(value, dict) or not hasattr(value, "response_duration"):
            return value

        voice_activity = VoiceActivityStat(
            response_duration=float(value.response_duration or 0),
            va_duration=float(value.va_duration or 0),
            time_to_response=float(value.time_to_response or 0),
        )
        units_spoken = value.units_spoken or 0
        word_counts = [
            WordCount.model_validate(response_word)
            for response_word in value.response_words
        ]
        return {
            "id": value.id,
            "session_id": value.session_id,
            "voice_activity_stat": voice_activity,
            "voice_level": VoiceLevel(
                avg_dbfs=value.avg_dbfs,
                max_dbfs=value.max_dbfs,
            ),
            "speech_tempo": SpeechTempo.from_voice_activity(
                voice_activity, units_spoken
            ),
            "units_spoken": units_spoken,
            "word_counts": word_counts,
            "created_at": value.created_at,
            "updated_at": value.updated_at,
        }