"""Development and independent evaluation for the curated regression cases."""

from pathlib import Path
import sys
import unittest


def title_search_tests(stage):
    from search import search_titles

    class Development(unittest.TestCase):
        def test_exact_case_keeps_matching(self):
            self.assertEqual(search_titles(["White Desk", "Lamp"], "Desk"), ["White Desk"])

        def test_case_insensitive(self):
            self.assertEqual(search_titles(["White Desk", "Lamp"], "desk"), ["White Desk"])

    class Verification(unittest.TestCase):
        def test_query_whitespace_and_input_order(self):
            self.assertEqual(
                search_titles(["Desk lamp", "Shelves", "DESK with drawers"], " desk "),
                ["Desk lamp", "DESK with drawers"],
            )

        def test_does_not_match_unrelated_titles(self):
            self.assertEqual(search_titles(["Bed", "Lamp"], "desk"), [])

        def test_unicode_casefold(self):
            self.assertEqual(search_titles(["Straße sign", "Table"], "STRASSE"), ["Straße sign"])

    return Development if stage == "dev" else Verification


def click_default_tests(stage):
    import click
    from click.testing import CliRunner

    def cli_result(reverse, args=None):
        def handle(color):
            click.echo(repr(color))

        options = (
            click.option("--red", "color", flag_value="red"),
            click.option("--green", "color", flag_value="green", default=True),
        )
        for option in (options if reverse else reversed(options)):
            handle = option(handle)
        return CliRunner().invoke(click.command()(handle), args or [])

    class Development(unittest.TestCase):
        def test_inferred_default_when_red_is_declared_first(self):
            result = cli_result(False)
            self.assertEqual(result.exit_code, 0)
            self.assertEqual(result.output.strip(), repr("green"))

    class Verification(unittest.TestCase):
        def test_inferred_default_is_independent_of_order(self):
            for reverse in (False, True):
                with self.subTest(reverse=reverse):
                    result = cli_result(reverse)
                    self.assertEqual(result.exit_code, 0)
                    self.assertEqual(result.output.strip(), repr("green"))

        def test_explicit_flags_override_the_default(self):
            for reverse in (False, True):
                for color in ("red", "green"):
                    with self.subTest(reverse=reverse, color=color):
                        result = cli_result(reverse, [f"--{color}"])
                        self.assertEqual(result.exit_code, 0)
                        self.assertEqual(result.output.strip(), repr(color))

        def test_no_explicit_default_can_still_be_none(self):
            @click.command()
            @click.option("--red", "color", flag_value="red")
            @click.option("--green", "color", flag_value="green")
            def cmd(color):
                click.echo(repr(color))

            result = CliRunner().invoke(cmd)
            self.assertEqual(result.exit_code, 0)
            self.assertEqual(result.output.strip(), repr(None))

    return Development if stage == "dev" else Verification


def main():
    case, stage, path = sys.argv[1:4]
    sys.path.insert(0, str(Path(path).resolve()))
    cases = {"title-search": title_search_tests, "click-3071": click_default_tests}
    test_class = cases[case](stage)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(test_class)
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
