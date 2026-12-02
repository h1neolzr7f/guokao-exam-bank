"""Integrity & CLI tests for guokao-exam-bank."""
from __future__ import annotations

import json
from pathlib import Path

from tools.build_quiz_app import build_web_data
from tools.guokao_cli import filter_questions, load_questions, main, validate_bank


def test_bank_integrity_and_stats(capsys) -> None:
    rows = load_questions()
    assert len(rows) >= 1000
    rep = validate_bank(rows)
    assert rep["ok"] is True
    assert rep["duplicate_qids"] == 0
    assert rep["missing_stem"] == 0

    assert main(["stats"]) == 0
    stats = json.loads(capsys.readouterr().out)
    assert stats["total_unique_questions"] == len(rows)
    assert len(stats["by_module"]) >= 5


def test_search_and_quiz_export(tmp_path: Path, capsys) -> None:
    rows = load_questions()
    hits = filter_questions(rows, module="资料分析", year="2026")
    assert len(hits) > 0

    out_md = tmp_path / "quiz.md"
    assert main(["quiz", "--module", "判断推理", "-n", "5", "--seed", "7", "-o", str(out_md)]) == 0
    txt = out_md.read_text("utf-8")
    assert "## 第 5 题" in txt and "## 参考答案" in txt


def test_build_web_quiz_app(tmp_path: Path) -> None:
    out_js = tmp_path / "data.js"
    info = build_web_data(out_path=out_js)
    assert info["count"] >= 1000
    assert info["modules"] >= 5
    content = out_js.read_text("utf-8")
    assert content.startswith("window.GUOKAO_BANK = ")
    html = (Path(__file__).resolve().parent.parent / "web" / "index.html").read_text("utf-8")
    assert "window.GUOKAO_BANK" in html and "exportWrongBtn" in html
