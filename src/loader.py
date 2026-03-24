from __future__ import annotations

import json
from pathlib import Path

from src.models import Choice, ExamSet, Question
from src.validator import ValidationError, validate_exam_data


def load_exam_set(input_path: str) -> ExamSet:
    path = Path(input_path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    if not path.is_file():
        raise FileNotFoundError(f"Input path is not a file: {input_path}")

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid JSON in '{input_path}': {exc.msg}") from exc

    validate_exam_data(data)

    questions: list[Question] = []
    for q in data["questions"]:
        choices = [
            Choice(
                choice=c["choice"],
                correct=c["correct"],
                images=c.get("images", []),
            )
            for c in q["choices"]
        ]
        questions.append(
            Question(
                id=q["id"],
                question=q["question"],
                choices=choices,
                images=q.get("images", []),
            )
        )

    return ExamSet(name=data["name"], questions=questions)
