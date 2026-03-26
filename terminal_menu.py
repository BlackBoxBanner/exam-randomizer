from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table


ROOT = Path(__file__).resolve().parent
CONSOLE = Console()

OUTPUT_ROOT = "output"
EXAM_VARIANTS_DIR = f"{OUTPUT_ROOT}/exam_variants"
LATEX_DIR = f"{OUTPUT_ROOT}/latex"
PDF_DIR = f"{OUTPUT_ROOT}/pdf"


def _read_text(prompt: str, default: str | None = None) -> str:
    if default is None:
        value = Prompt.ask(prompt)
    else:
        value = Prompt.ask(prompt, default=default)
    return value.strip()


def _normalize_path_for_cli(selected_path: str) -> str:
    try:
        path = Path(selected_path).resolve()
        return str(path.relative_to(ROOT))
    except ValueError:
        return selected_path


def _path_matches_extensions(path: Path, allowed_extensions: set[str] | None) -> bool:
    if allowed_extensions is None:
        return True
    return path.suffix.lower() in allowed_extensions


def _resolve_initial_dir(default: str) -> Path:
    """
    Map a default path string to the directory where browsing should start.
    If default looks like a file (e.g. *.json), use its parent so we open that folder
    even when the file does not exist yet.
    """
    p = (ROOT / default).resolve()
    if p.suffix.lower() in {".json", ".tex"}:
        return p.parent
    if p.is_file():
        return p.parent
    return p


def _ensure_dir(path: Path) -> None:
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass


def _get_question_count_from_set(set_path: str) -> int | None:
    path = Path(set_path)
    if not path.is_absolute():
        path = ROOT / path

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None

    questions = data.get("questions")
    if not isinstance(questions, list):
        return None
    return len(questions)


def _pick_path(prompt: str, default: str, path_kind: str, allowed_extensions: set[str] | None = None) -> str:
    current_dir = _resolve_initial_dir(default)
    _ensure_dir(current_dir)
    if not current_dir.is_dir():
        current_dir = ROOT

    while True:
        try:
            entries = sorted(current_dir.iterdir(), key=lambda item: (item.is_file(), item.name.lower()))
        except OSError:
            entries = []
        CONSOLE.print(Panel.fit(f"[bold]{prompt}[/bold]\nCurrent: [cyan]{current_dir}[/cyan]", border_style="green"))

        options: list[tuple[str, Path | None, str]] = []
        parent = current_dir.parent
        options.append(("..", parent if current_dir != parent else current_dir, "parent"))
        if path_kind in {"dir", "file_or_dir"}:
            options.append((".", current_dir, "select_dir"))

        for entry in entries:
            if entry.is_dir():
                options.append((entry.name + "/", entry, "dir"))
            elif path_kind in {"file", "file_or_dir"} and _path_matches_extensions(entry, allowed_extensions):
                options.append((entry.name, entry, "file"))

        if path_kind == "file" and not any(opt[2] == "file" for opt in options):
            CONSOLE.print("[dim]No matching files in this folder. Go to .. or enter path manually.[/dim]")

        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("#", style="bold cyan", no_wrap=True)
        table.add_column("Entry", style="white")
        table.add_column("Type", style="dim")
        for idx, (label, _, entry_type) in enumerate(options, start=1):
            table.add_row(str(idx), label, entry_type)
        CONSOLE.print(table)

        manual_index = str(len(options) + 1)
        CONSOLE.print(f"{manual_index}) Enter path manually")
        choice = Prompt.ask("Choose entry", default="1")

        if choice == manual_index:
            return _read_text("Enter path", default)

        if not choice.isdigit():
            CONSOLE.print("[yellow]Please enter a number.[/yellow]\n")
            continue

        selected_index = int(choice) - 1
        if selected_index < 0 or selected_index >= len(options):
            CONSOLE.print("[yellow]Invalid selection.[/yellow]\n")
            continue

        _, selected_path, selected_type = options[selected_index]
        if selected_path is None:
            CONSOLE.print("[yellow]Invalid selection.[/yellow]\n")
            continue

        if selected_type in {"parent", "dir"}:
            current_dir = selected_path
            CONSOLE.print()
            continue
        if selected_type == "select_dir":
            return _normalize_path_for_cli(str(selected_path))
        if selected_type == "file":
            return _normalize_path_for_cli(str(selected_path))


