from __future__ import annotations

import json
import os
from pathlib import Path

from json_to_latex import main


def test_json_to_latex_writes_variant_files(tmp_path: Path) -> None:
    payload = {
        "name": "Biology Midterm",
        "variants": [
            {
                "name": "Biology Midterm - Variant 1",
                "questions": [
                    {
                        "id": "q1",
                        "question": "What is 2+2?",
                        "choices": [
                            {"choice": "4", "correct": True},
                            {"choice": "5", "correct": False},
                        ],
                    }
                ],
            },
            {
                "name": "Biology Midterm - Variant 2",
                "questions": [
                    {
                        "id": "q2",
                        "question": "Select DNA molecule",
                        "choices": [
                            {"choice": "DNA", "correct": True},
                            {"choice": "ATP", "correct": False},
                        ],
                    }
                ],
            },
        ],
    }
    input_path = tmp_path / "variants.json"
    input_path.write_text(json.dumps(payload), encoding="utf-8")

    cwd = Path.cwd()
    try:
        os.chdir(tmp_path)
        exit_code = main(["--input", str(input_path)])
        assert exit_code == 0

        variant_1 = tmp_path / "output" / "latex" / "Biology_Midterm" / "variant_1.tex"
        variant_2 = tmp_path / "output" / "latex" / "Biology_Midterm" / "variant_2.tex"
        assert variant_1.exists()
        assert variant_2.exists()

        tex_1 = variant_1.read_text(encoding="utf-8")
        assert r"\section*{Biology Midterm}" in tex_1
        assert r"\subsection*{Biology Midterm - Variant 1}" in tex_1
        assert r"\item What is 2+2?" in tex_1
        assert r"\item A" in tex_1
    finally:
        os.chdir(cwd)


def test_json_to_latex_fails_for_missing_name(tmp_path: Path) -> None:
    input_path = tmp_path / "variants.json"
    input_path.write_text(json.dumps({"variants": []}), encoding="utf-8")

    exit_code = main(["--input", str(input_path)])
    assert exit_code == 1
