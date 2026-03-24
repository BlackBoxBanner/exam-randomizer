from __future__ import annotations

import sys

from src.cli import parse_args
from src.generator import generate_variants
from src.loader import load_exam_set
from src.validator import ValidationError
from src.writer import write_variants


def main(argv: list[str] | None = None) -> int:
    try:
        args = parse_args(argv)
        exam_set = load_exam_set(args.set_path)
        output = generate_variants(
            exam_set=exam_set,
            source_set_path=args.set_path,
            question_per_variant=args.question,
            variant_count=args.variant,
        )
        out_path = write_variants(output, output_dir=args.output_dir)
    except (ValidationError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Generated {output.variant_count} variants at: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
