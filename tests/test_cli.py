"""CLI 测试（不下载模型）"""
import json

from typer.testing import CliRunner

from context_relevance_scorer import cli as cli_module
from context_relevance_scorer.cli import app

runner = CliRunner()


class FakeScorer:
    def __init__(self, model_name, threshold):
        self.model_name = model_name
        self.threshold = threshold

    def score_batch(self, query, documents):
        return [
            (doc, 0.9 if "Python" in doc else 0.1, "Python" in doc)
            for doc in documents
        ]


def test_help_works_without_loading_model():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "--query" in result.output


def test_missing_arguments_exit_nonzero_without_extra_error():
    result = runner.invoke(app, [])

    assert result.exit_code == 1
    assert "请提供 --query 和 --document" in result.output
    assert "Error: 1" not in result.output


def test_batch_missing_fields_exit_nonzero_without_extra_error(tmp_path):
    path = tmp_path / "batch.json"
    path.write_text(json.dumps({"query": "What is Python?"}), encoding="utf-8")

    result = runner.invoke(app, ["--batch", str(path)])

    assert result.exit_code == 1
    assert "JSON 文件必须包含 'query' 和 'documents' 字段" in result.output
    assert "Error: 1" not in result.output


def test_batch_success(tmp_path, monkeypatch):
    monkeypatch.setattr(cli_module, "RelevanceScorer", FakeScorer)
    path = tmp_path / "batch.json"
    path.write_text(
        json.dumps(
            {
                "query": "What is Python?",
                "documents": ["Python is a language", "The weather is nice"],
            }
        ),
        encoding="utf-8",
    )

    result = runner.invoke(app, ["--batch", str(path), "--threshold", "0.5"])

    assert result.exit_code == 0
    assert "1/2 documents accepted" in result.output
