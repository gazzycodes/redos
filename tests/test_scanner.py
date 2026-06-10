import unittest

from redos.scanner import scan_source


class TestScanner(unittest.TestCase):
    def test_finds_re_compile_literal(self):
        found = scan_source('import re\nre.compile(r"(a+)+")\n')
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].pattern, "(a+)+")
        self.assertEqual(found[0].func, "compile")
        self.assertEqual(found[0].lineno, 2)

    def test_finds_search_and_match(self):
        src = 'import re\nre.search("x", s)\nre.match("y", s)\n'
        funcs = sorted(lit.func for lit in scan_source(src))
        self.assertEqual(funcs, ["match", "search"])

    def test_ignores_dynamic_patterns(self):
        src = 'import re\npat = "(a+)+"\nre.compile(pat)\n'
        self.assertEqual(scan_source(src), [])

    def test_ignores_non_regex_calls(self):
        src = 'compile("(a+)+")\nfoo.compile("(a+)+")\n'
        self.assertEqual(scan_source(src), [])

    def test_supports_regex_module(self):
        found = scan_source('import regex\nregex.compile("(a+)+")\n')
        self.assertEqual(len(found), 1)


if __name__ == "__main__":
    unittest.main()
