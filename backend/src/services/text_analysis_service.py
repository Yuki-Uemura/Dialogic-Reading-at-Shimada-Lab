import threading
from collections import Counter
from dataclasses import dataclass

import spacy

from src.core.constants import UNSPACED_LANGUAGES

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
        if not token.is_punct and not token.is_space and not token.is_stop:
            vocabulary.append(token.lemma_.lower())

    return Counter(vocabulary)
    