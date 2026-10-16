import threading
import warnings
from dataclasses import dataclass

import spacy

_language_pipelines = {
    "en": "en_core_web_sm",
    "ja": "ja_core_news_sm",
    "xx": "xx_sent_ud_sm",
}


_thread_local = threading.local()


@dataclass()
class ChunkParams():
    text: str
    language_id: str = "xx"
    min_char: int = 20


def _get_local_nlp(language_id: str) -> spacy.language.Language:
    """
    Retrieves the nlp of the calling thread of the selected language
    """
    if language_id not in _language_pipelines:
        language_id = "xx"

    if not hasattr(_thread_local, "nlp_cache"):
        _thread_local.nlp_cache = {}

    if language_id in _thread_local.nlp_cache:
        return _thread_local.nlp_cache[language_id]

    try:
        # Loads NLP for language and exclude to save RAM
        nlp = spacy.load(
            _language_pipelines[language_id], exclude=["ner", "tagger", "lemmatizer"]
        )
    except OSError:
        warnings.warn(
            f"Language Pipeline {_language_pipelines[language_id]} not installed, run 'python -m spacy download {_language_pipelines[language_id]}'",
            category=ImportWarning,
        )

        # Loads default if pipeline is not installed
        nlp = spacy.blank(language_id)
        nlp.add_pipe("sentencizer")

    _thread_local.nlp_cache[language_id] = nlp

    return _thread_local.nlp_cache[language_id]


def chunk_by_sentences(chunk_params: ChunkParams):
    nlp = _get_local_nlp(chunk_params.language_id)
    doc = nlp(chunk_params.text)
    chunks = []

    for sent in doc.sents:
        # TODO: Add logic to ensure each chunk contains at least min_char characters.
        chunks.append(sent.text)

    return chunks
