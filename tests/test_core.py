"""核心模块测试（使用假模型，离线运行）"""
import sys
import types

import pytest

from context_relevance_scorer.core import RelevanceScorer


class FakeModel:
    def __init__(self, scores):
        self.scores = list(scores)
        self.calls = []

    def predict(self, pairs):
        self.calls.append(pairs)
        return self.scores[:len(pairs)]


def test_score_single():
    model = FakeModel([0.85])
    scorer = RelevanceScorer(threshold=0.5, model=model)

    score = scorer.score_single("What is Python?", "Python is a language")

    assert score == pytest.approx(0.85)
    assert model.calls == [[("What is Python?", "Python is a language")]]


def test_score_batch():
    model = FakeModel([0.9, 0.2, 0.5])
    scorer = RelevanceScorer(threshold=0.5, model=model)
    documents = ["Python is a language", "The weather is nice", "Python data science"]

    results = scorer.score_batch("What is Python?", documents)

    assert results == [
        ("Python is a language", 0.9, True),
        ("The weather is nice", 0.2, False),
        ("Python data science", 0.5, True),
    ]


def test_threshold_is_inclusive():
    scorer = RelevanceScorer(threshold=0.5, model=FakeModel([0.5]))

    score = scorer.score_single("q", "d")

    assert score == 0.5
    assert 0.5 >= scorer.threshold


def test_filter_documents():
    model = FakeModel([0.9, 0.2, 0.5])
    scorer = RelevanceScorer(threshold=0.5, model=model)
    documents = ["Python is a language", "The weather is nice", "Python data science"]

    filtered = scorer.filter_documents("What is Python?", documents)

    assert filtered == ["Python is a language", "Python data science"]


def test_load_model_is_lazy_and_cached(monkeypatch):
    created = []

    class FakeCrossEncoder:
        def __init__(self, name):
            created.append(name)

        def predict(self, pairs):
            return [0.1 for _ in pairs]

    fake_module = types.ModuleType("sentence_transformers")
    fake_module.CrossEncoder = FakeCrossEncoder
    monkeypatch.setitem(sys.modules, "sentence_transformers", fake_module)

    scorer = RelevanceScorer(model_name="test-model", threshold=0.5)
    assert scorer._model is None

    scorer.load_model()
    scorer.load_model()

    assert created == ["test-model"]
    assert scorer.score_single("q", "d") == pytest.approx(0.1)
