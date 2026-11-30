"""Command-line entry point.

    ./run totals    <invoice.json>
    ./run dupes     <invoices.json>
    ./run due-date  <invoice.json>
    ./run match     <bundle.json>
    ./run extract   <email.eml>
    ./run eval      <emails_dir>

Every command prints a single JSON document to stdout. This contract is what the grader uses (docs/cli.md).
"""
import json
import sys

from .dates import compute_due_date
from .duplicates import find_duplicates
from .evaluate import run_eval
from .extraction import extract_invoice
from .matching import three_way_match
from .money import compute_totals


def _load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


COMMANDS = {
    "totals": lambda p: compute_totals(_load_json(p)),
    "dupes": lambda p: find_duplicates(_load_json(p)["invoices"]),
    "due-date": lambda p: compute_due_date(_load_json(p)),
    "match": lambda p: three_way_match(_load_json(p)),
    "extract": lambda p: extract_invoice(_read_text(p)),
    "eval": lambda p: run_eval(p),
}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2 or argv[0] not in COMMANDS:
        print(__doc__, file=sys.stderr)
        return 2
    result = COMMANDS[argv[0]](argv[1])
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
