# Exam Randomizer -- TASK Specification

## Goal

Build a Python 3.10 CLI tool that reads an exam set JSON file, validates
it, and generates multiple randomized exam variants.

------------------------------------------------------------------------

## CLI Usage

``` bash
python exam.py --set "data/sample_exam.json" --question 20 --variant 5
```

------------------------------------------------------------------------

## Input JSON Schema

``` json
{
  "name": "Biology Midterm",
  "questions": [
    {
      "id": "q1",
      "question": "What is the capital of France?",
      "choices": [
        { "choice": "Paris", "correct": true },
        { "choice": "London", "correct": false }
      ]
    }
  ]
}
```

------------------------------------------------------------------------

## Output JSON Schema

``` json
{
  "name": "Biology Midterm",
  "source_set": "sample_exam.json",
  "variant_count": 5,
  "question_per_variant": 20,
  "variants": [
    {
      "name": "Biology Midterm - Variant 1",
      "questions": [ ... ]
    }
  ]
}
```

------------------------------------------------------------------------

## Functional Requirements

-   Load exam set from JSON file
-   Validate structure and data
-   Randomly generate N questions per variant
-   Generate M variants
-   No duplicate questions within a variant
-   Save output to JSON file

------------------------------------------------------------------------

## Validation Rules

-   name must exist and be string
-   questions must be non-empty list
-   question id must be unique
-   each question must have at least 2 choices
-   exactly 1 correct answer per question
-   requested question count \<= total questions

------------------------------------------------------------------------

## Modules

### models.py

-   Define Choice, Question, ExamSet, ExamVariant

### validator.py

-   Validate JSON structure and data integrity

### loader.py

-   Load JSON file and convert to models

### generator.py

-   Randomly generate exam variants

### writer.py

-   Save output JSON file

### cli.py

-   Handle CLI arguments

### exam.py

-   Main execution flow

------------------------------------------------------------------------

## Project Structure

    exam-randomizer/
    ├─ exam.py
    ├─ src/
    ├─ data/
    ├─ output/
    ├─ tests/

------------------------------------------------------------------------

## Acceptance Criteria

-   CLI runs successfully
-   JSON is validated
-   Variants generated correctly
-   Output file created
-   No duplicate questions per variant

------------------------------------------------------------------------

## Future Enhancements

-   Add random seed
-   Shuffle choices
-   Export answer keys
-   Difficulty-based selection
