from __future__ import annotations

import json
from pathlib import Path

from src.models import VariantOutput


def _safe_file_component(value: str) -> str:
    return "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in value.strip()).strip("_")


def output_path_for_exam(exam_name: str, output_dir: str = "output") -> Path:
    safe_exam_name = _safe_file_component(exam_name) or "exam"
    return Path(output_dir) / f"{safe_exam_name}_variants.json"


def write_variants(output: VariantOutput, output_dir: str = "output") -> Path:
    out_path = output_path_for_exam(output.name, output_dir=output_dir)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with out_path.open("w", encoding="utf-8") as file:
        json.dump(output.to_dict(), file, indent=2, ensure_ascii=False)
        file.write("\n")

    return out_path
