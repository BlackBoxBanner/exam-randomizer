from __future__ import annotations

import pytest

from src.generator import generate_variants
from src.models import Choice, ExamSet, Question
from src.validator import ValidationError


def make_exam_set(question_count: int = 10) -> ExamSet:
    questions = []
    for idx in range(question_count):
        questions.append(
            Question(
                id=f"q{idx}",
                question=f"Question {idx}",
                choices=[
                    Choice(choice="A", correct=True),
                    Choice(choice="B", correct=False),
                ],
            )
        )
    return ExamSet(name="Generator Exam", questions=questions)


def test_generate_variants_has_expected_metadata_and_counts() -> None:
    exam_set = make_exam_set(10)
    output = generate_variants(
        exam_set=exam_set,
        source_set_path="data/sample_exam.json",
        question_per_variant=4,
        variant_count=3,
    )

    assert output.name == "Generator Exam"
    assert output.source_set == "sample_exam.json"
    assert output.variant_count == 3
    assert output.question_per_variant == 4
    assert len(output.variants) == 3


def test_generate_variants_has_no_duplicate_questions_within_variant() -> None:
    exam_set = make_exam_set(12)
    output = generate_variants(
        exam_set=exam_set,
        source_set_path="sample_exam.json",
        question_per_variant=6,
        variant_count=5,
    )

    for variant in output.variants:
        ids = [question.id for question in variant.questions]
        assert len(ids) == len(set(ids))


def test_generate_variants_rejects_question_count_above_available() -> None:
    exam_set = make_exam_set(5)
    with pytest.raises(ValidationError):
        generate_variants(
            exam_set=exam_set,
            source_set_path="sample_exam.json",
            question_per_variant=6,
            variant_count=1,
        )
