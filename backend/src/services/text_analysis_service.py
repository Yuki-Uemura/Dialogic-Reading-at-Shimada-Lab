import threading
from collections import Counter
from dataclasses import dataclass
from abc import ABC, abstractmethod

import spacy

from src.core.constants import UNSPACED_LANGUAGES, CPM_LANGUAGES, WPM_LANGUAGES

_language_pipelines = {
    "en": "en_core_web_sm",
    "ja": "ja_core_news_sm",
    "xx": "xx_sent_ud_sm",
}


_thread_local = threading.local()


def _get_local_nlp(language_id: str) -> spacy.language.Language:
    """
    Retrieves the nlp of the calling thread of the selected language
    """
    if language_id not in _language_pipelines:
        language_id = "xx"

    if not hasattr(_thread_local, "nlp_all_cache"):
        _thread_local.nlp_all_cache = {}

    if language_id in _thread_local.nlp_all_cache:
        return _thread_local.nlp_all_cache[language_id]

    # Loads NLP for language
    nlp = spacy.load(
        _language_pipelines[language_id]
    )

    _thread_local.nlp_all_cache[language_id] = nlp

    return _thread_local.nlp_all_cache[language_id]


def get_vocab_count(text: str, language_id: str) -> Counter:
    nlp = _get_local_nlp(language_id)
    doc = nlp(text)

    vocabulary = []
    for token in doc:
        if token.is_punct or token.is_space or token.is_stop:
            continue
      
        if "接頭辞" in token.tag_:
            vocabulary.append(f"{token.lemma_.lower()}~")
        elif "接尾辞" in token.tag_ or "補助動詞" in token.tag_:
            vocabulary.append(f"~{token.lemma_.lower()}")
        else:
            vocabulary.append(token.lemma_.lower())

    return Counter(vocabulary)


class UnitCounter(ABC):
    def __init__(self, count=0):
        self._count: int = count

    @abstractmethod
    def __add__(self, other: str):
        pass

    @property
    def count(self):
        return self._count

    @count.setter
    def count(self, value):
        if type(value) !=  int:
            raise TypeError("UnitCounter.count must be an integer.")
        self._count = value


class WPMUnitCounter(UnitCounter):
    def __add__(self, other: str):
        return WPMUnitCounter(super().count + len(other.split(" ")))


class CPMUnitCounter(UnitCounter):
    def __add__(self, other: str):
        return CPMUnitCounter(super().count + len(other))


def get_unit_counter(language_id) -> UnitCounter:
    if language_id in CPM_LANGUAGES:
        return CPMUnitCounter()
    if language_id in WPM_LANGUAGES:
        return WPMUnitCounter()
    raise NotImplementedError(f"UnitCounter not implemented for {language_id}")


def get_unit_count(text: str, language_id: str) -> int:
    """
    Calculates unit count of transcription for wpm or cpm calculation
    """
    nlp = _get_local_nlp(language_id)
    doc = nlp(text)
    
    unit_counter = get_unit_counter(language_id)
    
    for token in doc:
        if not token.is_punct and not token.is_space:
            unit_counter += token.text

    return unit_counter.count