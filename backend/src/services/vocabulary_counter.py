from abc import ABC, abstractmethod
from collections import Counter
from spacy.tokens import Doc

class VocabCounter(ABC):
    @classmethod
    @abstractmethod
    def count(cls, doc: Doc) -> Counter:
        pass

    @classmethod
    @abstractmethod
    def get_supported_languages(cls) -> set[str]:
        pass

class StandardVocabCounter(VocabCounter):
    @classmethod
    def count(cls, doc: Doc) -> Counter:
        vocabulary = []
        for token in doc:
            if token.is_punct or token.is_space or token.is_stop:
                continue
            vocabulary.append(token.lemma_)
        return Counter(vocabulary)

    @classmethod
    def get_supported_languages(cls) -> set[str]:
        return {"en"}

class JaVocabCounter(VocabCounter):
    @classmethod
    def count(cls, doc: Doc) -> Counter:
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

    @classmethod
    def get_supported_languages(cls) -> set[str]:
        return {"ja"}

def get_vocab_counter(language_id: str):
    for vocab_counter in VocabCounter.__subclasses__():
        if language_id in vocab_counter.get_supported_languages():
            return vocab_counter

    raise ValueError(f"VocabCounter does not support {language_id}.")