from tests.support import ShelfTestCase


class AddCommandTest(ShelfTestCase):
    def test_add_prints_the_new_book(self):
        result = self.shelf("add", "Dune", "Frank Herbert")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Added #1 [to-read] Dune by Frank Herbert\n")

    def test_add_writes_to_shelf_path_and_not_to_home(self):
        self.shelf("add", "Dune", "Frank Herbert")

        self.assertTrue(self.shelf_path.exists())
        self.assertFalse((self.home / ".shelf.json").exists())


class ListCommandTest(ShelfTestCase):
    def test_an_empty_shelf_explains_how_to_add_a_book(self):
        result = self.shelf("list")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Your shelf is empty", result.stdout)

    def test_list_shows_every_book_in_id_order(self):
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")

        result = self.shelf("list")

        self.assertEqual(result.stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#2 [reading] Kindred by Octavia E. Butler",
        ])


class ListStatusFilterTest(ShelfTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.shelf("add", "Dune", "Frank Herbert")
        self.shelf("add", "Kindred", "Octavia E. Butler", "--status", "reading")
        self.shelf("add", "Emma", "Jane Austen", "--status", "done")
        self.shelf("add", "Persuasion", "Jane Austen")

    def test_filters_by_each_valid_status_keeping_format_and_order(self):
        expected = {
            "to-read": [
                "#1 [to-read] Dune by Frank Herbert",
                "#4 [to-read] Persuasion by Jane Austen",
            ],
            "reading": ["#2 [reading] Kindred by Octavia E. Butler"],
            "done": ["#3 [done] Emma by Jane Austen"],
        }
        for status, lines in expected.items():
            with self.subTest(status=status):
                result = self.shelf("list", "--status", status)

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(), lines)

    def test_without_a_filter_every_book_is_listed_as_before(self):
        result = self.shelf("list")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 4)

    def test_no_match_names_the_requested_status_and_exits_zero(self):
        self.shelf("finish", "2")  # the only book being read is now done

        result = self.shelf("list", "--status", "reading")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with status reading.\n")

    def test_an_invalid_status_exits_2_and_lists_the_valid_values(self):
        result = self.shelf("list", "--status", "abandoned")

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        for status in ("to-read", "reading", "done"):
            self.assertIn(status, result.stderr)

    def test_a_filter_on_an_empty_shelf_reports_no_books_with_that_status(self):
        self.shelf_path.unlink()

        result = self.shelf("list", "--status", "done")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No books with status done.\n")


class StartAndFinishCommandTest(ShelfTestCase):
    def test_start_then_finish_a_book(self):
        self.shelf("add", "Dune", "Frank Herbert")

        started = self.shelf("start", "1")
        finished = self.shelf("finish", "1")

        self.assertEqual(started.stdout, "Started #1 [reading] Dune by Frank Herbert\n")
        self.assertEqual(finished.stdout, "Finished #1 [done] Dune by Frank Herbert\n")

    def test_an_unknown_id_is_an_error(self):
        result = self.shelf("finish", "42")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, "shelf: error: no book with id 42\n")


class UsageTest(ShelfTestCase):
    def test_a_missing_command_is_a_usage_error(self):
        result = self.shelf()

        self.assertEqual(result.returncode, 2)
        self.assertIn("usage: shelf", result.stderr)


class ImportCommandTest(ShelfTestCase):
    def write_csv(self, text: str, name: str = "books.csv") -> str:
        path = self.home / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_imports_every_book_as_to_read_in_file_order(self):
        path = self.write_csv('title,author\nDune,Frank Herbert\n"I, Robot",Isaac Asimov\n')

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Imported 2, skipped 0 already on the shelf.\n")
        self.assertEqual(self.shelf("list").stdout.splitlines(), [
            "#1 [to-read] Dune by Frank Herbert",
            "#2 [to-read] I, Robot by Isaac Asimov",
        ])

    def test_new_ids_continue_after_the_existing_books(self):
        self.shelf("add", "Emma", "Jane Austen", "--status", "done")
        path = self.write_csv("title,author\nDune,Frank Herbert\n")

        self.shelf("import", path)

        self.assertEqual(self.shelf("list").stdout.splitlines(), [
            "#1 [done] Emma by Jane Austen",
            "#2 [to-read] Dune by Frank Herbert",
        ])

    def test_books_already_on_the_shelf_are_left_alone(self):
        self.shelf("add", "Emma", "Jane Austen", "--status", "done")
        path = self.write_csv("title,author\nEmma,Jane Austen\nDune,Frank Herbert\n")

        result = self.shelf("import", path)

        self.assertEqual(result.stdout, "Imported 1, skipped 1 already on the shelf.\n")
        self.assertEqual(self.shelf("list").stdout.splitlines(), [
            "#1 [done] Emma by Jane Austen",
            "#2 [to-read] Dune by Frank Herbert",
        ])

    def test_a_row_repeated_in_the_file_is_imported_once(self):
        path = self.write_csv("title,author\nDune,Frank Herbert\nDune,Frank Herbert\n")

        result = self.shelf("import", path)

        self.assertEqual(result.stdout, "Imported 1, skipped 1 already on the shelf.\n")

    def test_the_example_books_csv_imports_five_books(self):
        result = self.shelf("import", "books.csv")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Imported 5, skipped 2 already on the shelf.\n")

    def test_a_wrong_header_is_an_error_and_imports_nothing(self):
        path = self.write_csv("name,writer\nDune,Frank Herbert\n")

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 1)
        self.assertIn("header title,author", result.stderr)
        self.assertFalse(self.shelf_path.exists())

    def test_a_bad_row_is_an_error_and_imports_nothing(self):
        path = self.write_csv("title,author\nDune,Frank Herbert\nKindred,\n")

        result = self.shelf("import", path)

        self.assertEqual(result.returncode, 1)
        self.assertIn("line 3", result.stderr)
        self.assertFalse(self.shelf_path.exists())

    def test_a_missing_file_is_an_error(self):
        result = self.shelf("import", str(self.home / "nope.csv"))

        self.assertEqual(result.returncode, 1)
        self.assertTrue(result.stderr.startswith("shelf: error: cannot read"), result.stderr)
