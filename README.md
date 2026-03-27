# Exam Variant Generator

CLI tool to validate an exam question bank JSON file and generate multiple random exam variants.

## Requirements

- Python 3.12

## Setup (venv)

Create a virtual environment, then install dependencies using the venv interpreter (not system `python3`):

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

Optional: `source .venv/bin/activate` and then run `python` as usual.

For all project commands below, use `.venv/bin/python` (or activate the venv first). Avoid using bare `python3` for scripts in this repo so dependencies resolve correctly.

## Usage

Exam sets live under `data/`. Generated artifacts use this layout:

| Role | Path |
|------|------|
| Exam set (input) | `data/<name>.json` |
| Variants JSON | `output/exam_variants/<exam_name>_variants.json` |
| LaTeX | `output/latex/<exam_name>/variant_*.tex` |
| PDF (from LaTeX compile) | `output/pdf/<exam_name>/variant_*.pdf` |
| PDF (direct via fpdf2) | `output/pdf/<exam_name>/py_variant_*.pdf` |

```bash
.venv/bin/python exam.py --set "data/ivao_tower_control_management_en.json" --question 3 --variant 2
```

Arguments:

- `--set`: Path to local exam set JSON file
- `--question`: Number of questions per variant
- `--variant`: Number of variants to generate
- `--output-dir`: Directory for variants JSON (default: `output/exam_variants`)

## Web exam editor (create/edit/load/export)

A browser-based editor is available at:

- `web/exam_editor.html`

This page is fully static (no backend required) and supports:

- Create a new exam set
- Add/remove questions and choices
- Mark exactly one correct answer per question
- Upload image files and convert them to base64 automatically
- Load an existing exam JSON file for editing
- Export the current exam set to JSON

### Open the editor

Open the file directly in your browser:

```bash
open web/exam_editor.html
```

### Workflow

1. Click **New Exam Set** (optional if starting from blank).
2. Set exam name and edit questions/choices.
3. Use the file input (top-right) to load an existing JSON file when needed.
4. Use **Validate** to check structure and required rules.
5. Use **Export JSON** to download a JSON file.

The exported JSON is compatible with this project format and intended to be consumed by `exam.py`.

## Input schema

```json
{
  "$schema": "./$schema.json",
  "name": "string",
  "questions": [
    {
      "id": "unique string",
      "question": "string",
      "images": ["base64-image-string"],
      "choices": [
        {
          "choice": "string",
          "correct": true,
          "images": ["base64-image-string"]
        }
      ]
    }
  ]
}
```

JSON Schema file:

- `data/$schema.json`

To get editor validation, keep this on top of your exam JSON files:

```json
{
  "$schema": "./$schema.json"
}
```

## Validation rules

- `name` is required and must be non-empty string
- `questions` is required and must be non-empty list
- question `id` must be unique
- each question must have non-empty `question` text
- question `images` is optional; if present must be a list of non-empty base64-like strings
- each question must have at least 2 choices
- each choice must include non-empty `choice` text and boolean `correct`
- choice `images` is optional; if present must be a list of non-empty base64-like strings
- each question must have exactly 1 correct answer
- requested question count must not exceed available question count

## Output

Generated file is written to:

- `output/exam_variants/<exam_name>_variants.json`

Output format:

```json
{
  "name": "<source exam set name>",
  "source_set": "<input filename>",
  "variant_count": 5,
  "question_per_variant": 20,
  "variants": [
    {
      "name": "<source exam set name> - Variant 1",
      "questions": []
    }
  ]
}
```

## Tests

Run:

```bash
.venv/bin/python -m pytest
```

## Terminal Menu (quick run)

Use the interactive terminal menu to run common scripts:

```bash
.venv/bin/python terminal_menu.py
```

Menu includes:

- generate random exam variants
- convert generated variants JSON to LaTeX
- compile LaTeX to PDF
- convert variants JSON directly to PDF (fpdf2)
- run tests

## Convert variants JSON to LaTeX

After generating variants JSON, convert each variant into a `.tex` file:

```bash
.venv/bin/python json_to_latex.py --input output/exam_variants/Biology_Midterm_variants.json
```

Default output root is `output` (no need to pick it in the menu). LaTeX is placed under `output/latex/<exam_name>/`.

```bash
.venv/bin/python json_to_latex.py --input output/exam_variants/Biology_Midterm_variants.json --output-dir output
```

Generated LaTeX files are written to:

- `output/latex/<exam_name>/variant_1.tex`
- `output/latex/<exam_name>/variant_2.tex`
- ...

### Thai/Unicode LaTeX note

The generated `.tex` files are configured for Unicode and Thai text via `fontspec` + `polyglossia`.
Thai text is set to use `font/THSarabun.ttf` (`THSarabun`).
Compile with XeLaTeX (or LuaLaTeX), not `pdflatex`.

Example:

```bash
xelatex output/latex/IVAO_Tower_Control_Management__TH/variant_1.tex
```

## Compile `.tex` to PDF with PyLaTeX

You can compile existing `.tex` files (single file or folder) with:

```bash
.venv/bin/python compile_latex_pylatex.py --input output/latex/IVAO_Tower_Control_Management__TH --tex-root output/latex --pdf-dir output/pdf
```

Single file:

```bash
.venv/bin/python compile_latex_pylatex.py --input output/latex/IVAO_Tower_Control_Management__TH/variant_1.tex --tex-root output/latex --pdf-dir output/pdf
```

When `--input` is under `--tex-root`, PDFs are written under `--pdf-dir` with the same relative path (for example `output/pdf/<exam_name>/variant_1.pdf`). If the `.tex` path is not under `--tex-root`, the PDF is written next to the `.tex` file (previous behavior).

Notes:

- default compiler is `xelatex` (recommended for Thai)
- defaults: `--tex-root output/latex`, `--pdf-dir output/pdf`

## Convert variants JSON directly to PDF (fpdf2)

If you want PDFs without generating `.tex` files first:

```bash
.venv/bin/python json_to_pdf_fpdf2.py --input output/exam_variants/Biology_Midterm_variants.json --output-dir output
```

Generated files are written to:

- `output/pdf/<exam_name>/py_variant_1.pdf`
- `output/pdf/<exam_name>/py_variant_2.pdf`
- ...
