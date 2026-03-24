from __future__ import annotations


class ValidationError(ValueError):
    """Raised when exam set data is invalid."""


def _require_non_empty_string(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"'{field_name}' is required and must be a non-empty string.")
    return value


def _validate_images(value: object, field_name: str) -> None:
    if value is None:
        return
    if not isinstance(value, list):
        raise ValidationError(f"'{field_name}' must be a list of non-empty strings.")
    for idx, image in enumerate(value):
        if not isinstance(image, str) or not image.strip():
            raise ValidationError(
                f"'{field_name}[{idx}]' must be a non-empty string."
            )


def validate_exam_data(data: object) -> None:
    if not isinstance(data, dict):
        raise ValidationError("Exam set must be a JSON object.")

    _require_non_empty_string(data.get("name"), "name")

    questions = data.get("questions")
    if not isinstance(questions, list) or not questions:
        raise ValidationError("'questions' is required and must be a non-empty list.")

    seen_ids: set[str] = set()
    for idx, question in enumerate(questions):
        if not isinstance(question, dict):
            raise ValidationError(f"Question at index {idx} must be an object.")

        question_id = _require_non_empty_string(question.get("id"), f"questions[{idx}].id")
        if question_id in seen_ids:
            raise ValidationError(f"Duplicate question id '{question_id}' found.")
        seen_ids.add(question_id)

        _require_non_empty_string(question.get("question"), f"questions[{idx}].question")
        _validate_images(question.get("images"), f"questions[{idx}].images")

        choices = question.get("choices")
        if not isinstance(choices, list) or len(choices) < 2:
            raise ValidationError(f"Question '{question_id}' must have at least 2 choices.")

        correct_count = 0
        for choice_idx, choice in enumerate(choices):
            if not isinstance(choice, dict):
                raise ValidationError(
                    f"Choice at questions[{idx}].choices[{choice_idx}] must be an object."
                )

            _require_non_empty_string(
                choice.get("choice"),
                f"questions[{idx}].choices[{choice_idx}].choice",
            )
            _validate_images(
                choice.get("images"),
                f"questions[{idx}].choices[{choice_idx}].images",
            )
            if not isinstance(choice.get("correct"), bool):
                raise ValidationError(
                    f"'correct' at questions[{idx}].choices[{choice_idx}] must be boolean."
                )
            if choice["correct"]:
                correct_count += 1

        if correct_count != 1:
            raise ValidationError(
                f"Question '{question_id}' must have exactly 1 correct choice (got {correct_count})."
            )


def validate_requested_question_count(requested_question_count: int, available_question_count: int) -> None:
    if requested_question_count <= 0:
        raise ValidationError("'--question' must be greater than 0.")
    if requested_question_count > available_question_count:
        raise ValidationError(
            "Requested question count exceeds available questions "
            f"({requested_question_count} > {available_question_count})."
        )


def validate_variant_count(variant_count: int) -> None:
    if variant_count <= 0:
        raise ValidationError("'--variant' must be greater than 0.")
