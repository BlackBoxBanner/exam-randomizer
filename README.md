# Exam Variant Generator

CLI tool to validate an exam question bank JSON file and generate multiple random exam variants.

## Requirements

- Python 3.12

## Setup (venv)

Create and activate a virtual environment, then install test dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install pytest
```

If you prefer not to activate the environment, run commands via `.venv/bin/python`.

## Usage

```bash
.venv/bin/python exam.py --set "data/sample_exam.json" --question 3 --variant 2
```

Arguments:

- `--set`: Path to local exam set JSON file
- `--question`: Number of questions per variant
- `--variant`: Number of variants to generate

## Input schema

```json
{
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

## Validation rules

- `name` is required and must be non-empty string
- `questions` is required and must be non-empty list
- question `id` must be unique
- each question must have non-empty `question` text
- question `images` is optional; if present must be a list of non-empty strings
- each question must have at least 2 choices
- each choice must include non-empty `choice` text and boolean `correct`
- choice `images` is optional; if present must be a list of non-empty strings
- each question must have exactly 1 correct answer
- requested question count must not exceed available question count

## Output

Generated file is written to:

- `output/<exam_name>_variants.json`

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
