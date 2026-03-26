from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.pdf_writer_fpdf2 import PdfRenderOptions, output_dir_for_exam_pdf, write_variant_pdf


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert generated exam variants JSON to PDF files using fpdf2."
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
        default=160.0,
        help="Max image width in mm (default: 160).",
    )
    parser.add_argument(
        "--image-max-height-mm",
        type=float,
        default=90.0,
        help="Max image height in mm (default: 90).",
    )
    parser.add_argument(
        "--font-dir",
        default="font",
        help="Directory containing THSarabun .ttf files (default: font).",
    )
    return parser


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

    font_dir = Path(args.font_dir)
    opts = PdfRenderOptions(
        font_dir=font_dir,
        image_max_width_mm=float(args.image_max_width_mm),
        image_max_height_mm=float(args.image_max_height_mm),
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

