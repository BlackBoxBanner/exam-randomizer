from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from exam import main
from src.cli import parse_args


def test_parse_args_success() -> None:
    args = parse_args(["--set", "data/sample_exam.json", "--question", "2", "--variant", "3"])
    assert args.set_path == "data/sample_exam.json"
    assert args.question == 2
    assert args.variant == 3


def test_parse_args_missing_required_arguments() -> None:
    with pytest.raises(SystemExit):
        parse_args([])


def test_cli_end_to_end_writes_output(tmp_path: Path) -> None:
    sample_data = {
        "name": "CLI Exam",
        "questions": [
            {
                "id": "q1",
                "question": "Q1?",
                "images": ["cTEtaW1hZ2U="],
                "choices": [
                    {"choice": "A", "correct": True, "images": ["Y2hvaWNlLUE="]},
                    {"choice": "B", "correct": False},
                ],
            },
            {
                "id": "q2",
                "question": "Q2?",
                "choices": [
                    {"choice": "A", "correct": True},
                    {"choice": "B", "correct": False},
                ],
            },
            {
                "id": "q3",
                "question": "Q3?",
                "choices": [
                    {"choice": "A", "correct": True},
                    {"choice": "B", "correct": False},
                ],
            },
        ],
    }
    input_path = tmp_path / "sample.json"
    input_path.write_text(json.dumps(sample_data), encoding="utf-8")

    cwd = Path.cwd()
    try:
        # Run in temp directory to isolate output/ for this test.
        os.chdir(tmp_path)
        exit_code = main(["--set", str(input_path), "--question", "2", "--variant", "2"])
        assert exit_code == 0

        output_file = tmp_path / "output" / "exam_variants" / "CLI_Exam_variants.json"
        assert output_file.exists()

        payload = json.loads(output_file.read_text(encoding="utf-8"))
        assert payload["name"] == "CLI Exam"
        assert payload["variant_count"] == 2
        assert payload["question_per_variant"] == 2
        assert len(payload["variants"]) == 2
        first_question = payload["variants"][0]["questions"][0]
        assert "images" in first_question
        assert isinstance(first_question["images"], list)
        assert "images" in first_question["choices"][0]
        assert isinstance(first_question["choices"][0]["images"], list)
    finally:
        os.chdir(cwd)


def test_cli_returns_nonzero_for_invalid_input(tmp_path: Path) -> None:
    input_path = tmp_path / "invalid.json"
    input_path.write_text('{"name": "", "questions": []}', encoding="utf-8")

    exit_code = main(["--set", str(input_path), "--question", "1", "--variant", "1"])
    assert exit_code == 1
