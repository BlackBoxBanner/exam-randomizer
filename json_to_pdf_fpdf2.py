from __future__ import annotations

import argparse
import json
import sys
from dataclasses import fields
from pathlib import Path

from src.pdf_writer_fpdf2 import PdfRenderOptions, output_dir_for_exam_pdf, write_variant_pdf


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert generated exam variants JSON to PDF files using fpdf2."
    )
    parser.add_argument(
        "--settings-file",
        default="pdf_render_settings.json",
        help="Path to JSON settings file (default: pdf_render_settings.json).",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to generated variants JSON file (for example: output/exam_variants/Biology_Midterm_variants.json).",
    )
    parser.add_argument(
        "--output-dir",
        default="output",
        help="Base output directory; PDFs go under <dir>/pdf/<exam_name>/ (default: output).",
    )
    parser.add_argument(
        "--image-max-width-mm",
        type=float,
        default=None,
        help="Max image width in mm (default: 160).",
    )
    parser.add_argument(
        "--image-max-height-mm",
        type=float,
        default=None,
        help="Max image height in mm (default: 90).",
    )
    parser.add_argument(
        "--options-layout",
        choices=("single_col", "two_col"),
        default=None,
        help="Choice layout mode in question body (single_col|two_col).",
    )
    parser.add_argument(
        "--font-dir",
        default=None,
        help="Directory containing THSarabun .ttf files (default: font).",
    )
    return parser


def _defaults_dict() -> dict:
    return {f.name: f.default for f in fields(PdfRenderOptions) if f.name != "font_dir"}


