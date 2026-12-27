"""Offline checks for single-answer question banks."""

import argparse
import csv
import json
from pathlib import Path


def normalize(value):
    return " ".join(value.casefold().split()) if isinstance(value, str) else ""


def read_bank(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix.lower() == ".json":
            rows = json.load(stream)
            if not isinstance(rows, list):
                raise ValueError
            return rows
        if path.suffix.lower() != ".csv":
            raise ValueError
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if "question" not in fields or len(set(fields)) != len(fields):
            raise ValueError
        keys = [key for key in fields if key.startswith("option_")]
        rows = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError
            row["options"] = {key[7:]: row[key] for key in keys}
            rows.append(row)
        return rows


def image_exists(root, name):
    if not isinstance(name, str) or any(c in name for c in ":\\\0"):
        return False
    path = Path(name)
    if path.anchor or ".." in path.parts:
        return False
    try:
        for part in path.parts:
            root = root / part
            if root.is_symlink() or getattr(root, "is_junction", lambda: False)():
                return False
        return root.is_file() and root.stat().st_size > 0
    except (OSError, ValueError):
        return False


def validate(rows, root):
    issues = []
    seen = {}
    if not rows:
        issues.append({"row": 0, "code": "empty_bank"})
    for number, row in enumerate(rows, 1):
        def flag(code, **details):
            issues.append({"row": number, "code": code, **details})

        if not isinstance(row, dict):
            flag("invalid_record")
            continue
        question = normalize(row.get("question"))
        if not question:
            flag("missing_question")
        elif question in seen:
            flag("duplicate_question", first_row=seen[question])
        else:
            seen[question] = number

        options = row.get("options")
        if not isinstance(options, dict):
            options = {}
        labels = {normalize(key) for key in options}
        choices = {normalize(value) for value in options.values()}
        if (len(options) < 2 or "" in labels or "" in choices
                or len(labels) != len(options) or len(choices) != len(options)):
            flag("invalid_options")
        answer = normalize(row.get("answer"))
        if not answer:
            flag("missing_answer")
        elif answer not in labels:
            flag("invalid_answer")
        image = row.get("image")
        if image not in (None, "") and not image_exists(root, image):
            flag("broken_image")
    return {"records": len(rows), "errors": len(issues), "issues": issues}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bank", type=Path)
    parser.add_argument("--report", type=Path, help="Create a new JSON report")
    args = parser.parse_args(argv)
    try:
        result = validate(read_bank(args.bank), args.bank.parent)
    except (OSError, ValueError, csv.Error, RecursionError):
        parser.error("Cannot read bank. Check UTF-8, JSON array or CSV structure.")
    report = json.dumps(result, indent=2)
    if args.report:
        try:
            with args.report.open("x", encoding="utf-8") as output:
                print(report, file=output)
        except OSError:
            parser.error("Cannot create report. Choose a new writable filename.")
    print(report)
    return int(bool(result["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
