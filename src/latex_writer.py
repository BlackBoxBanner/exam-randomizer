from __future__ import annotations

from pathlib import Path

from src.path_utils import safe_path_component

LATEX_SPECIAL_CHARS = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "$": r"\$",
    "&": r"\&",
    "#": r"\#",
    "%": r"\%",
    "_": r"\_",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}

THAI_FONT_DIR = (Path(__file__).resolve().parents[1] / "font").as_posix() + "/"


def escape_latex(text: str) -> str:
    return "".join(LATEX_SPECIAL_CHARS.get(ch, ch) for ch in text)


def _question_block(question: dict, index: int) -> tuple[str, str]:
    question_text = escape_latex(str(question.get("question", "")))
    choices = question.get("choices", [])

    lines = [rf"\item {question_text}", r"\begin{enumerate}[label=(\Alph*)]"]
    correct_choice_letter = "N/A"

    for choice_index, choice in enumerate(choices):
        choice_text = escape_latex(str(choice.get("choice", "")))
        lines.append(rf"  \item {choice_text}")
        if choice.get("correct") is True:
            correct_choice_letter = chr(ord("A") + choice_index)

    lines.append(r"\end{enumerate}")
    question_latex = "\n".join(lines)
    answer_latex = rf"\item {correct_choice_letter}"
    return question_latex, answer_latex


def variant_to_latex(exam_name: str, variant_name: str, questions: list[dict]) -> str:
    exam_name_escaped = escape_latex(exam_name)
    variant_name_escaped = escape_latex(variant_name)

    question_blocks: list[str] = []
    answer_blocks: list[str] = []
    for idx, question in enumerate(questions, start=1):
        question_latex, answer_latex = _question_block(question, idx)
        question_blocks.append(question_latex)
        answer_blocks.append(answer_latex)

    return "\n".join(
        [
            r"\documentclass[12pt]{article}",
            r"\usepackage[margin=1in]{geometry}",
            r"\usepackage{enumitem}",
            r"\usepackage{fontspec}",
            r"\usepackage{polyglossia}",
            r"\setmainlanguage{english}",
            r"\setotherlanguage{thai}",
            rf"\setmainfont{{THSarabun}}[Path={{{THAI_FONT_DIR}}},Extension=.ttf]",
            rf"\newfontfamily\thaifont{{THSarabun}}[Path={{{THAI_FONT_DIR}}},Extension=.ttf,Script=Thai]",
            r"\begin{document}",
            rf"\section*{{{exam_name_escaped}}}",
            rf"\subsection*{{{variant_name_escaped}}}",
            r"\begin{enumerate}",
            "\n".join(question_blocks),
            r"\end{enumerate}",
            r"\newpage",
            r"\section*{Answer Key}",
            r"\begin{enumerate}",
            "\n".join(answer_blocks),
            r"\end{enumerate}",
            r"\end{document}",
            "",
        ]
    )


def output_dir_for_exam(exam_name: str, base_output_dir: str = "output") -> Path:
    safe_exam_name = safe_path_component(exam_name, default="exam")
    return Path(base_output_dir) / "latex" / safe_exam_name