def _load_settings(path: Path) -> tuple[dict, str | None]:
    if not path.exists():
        return {}, None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {}, f"Error: Invalid JSON in settings file {path}: {exc}"
    if not isinstance(payload, dict):
        return {}, f"Error: Settings file {path} must be a JSON object."

    allowed = set(_defaults_dict().keys()) | {"font_dir"}
    unknown = sorted(k for k in payload.keys() if k not in allowed)
    if unknown:
        return {}, f"Error: Unknown setting key(s): {', '.join(unknown)}"

    out: dict = {}
    if "image_max_width_mm" in payload:
        try:
            out["image_max_width_mm"] = float(payload["image_max_width_mm"])
        except (TypeError, ValueError):
            return {}, "Error: settings.image_max_width_mm must be a number."
    if "image_max_height_mm" in payload:
        try:
            out["image_max_height_mm"] = float(payload["image_max_height_mm"])
        except (TypeError, ValueError):
            return {}, "Error: settings.image_max_height_mm must be a number."
    if "question_image_max_width_mm" in payload:
        try:
            out["question_image_max_width_mm"] = float(payload["question_image_max_width_mm"])
        except (TypeError, ValueError):
            return {}, "Error: settings.question_image_max_width_mm must be a number."
    if "question_image_max_height_mm" in payload:
        try:
            out["question_image_max_height_mm"] = float(payload["question_image_max_height_mm"])
        except (TypeError, ValueError):
            return {}, "Error: settings.question_image_max_height_mm must be a number."
    if "option_image_max_width_mm" in payload:
        try:
            out["option_image_max_width_mm"] = float(payload["option_image_max_width_mm"])
        except (TypeError, ValueError):
            return {}, "Error: settings.option_image_max_width_mm must be a number."
    if "option_image_max_height_mm" in payload:
        try:
            out["option_image_max_height_mm"] = float(payload["option_image_max_height_mm"])
        except (TypeError, ValueError):
            return {}, "Error: settings.option_image_max_height_mm must be a number."
    if "options_layout" in payload:
        value = payload["options_layout"]
        if value not in ("single_col", "two_col"):
            return {}, "Error: settings.options_layout must be 'single_col' or 'two_col'."
        out["options_layout"] = value
    if "font_dir" in payload:
        if not isinstance(payload["font_dir"], str) or not payload["font_dir"].strip():
            return {}, "Error: settings.font_dir must be a non-empty string."
        out["font_dir"] = payload["font_dir"]

    if out.get("image_max_width_mm", 1.0) <= 0:
        return {}, "Error: image_max_width_mm must be > 0."
    if out.get("image_max_height_mm", 1.0) <= 0:
        return {}, "Error: image_max_height_mm must be > 0."
    if out.get("question_image_max_width_mm", 1.0) <= 0:
        return {}, "Error: question_image_max_width_mm must be > 0."
    if out.get("question_image_max_height_mm", 1.0) <= 0:
        return {}, "Error: question_image_max_height_mm must be > 0."
    if out.get("option_image_max_width_mm", 1.0) <= 0:
        return {}, "Error: option_image_max_width_mm must be > 0."
    if out.get("option_image_max_height_mm", 1.0) <= 0:
        return {}, "Error: option_image_max_height_mm must be > 0."
    return out, None


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: Input file not found: {input_path}", file=sys.stderr)
        return 1

    try:
        payload = json.loads(input_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"Error: Invalid JSON in {input_path}: {exc}", file=sys.stderr)
        return 1

    exam_name = str(payload.get("name", "")).strip()
    variants = payload.get("variants")

    if not exam_name:
        print("Error: Missing or empty 'name' in variants JSON.", file=sys.stderr)
        return 1
    if not isinstance(variants, list) or not variants:
        print("Error: Missing or empty 'variants' array in variants JSON.", file=sys.stderr)
        return 1

    settings_path = Path(args.settings_file)
    settings, settings_error = _load_settings(settings_path)
    if settings_error:
        print(settings_error, file=sys.stderr)
        return 1

    default_values = _defaults_dict()
    image_max_width_mm = (
        float(args.image_max_width_mm)
        if args.image_max_width_mm is not None
        else float(settings.get("image_max_width_mm", default_values["image_max_width_mm"]))
    )
    image_max_height_mm = (
        float(args.image_max_height_mm)
        if args.image_max_height_mm is not None
        else float(settings.get("image_max_height_mm", default_values["image_max_height_mm"]))
    )
    options_layout = (
        str(args.options_layout)
        if args.options_layout is not None
        else str(settings.get("options_layout", default_values["options_layout"]))
    )
    question_image_max_width_mm = float(
        settings.get("question_image_max_width_mm", image_max_width_mm)
    )
    question_image_max_height_mm = float(
        settings.get("question_image_max_height_mm", image_max_height_mm)
    )
    option_image_max_width_mm = float(
        settings.get("option_image_max_width_mm", image_max_width_mm)
    )
    option_image_max_height_mm = float(
        settings.get("option_image_max_height_mm", image_max_height_mm)
    )
    if options_layout not in ("single_col", "two_col"):
        print("Error: options_layout must be 'single_col' or 'two_col'.", file=sys.stderr)
        return 1
    if image_max_width_mm <= 0 or image_max_height_mm <= 0:
        print("Error: image_max_width_mm and image_max_height_mm must be > 0.", file=sys.stderr)
        return 1
    if (
        question_image_max_width_mm <= 0
        or question_image_max_height_mm <= 0
        or option_image_max_width_mm <= 0
        or option_image_max_height_mm <= 0
    ):
        print("Error: question/option image max sizes must be > 0.", file=sys.stderr)
        return 1

    font_dir_value = args.font_dir or settings.get("font_dir") or "font"
    font_dir = Path(font_dir_value)
    opts = PdfRenderOptions(
        font_dir=font_dir,
        image_max_width_mm=image_max_width_mm,
        image_max_height_mm=image_max_height_mm,
        question_image_max_width_mm=question_image_max_width_mm,
        question_image_max_height_mm=question_image_max_height_mm,
        option_image_max_width_mm=option_image_max_width_mm,
        option_image_max_height_mm=option_image_max_height_mm,
        options_layout=options_layout,
    )

    exam_output_dir = output_dir_for_exam_pdf(exam_name, base_output_dir=args.output_dir)
    exam_output_dir.mkdir(parents=True, exist_ok=True)

    written_files: list[Path] = []
    for idx, variant in enumerate(variants, start=1):
        variant_name = str(variant.get("name", f"{exam_name} - Variant {idx}"))
        questions = variant.get("questions", [])
        if not isinstance(questions, list):
            print(
                f"Error: Variant {idx} has invalid 'questions' value (expected list).",
                file=sys.stderr,
            )
            return 1

        pdf_path = exam_output_dir / f"py_variant_{idx}.pdf"
        write_variant_pdf(
            exam_name=exam_name,
            variant_name=variant_name,
            questions=questions,
            output_path=pdf_path,
            opts=opts,
        )
        written_files.append(pdf_path)

    print(f"Wrote {len(written_files)} PDF files to: {exam_output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

