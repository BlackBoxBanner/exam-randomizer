from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class Choice:
    choice: str
    correct: bool
    images: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Question:
    id: str
    question: str
    choices: list[Choice]
    images: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ExamSet:
    name: str
    questions: list[Question]


@dataclass(frozen=True)
class ExamVariant:
    name: str
    questions: list[Question]


@dataclass(frozen=True)
class VariantOutput:
    name: str
    source_set: str
    variant_count: int
    question_per_variant: int
    variants: list[ExamVariant]

    def to_dict(self) -> dict:
        return asdict(self)
