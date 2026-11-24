from collections import Counter

from src.services.text_analysis_service import get_vocab_count


def test_en_get_vocab_count():
    text = (
        "This is a test sentence, common words should be excluded. "
        "Other words should be included"
    )

    correct_vocab_count = {
        'word': 2, 
        'test': 1, 
        'sentence': 1, 
        'common': 1, 
        'exclude': 1, 
        'include': 1
        }

    vocab_count = get_vocab_count(text, "en")
    assert isinstance(vocab_count, Counter)
    assert vocab_count == Counter(correct_vocab_count)


def test_jp_get_vocab_count():
    text = (
        "これはテスト用の文です。一般的な単語は除外されるべきです。"
        "その他の単語は含まれるべきです。"
    )

    correct_vocab_count = {
        '単語': 2, 
        'テスト': 1, 
        '~用': 1, 
        '文': 1, 
        '一般': 1,
        '~的': 1, 
        '除外': 1, 
        '他': 1, 
        '含む': 1
        }

    vocab_count = get_vocab_count(text, "ja")
    assert isinstance(vocab_count, Counter)
    assert vocab_count == Counter(correct_vocab_count)