"""shelf import FILE"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from shelf.store import ShelfError, Store

HEADER = ["title", "author"]


def register(subparsers) -> None:
    parser = subparsers.add_parser("import", help="add the books listed in a CSV file")
    parser.add_argument("file", type=Path, help="a CSV file with the header: title,author")
    parser.set_defaults(handler=run)


def read_rows(path: Path) -> list[tuple[str, str]]:
    """The (title, author) pairs of the file; raises ShelfError if it is not valid.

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
            rows.append((title, author))
    except csv.Error as error:
        raise ShelfError(f"{path}, line {reader.line_num}: {error}") from error
    return rows


def run(args: argparse.Namespace, store: Store) -> int:
    rows = read_rows(args.file)
    known = {(book.title, book.author) for book in store.load()}
    new_books = []
    skipped = 0
    for row in rows:
        if row in known:
            skipped += 1
        else:
            known.add(row)
            new_books.append(row)
    if new_books:
        store.add_many(new_books)
    print(f"Imported {len(new_books)}, skipped {skipped} already on the shelf.")
    return 0
