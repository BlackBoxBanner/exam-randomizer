from __future__ import annotations

import argparse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate random exam variants from a question bank JSON file."
    )
    parser.add_argument(
        "--set",
        dest="set_path",
        required=True,
        help="Path to source exam JSON file.",
    )
    parser.add_argument(
        "--question",
        type=int,
        required=True,
        help="Number of questions per variant.",
    )
    parser.add_argument(
        "--variant",
        type=int,
        required=True,
        help="Number of variants to generate.",
    )
    parser.add_argument(
        "--output-dir",
        dest="output_dir",
        default="output/exam_variants",
        help="Directory for generated variants JSON (default: output/exam_variants).",
    )
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    return build_parser().parse_args(argv)
