# Plan: `shelf import FILE`

Branch: `s2-import-command` (from `main`).

Goal: `python3 -m shelf import FILE` adds the books listed in a CSV file
(header `title,author`). Example input: `books.csv`.

## Task 1: Read the CSV header and import new books — DONE

- [x] `shelf/commands/import_books.py` provides `shelf import FILE`.
- [x] Reads with `csv.DictReader`-style parsing (UTF-8); the header must be exactly `title,author`.
- [x] The whole file is validated before anything is saved. A missing file, wrong header,
      wrong column count or blank title/author gives `shelf: error: …` with the line number
      and exit 1.
- [x] Books not yet on the shelf are added as `to-read` through `Store.add_many()` (one save).
- [x] Summary: `Imported N, skipped M already on the shelf.`
- [x] Tests in `tests/test_cli.py` (`ImportCommandTest`, 8 tests). Full suite: 26 tests OK.
- Commits: `df11702` (books.csv), `78ceaa8` (import command).

Placeholder behavior: a row already on the shelf (or repeated earlier in the file) is
skipped silently and counted. Task 2 replaces this.

## Task 2: Handle a row whose exact title and author are already on the shelf — DONE

Decision (Álvaro): ask the user what to do on a duplicate.

- [x] A duplicate is a row matching a book on the shelf or one added earlier in the same
      import (in `books.csv`: the second "A Wizard of Earthsea" and the second "Piranesi").
- [x] `--on-duplicate ask|add|skip`, default `ask`.
  - `add`: create a new book with a new id.
  - `skip`: leave the shelf unchanged.
  - `ask`: prompt per duplicate showing the row and the existing book:
    `[a]dd, [s]kip, [q]uit`. Re-ask on an invalid answer. Quit saves nothing.
- [x] If `ask` is in effect and stdin is not a terminal, fail with a clear error (exit 1)
      pointing to `--on-duplicate add|skip`, instead of hanging.
- [x] Collect the answers first and save once at the end, so an aborted import never leaves
      a half-changed shelf.
- [x] Summary counts imported and skipped rows.
- [x] Tests (answers fed through stdin): add, skip, quit, invalid answer, both flag values,
      non-terminal error.
- Tests: `ImportDuplicateTest` (9 tests; prompt tests run `main()` in-process with a fake terminal). Full suite: 35 tests OK.
- Notes: the non-terminal error appears only when a duplicate is actually found; end of input at the prompt counts as quit; an earlier row in the same file is shown as "earlier in this file (line N)".
- Done when: all the tests above pass and the full suite stays OK.

## Left out on purpose

- "Add all / skip all" prompt options: the `--on-duplicate` flags cover that case.
