# Medora-QBank-Validator

Check single-answer multiple-choice banks before import. The Python CLI reads a local JSON or CSV file and prints a JSON report. It uses the standard library, makes no API calls and leaves the bank unchanged.

## Quick start

With Python 3.10+ in the project directory, run directly offline.

```sh
python medora_qbank.py examples/valid.json
python medora_qbank.py examples/invalid.csv --report report.json
```

The second example deliberately returns exit code 1 with five findings. To install the command in a virtual environment, run

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS or Linux users run this instead
# source .venv/bin/activate
python -m pip install .
medora-qbank examples/valid.json
```

Installation may download build tools. Validation works entirely offline.

## File format

Use UTF-8. JSON takes an array of objects like this one.

```json
[{"question":"Which value is larger?", "options":{"A":"7","B":"9"}, "answer":"B"}]
```

CSV uses one column per label. Every row must match the header width.

```csv
question,option_A,option_B,answer,image
Which value is larger?,7,9,B,
```

- Supply a nonblank question and at least two distinct, nonblank text options. Use unique text labels and one matching answer label.
- Comparisons ignore case and collapse whitespace. Duplicate prompts point to the first occurrence even if options differ.
- Optional `image` paths use forward slashes relative to the bank directory. Use local nonempty files. URLs and parent traversal are flagged. Image content and factual accuracy are outside the checks.

## Reading reports

```json
{"records":2,"errors":1,"issues":[{"row":2,"code":"duplicate_question","first_row":1}]}
```

Rows count records starting at 1, excluding CSV headers. Row 0 indicates an empty bank. A record can have several issues. Reports omit question and answer text. Use a fresh filename for each report.

| Exit | Meaning |
| --- | --- |
| 0 | No issues |
| 1 | Validation issues found |
| 2 | Usage, file, parsing or report creation error |

Run `python -m unittest -v` from the project directory. See [contributing](CONTRIBUTING.md) and the [MIT license](LICENSE).
