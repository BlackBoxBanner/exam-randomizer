from __future__ import annotations

import random
from pathlib import Path

from src.models import ExamSet, ExamVariant, VariantOutput
from src.validator import validate_requested_question_count, validate_variant_count


def generate_variants(
    exam_set: ExamSet,
    source_set_path: str,
    question_per_variant: int,
    variant_count: int,
) -> VariantOutput:
    validate_requested_question_count(question_per_variant, len(exam_set.questions))
    validate_variant_count(variant_count)

    variants: list[ExamVariant] = []
    for index in range(1, variant_count + 1):
        questions = random.sample(exam_set.questions, question_per_variant)
        variants.append(ExamVariant(name=f"{exam_set.name} - Variant {index}", questions=questions))

    return VariantOutput(
        name=exam_set.name,
        source_set=Path(source_set_path).name,
        variant_count=variant_count,
        question_per_variant=question_per_variant,
        variants=variants,
    )
