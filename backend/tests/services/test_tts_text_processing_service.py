from src.services.tts_text_processing_service import chunk_by_sentences, ChunkParams


def test_en_basic_chunk_by_sentences():
    text = (
        "This is sentence number one. "
        "This is sentence number two? "
        "This is sentence number three! "
        "Final one for good measure."
    )
    chunk_params = ChunkParams(text=text, language_id="en")
    chunks = chunk_by_sentences(chunk_params)
    assert chunks == [
        "This is sentence number one.",
        "This is sentence number two?",
        "This is sentence number three!",
        "Final one for good measure.",
    ]


def test_ja_basic_chunk_by_sentences():
    text = "これは最初の文です。これは二番目の文です。これは最後の文です。"
    chunk_params = ChunkParams(text=text, language_id="ja", min_char=10)
    chunks = chunk_by_sentences(chunk_params)
    assert chunks == [
        "これは最初の文です。",
        "これは二番目の文です。",
        "これは最後の文です。",
    ]


def test_xx_basic_chunk_by_sentences():
    text = (
        "This is the first sentence. "
        "This is the second sentence! "
        "Is this the third sentence?"
    )
    chunk_params = ChunkParams(text=text, language_id="xx")
    chunks = chunk_by_sentences(chunk_params)
    assert chunks == [
        "This is the first sentence.",
        "This is the second sentence!",
        "Is this the third sentence?",
    ]

def test_en_basic_chunk_by_sentences():
    text = (
        "This is sentence number one. "
        "This is sentence number two? "
        "This is sentence number three! "
        "Final one for good measure."
    )
    chunk_params = ChunkParams(text=text, language_id="en")
    chunks = chunk_by_sentences(chunk_params)
    assert chunks == [
        "This is sentence number one.",
        "This is sentence number two?",
        "This is sentence number three!",
        "Final one for good measure.",
    ]

def test_en_ellipsis_chunk_by_sentences():
    text = (
        "This is sentence number one. . ."
        " This is sentence number two... this is still sentence number two... "
        "This is sentence number three … and still three. . . . "
        "...this is sentence number four ... and still is four… "
        "This is not four anymore."
    )
    chunk_params = ChunkParams(text=text, language_id="en")
    chunks = chunk_by_sentences(chunk_params)
    assert chunks == [
        "This is sentence number one. . .",
        "This is sentence number two...",
        "this is still sentence number two...",
        "This is sentence number three … and still three. . . .",
        "...this is sentence number four ... and still is four…",
        "This is not four anymore.",
    ]


def test_ja_ellipsis_chunk_by_sentences():
    text = "これは最初の文です……これは二番目の文です。これは最後の文です……"
    chunk_params = ChunkParams(text=text, language_id="ja", min_char=10)
    chunks = chunk_by_sentences(chunk_params)
    assert chunks == [
        "これは最初の文です……これは二番目の文です。",
        "これは最後の文です……",
    ]


def test_xx_ellipsis_chunk_by_sentences():
    text = (
        "This is sentence number one. . ."
        " This is sentence number two... this is still sentence number two... "
        "This is sentence number three … and still three. . . . "
        "...this is sentence number four ... and still is four… "
        "This is not four anymore."
    )
    chunk_params = ChunkParams(text=text, language_id="xx")
    chunks = chunk_by_sentences(chunk_params)
    assert chunks == [
        "This is sentence number one. . .",
        "This is sentence number two... this is still sentence number two...",
        "This is sentence number three … and still three. . . .",
        "...this is sentence number four ... and still is four…",
        "This is not four anymore.",
    ]

def test_min_char_chunk_by_sentences():
    text = (
        "Too short. "
        "Sentence will be combined. "
        "Standalone sentence. "
        "Not Standalone sen. "
        "Buffer. "
        "Standalone sentence originally. "
        "All. "
        "Combined."
    )
    min_char = 20
    chunk_params = ChunkParams(text=text, language_id="en", min_char=min_char)
    chunks = chunk_by_sentences(chunk_params)
    assert all(len(chunk) >= min_char for chunk in chunks)
    print(chunks)
    assert chunks == [
        "Too short. Sentence will be combined.",
        "Standalone sentence.",
        "Not Standalone sen. Buffer.",
        "Standalone sentence originally. All. Combined."
    ]