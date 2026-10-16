import threading
from typing import List
import warnings
from dataclasses import dataclass

import spacy

from src.core.constants import UNSPACED_LANGUAGES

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

    if chunk_params.language_id in UNSPACED_LANGUAGES:
        intersentence = ""
        intersentence_length = 0
    else:
        intersentence = " "
        intersentence_length = 1

    doc = nlp(chunk_params.text)
    chunks: List[str] = []
    curr_chunk: List[str] = []
    curr_length = 0

    for sent in doc.sents:
        sent_text = sent.text
        curr_chunk.append(sent_text)
        curr_length += len(sent_text)

        # Append chunk only when above min_char
        if curr_length >= chunk_params.min_char:
            chunks.append(intersentence.join(curr_chunk))
            curr_chunk = []
            curr_length = 0

        else:
            # Whitespace between this and next sentence
            curr_length += intersentence_length 
            

    # Return current chunk when no chunks have been made
    if len(chunks) == 0:
        return [intersentence.join(curr_chunk)]

    # Add remaining chunk to final chunk
    if curr_chunk and chunks:
        chunks[-1] += intersentence + intersentence.join(curr_chunk)

    return chunks