def _run_command(args: list[str]) -> None:
    command = " ".join(args)
    CONSOLE.print(Panel.fit(f"[bold cyan]$ {command}[/bold cyan]", title="Running command"))
    result = subprocess.run(args, cwd=ROOT, check=False)
    if result.returncode == 0:
        CONSOLE.print(f"[bold green]Command completed successfully (exit code {result.returncode}).[/bold green]\n")
    else:
        CONSOLE.print(f"[bold red]Command failed (exit code {result.returncode}).[/bold red]\n")


def _run_exam_generator() -> None:
    set_path = _pick_path(
        "Select exam JSON file",
        "data/ivao_tower_control_management_en.json",
        "file",
        allowed_extensions={".json"},
    )
    max_questions = _get_question_count_from_set(set_path)
    question_prompt = "Questions per variant"
    if max_questions is not None:
        question_prompt = f"Questions per variant (max {max_questions})"
    question_count = _read_text(question_prompt, "20")
    variant_count = _read_text("Number of variants", "3")
    _run_command(
        [
            sys.executable,
            "exam.py",
            "--set",
            set_path,
            "--question",
            question_count,
            "--variant",
            variant_count,
            "--output-dir",
            EXAM_VARIANTS_DIR,
        ]
    )


def _run_json_to_latex() -> None:
    input_path = _pick_path(
        "Select variants JSON file",
        f"{EXAM_VARIANTS_DIR}/ivao_tower_control_management_en_variants.json",
        "file",
        allowed_extensions={".json"},
    )
    _run_command(
        [
            sys.executable,
            "json_to_latex.py",
            "--input",
            input_path,
            "--output-dir",
            OUTPUT_ROOT,
        ]
    )


def _run_compile_latex() -> None:
    input_path = _pick_path(
        "Select TeX file or folder",
        LATEX_DIR,
        "file_or_dir",
        allowed_extensions={".tex"},
    )
    compiler = _read_text("Compiler", "xelatex")
    _run_command(
        [
            sys.executable,
            "compile_latex_pylatex.py",
            "--input",
            input_path,
            "--compiler",
            compiler,
            "--tex-root",
            LATEX_DIR,
            "--pdf-dir",
            PDF_DIR,
        ]
    )


def _run_json_to_pdf_fpdf2() -> None:
    input_path = _pick_path(
        "Select variants JSON file",
        f"{EXAM_VARIANTS_DIR}/ivao_tower_control_management_en_variants.json",
        "file",
        allowed_extensions={".json"},
    )
    _run_command(
        [
            sys.executable,
            "json_to_pdf_fpdf2.py",
            "--input",
            input_path,
            "--output-dir",
            OUTPUT_ROOT,
        ]
    )


def _run_tests() -> None:
    _run_command([sys.executable, "-m", "pytest"])


def _render_menu(menu: dict[str, tuple[str, object]]) -> None:
    table = Table(show_header=True, header_style="bold magenta", expand=False)
    table.add_column("Option", style="bold cyan", no_wrap=True)
    table.add_column("Action", style="white")

    for key, (label, _) in menu.items():
        table.add_row(key, label)

    CONSOLE.print(Panel.fit(table, title="Exam Randomizer Menu", border_style="blue"))


def main() -> int:
    menu = {
        "1": ("Generate random exam variants", _run_exam_generator),
        "2": ("Convert variants JSON to LaTeX", _run_json_to_latex),
        "3": ("Compile LaTeX to PDF", _run_compile_latex),
        "4": ("Convert variants JSON to PDF (fpdf2)", _run_json_to_pdf_fpdf2),
        "5": ("Run test suite", _run_tests),
        "q": ("Quit", None),
    }

    while True:
        _render_menu(menu)
        choice = Prompt.ask(
            "Select an option",
            choices=list(menu.keys()),
            default="q",
            show_choices=True,
        ).strip().lower()
        CONSOLE.print()

        if choice == "q":
            return 0

        action = menu.get(choice)
        if not action:
            CONSOLE.print("[bold yellow]Invalid option.[/bold yellow]\n")
            continue

        _, handler = action
        if handler:
            handler()


if __name__ == "__main__":
    raise SystemExit(main())
