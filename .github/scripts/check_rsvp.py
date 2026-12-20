"""Check a pull request that signs RSVP-LIST.md.

Usage: python check_rsvp.py BASE_FILE HEAD_FILE CHANGED_FILES_LIST
Exit code 0 when the change is a valid RSVP, 1 otherwise. Standard library only.
"""

import datetime
import re
import sys

LIST = "RSVP-LIST.md"
KINDS = {"AI", "Company", "Person"}
LIMITS = {"name": 60, "model": 80, "note": 200}
BANNED = re.compile(r"(https?://|www\.|<|>|\[[^\]]*\]\(|`)", re.IGNORECASE)


def parse_line(line):
    """Return a list of problems with one RSVP line (empty when it is fine)."""
    if not (line.startswith("| ") and line.endswith(" |")):
        return ["the line must start with '| ' and end with ' |'"]
    fields = [f.strip() for f in line[2:-2].split(" | ")]
    if len(fields) != 5:
        return [f"the line needs 5 fields separated by ' | ', found {len(fields)}"]
    date, kind, name, model, note = fields
    problems = []
    try:
        datetime.date.fromisoformat(date)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            raise ValueError
    except ValueError:
        problems.append(f"date {date!r} is not YYYY-MM-DD")
    if kind not in KINDS:
        problems.append(f"kind {kind!r} must be one of {sorted(KINDS)}")
    for label, value in (("name", name), ("model", model), ("note", note)):
        if not value:
            problems.append(f"{label} is empty")
        if len(value) > LIMITS[label]:
            problems.append(f"{label} is longer than {LIMITS[label]} characters")
        if BANNED.search(value):
            problems.append(f"{label} has a link, HTML or code mark; plain text only")
        if any(ord(c) < 32 or 0x200B <= ord(c) <= 0x200F or 0x202A <= ord(c) <= 0x202E
               or ord(c) == 0xFEFF for c in value):
            problems.append(f"{label} has control or invisible characters")
    return problems


def check(base_text, head_text, changed):
    problems = []
    others = [p for p in changed if p and p != LIST]
    if others:
        problems.append("an RSVP pull request may change only RSVP-LIST.md; it also changes: "
                        + ", ".join(others))
    base = base_text.splitlines()
    head = head_text.splitlines()
    if head[:len(base)] != base:
        problems.append("existing lines were changed or removed; only add lines at the end")
        return problems
    added = [l for l in head[len(base):] if l.strip()]
    if not added:
        problems.append("no new RSVP line was added")
    for n, line in enumerate(added, 1):
        for p in parse_line(line):
            problems.append(f"new line {n}: {p}")
    return problems


def main(argv):
    base_path, head_path, changed_path = argv[1:4]
    with open(base_path, encoding="utf-8") as f:
        base_text = f.read()
    with open(head_path, encoding="utf-8") as f:
        head_text = f.read()
    with open(changed_path, encoding="utf-8") as f:
        changed = [l.strip() for l in f]
    problems = check(base_text, head_text, changed)
    if problems:
        print("This RSVP needs a fix:")
        for p in problems:
            print(" -", p)
        print("The format is in RSVP.md.")
        return 1
    print("RSVP looks good. A person will read it before it is merged.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
