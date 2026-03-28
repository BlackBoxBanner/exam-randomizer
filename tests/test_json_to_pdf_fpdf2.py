from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from json_to_pdf_fpdf2 import main

# This CLI is optional in minimal environments; skip if deps are absent.
pytest.importorskip("fpdf")
pytest.importorskip("PIL")


ONE_BY_ONE_PNG_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO5+"
    "OeEAAAAASUVORK5CYII="
)


def test_json_to_pdf_writes_variant_files(tmp_path: Path) -> None:
    payload = {
        "name": "Biology Midterm",
        "variants": [
            {
                "name": "Biology Midterm - Variant 1",
                "questions": [
                    {
                        "id": "q1",
                        "question": "ข้อใดถูกต้อง? What is 2+2?",
                        "images": [ONE_BY_ONE_PNG_BASE64],
                        "choices": [
                            {
                                "choice": "4 (ถูกต้อง)",
                                "correct": True,
                                "images": [ONE_BY_ONE_PNG_BASE64],
                            },
                            {"choice": "5", "correct": False, "images": []},
                        ],
                    }
                ],
            }
        ],
    }

    input_path = tmp_path / "variants.json"
    input_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    font_dir = Path(__file__).resolve().parents[1] / "font"

    cwd = Path.cwd()
    try:
        os.chdir(tmp_path)
        exit_code = main(["--input", str(input_path), "--font-dir", str(font_dir)])
        assert exit_code == 0

        pdf_path = tmp_path / "output" / "pdf" / "Biology_Midterm" / "py_variant_1.pdf"
        assert pdf_path.exists()
        assert pdf_path.stat().st_size > 100

        with pdf_path.open("rb") as f:
            assert f.read(4) == b"%PDF"
    finally:
        os.chdir(cwd)


def test_json_to_pdf_reads_settings_file(tmp_path: Path) -> None:
    payload = {
        "name": "Physics Midterm",
        "variants": [
            {
                "name": "Physics Midterm - Variant 1",
                "questions": [
                    {
                        "id": "q1",
                        "question": "Which statement is correct?",
                        "images": [ONE_BY_ONE_PNG_BASE64],
                        "choices": [
                            {"choice": "Choice A", "correct": True, "images": []},
                            {"choice": "Choice B", "correct": False, "images": []},
                            {"choice": "Choice C", "correct": False, "images": []},
                            {"choice": "Choice D", "correct": False, "images": []},
                        ],
                    }
                ],
            }
        ],
    }

    input_path = tmp_path / "variants.json"
    input_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    font_dir = Path(__file__).resolve().parents[1] / "font"
    settings_path = tmp_path / "pdf_render_settings.json"
    settings_path.write_text(
        json.dumps(
            {
                "image_max_width_mm": 80.0,
                "image_max_height_mm": 40.0,
                "options_layout": "two_col",
                "font_dir": str(font_dir),
            }
        ),
        encoding="utf-8",
    )

    cwd = Path.cwd()
    try:
        os.chdir(tmp_path)
        exit_code = main(["--input", str(input_path), "--settings-file", str(settings_path)])
        assert exit_code == 0

        pdf_path = tmp_path / "output" / "pdf" / "Physics_Midterm" / "py_variant_1.pdf"
        assert pdf_path.exists()
        assert pdf_path.stat().st_size > 100

        with pdf_path.open("rb") as f:
            assert f.read(4) == b"%PDF"
    finally:
        os.chdir(cwd)

