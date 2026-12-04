"""shelf import FILE"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import NamedTuple

from shelf.store import ShelfError, Store

HEADER = ["title", "author"]
CHOICES = ("ask", "add", "skip")


class Row(NamedTuple):
    title: str
    author: str
    line: int


def register(subparsers) -> None:
    parser = subparsers.add_parser("import", help="add the books listed in a CSV file")
    parser.add_argument("file", type=Path, help="a CSV file with the header: title,author")
    parser.add_argument(
        "--on-duplicate",
        choices=CHOICES,
        default="ask",
        help="what to do with a book already on the shelf or repeated in the file "
        "(default: ask)",
    )
    parser.set_defaults(handler=run)


def read_rows(path: Path) -> list[Row]:
    """The rows of the file, with their line numbers; raises ShelfError if it is not valid.

    Nothing is returned until the whole file has been checked, so a bad file
    never ends up half imported.
    """
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as error:
        raise ShelfError(f"cannot read {path}: {error.strerror or error}") from error
    except UnicodeDecodeError as error:
        raise ShelfError(f"{path} is not a UTF-8 text file") from error

    reader = csv.reader(text.splitlines(), strict=True)
    try:
        header = next(reader, None)
        if header is None or [name.strip() for name in header] != HEADER:
            raise ShelfError(f"{path}: the first line must be the header {','.join(HEADER)}")
        rows = []
        for row in reader:
            if not row:  # a blank line
                continue
            line = reader.line_num
            if len(row) != len(HEADER):
                raise ShelfError(f"{path}, line {line}: expected {len(HEADER)} columns, found {len(row)}")
            title, author = (value.strip() for value in row)
            if not title or not author:
                raise ShelfError(f"{path}, line {line}: the title and the author cannot be empty")
            rows.append(Row(title, author, line))
    except csv.Error as error:
        raise ShelfError(f"{path}, line {reader.line_num}: {error}") from error
    return rows


def ask_what_to_do(row: Row, existing: str) -> str:
    """Prompt until the user answers add, skip or quit; returns "add", "skip" or "quit"."""
    answers = {"a": "add", "s": "skip", "q": "quit"}
    print(f'Duplicate (line {row.line}): "{row.title}" by {row.author}')
    print(f"  already: {existing}")
    while True:
        print("[a]dd, [s]kip, [q]uit? ", end="", flush=True)
        reply = sys.stdin.readline()
        if not reply:  # the input ended before an answer
            return "quit"
        answer = answers.get(reply.strip().lower()[:1])
        if answer:
            return answer
        print("Please answer a, s or q.")


def run(args: argparse.Namespace, store: Store) -> int:
    rows = read_rows(args.file)
    # Where each (title, author) already is: a shelf book or an earlier row.
    seen = {(book.title, book.author): str(book) for book in store.load()}
    to_add: list[tuple[str, str]] = []
    skipped = 0
    for row in rows:
        key = (row.title, row.author)
        if key not in seen:
            seen[key] = f"earlier in this file (line {row.line})"
            to_add.append(key)
            continue
        choice = args.on_duplicate
        if choice == "ask":
            if not sys.stdin.isatty():
                raise ShelfError(
                    f"line {row.line} is already on the shelf and there is no terminal "
                    "to ask what to do; use --on-duplicate add or --on-duplicate skip"
                )
            choice = ask_what_to_do(row, seen[key])
        if choice == "quit":
            print("Import cancelled; nothing was saved.")
            return 1
        if choice == "add":
            to_add.append(key)
        else:
            skipped += 1
    # Decisions are all made; save once so an aborted import changes nothing.
    if to_add:
        store.add_many(to_add)
    print(f"Imported {len(to_add)}, skipped {skipped} already on the shelf.")
    return 0
