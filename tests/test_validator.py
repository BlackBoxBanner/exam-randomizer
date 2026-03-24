from __future__ import annotations

import pytest

from src.validator import ValidationError, validate_exam_data


def valid_exam_data() -> dict:
    return {
        "name": "Sample Exam",
        "questions": [
            {
                "id": "q1",
                "question": "What is 2+2?",
                "choices": [
                    {"choice": "4", "correct": True},
                    {"choice": "5", "correct": False},
                ],
            }
        ],
    }


def test_validate_exam_data_passes_for_valid_input() -> None:
    validate_exam_data(valid_exam_data())


def test_validate_exam_data_accepts_question_and_choice_images() -> None:
    data = valid_exam_data()
    data["questions"][0]["images"] = ["aGVsbG8="]
    data["questions"][0]["choices"][0]["images"] = ["d29ybGQ="]
    validate_exam_data(data)


@pytest.mark.parametrize(
    "images_value",
    [
        "not-a-list",
        [""],
        [123],
    ],
)
def test_validate_exam_data_rejects_invalid_question_images(images_value: object) -> None:
    data = valid_exam_data()
    data["questions"][0]["images"] = images_value
    with pytest.raises(ValidationError):
        validate_exam_data(data)


@pytest.mark.parametrize(
    "images_value",
    [
        "not-a-list",
        [""],
        [False],
    ],
)
def test_validate_exam_data_rejects_invalid_choice_images(images_value: object) -> None:
    data = valid_exam_data()
    data["questions"][0]["choices"][0]["images"] = images_value
    with pytest.raises(ValidationError):
        validate_exam_data(data)


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", ""),
        ("name", None),
        ("name", 123),
    ],
)
def test_validate_exam_data_rejects_invalid_name(field: str, value: object) -> None:
    data = valid_exam_data()
    data[field] = value
    with pytest.raises(ValidationError):
        validate_exam_data(data)


def test_validate_exam_data_rejects_empty_questions() -> None:
    data = valid_exam_data()
    data["questions"] = []
    with pytest.raises(ValidationError):
        validate_exam_data(data)


def test_validate_exam_data_rejects_duplicate_question_id() -> None:
    data = valid_exam_data()
    data["questions"].append(
        {
            "id": "q1",
            "question": "Duplicate id?",
            "choices": [
                {"choice": "Yes", "correct": True},
                {"choice": "No", "correct": False},
            ],
        }
    )
    with pytest.raises(ValidationError):
        validate_exam_data(data)


def test_validate_exam_data_rejects_less_than_two_choices() -> None:
    data = valid_exam_data()
    data["questions"][0]["choices"] = [{"choice": "4", "correct": True}]
    with pytest.raises(ValidationError):
        validate_exam_data(data)


def test_validate_exam_data_rejects_non_boolean_correct() -> None:
    data = valid_exam_data()
    data["questions"][0]["choices"][0]["correct"] = "yes"
    with pytest.raises(ValidationError):
        validate_exam_data(data)


@pytest.mark.parametrize(
    "choices",
    [
        [{"choice": "A", "correct": False}, {"choice": "B", "correct": False}],
        [{"choice": "A", "correct": True}, {"choice": "B", "correct": True}],
    ],
)
def test_validate_exam_data_requires_exactly_one_correct_answer(choices: list[dict]) -> None:
    data = valid_exam_data()
    data["questions"][0]["choices"] = choices
    with pytest.raises(ValidationError):
        validate_exam_data(data)
