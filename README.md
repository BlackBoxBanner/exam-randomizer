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
- convert variants JSON directly to PDF (fpdf2)
- run tests

## Convert variants JSON directly to PDF (fpdf2)

Generate PDFs directly from variants JSON:

```bash
.venv/bin/python json_to_pdf_fpdf2.py --input output/exam_variants/Biology_Midterm_variants.json --output-dir output
```

You can control PDF rendering via a JSON settings file (default: `pdf_render_settings.json` in repo root):

```json
{
  "image_max_width_mm": 130.0,
  "image_max_height_mm": 75.0,
  "question_image_max_width_mm": 130.0,
  "question_image_max_height_mm": 75.0,
  "option_image_max_width_mm": 70.0,
  "option_image_max_height_mm": 40.0,
  "options_layout": "single_col",
  "font_dir": "font"
}
```

Image size keys:

- `image_max_width_mm`, `image_max_height_mm`: global fallback size.
- `question_image_max_width_mm`, `question_image_max_height_mm`: question-image max size.
- `option_image_max_width_mm`, `option_image_max_height_mm`: choice-image max size.

`options_layout` supports:

- `single_col`: choices render one item per line (default)
- `two_col`: choices render in two columns

Example using a custom settings path:

```bash
.venv/bin/python json_to_pdf_fpdf2.py --input output/exam_variants/Biology_Midterm_variants.json --settings-file pdf_render_settings.json
```

Override settings via CLI (CLI values take precedence over settings file):

```bash
.venv/bin/python json_to_pdf_fpdf2.py --input output/exam_variants/Biology_Midterm_variants.json --options-layout two_col --image-max-width-mm 140 --image-max-height-mm 80
```

Generated files are written to:

- `output/pdf/<exam_name>/py_variant_1.pdf`
- `output/pdf/<exam_name>/py_variant_2.pdf`
- ...
