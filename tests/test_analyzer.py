import unittest

from redos.analyzer import analyze_pattern

DANGEROUS = [
    r"(a+)+$",
    r"(a*)*$",
    r"([a-z]+)+$",
    r"(\w+)*$",
    r"(.+)+$",
    r"(.*)*$",
    r"(x+)+y$",
    r"(\d+)*x$",
    r"(a|a)+$",
    r"(ab|ab)+$",
    r"(.|a)*$",
]

SAFE = [
    r"a+$",
    r"a+b+$",
    r"(abc)+$",
    r"[a-z]+$",
    r"\d{1,3}\.\d{1,3}",
    r"(a|b)+$",
    r"(https?|ftp)://",
    r"(ab+)+$",
    r"foo.*bar",
    r"^\w+@\w+\.\w+$",
    r".*.*$",
    r"\d+\d+$",
    r"(abc|abd)+$",
    r"(cat|dog|bird)s?$",
    r"colou?r",
    r"\d{4}-\d{2}-\d{2}",
    r"(\w+\s)+",
    r"[\w.+-]+@[\w-]+\.[\w.-]+",
    r"https?://[^\s]+",
]


class TestDangerous(unittest.TestCase):
    def test_flags_each_dangerous_pattern(self):
        for pattern in DANGEROUS:
            with self.subTest(pattern=pattern):
                self.assertTrue(
                    analyze_pattern(pattern),
                    f"expected a finding for {pattern!r}",
                )


class TestSafe(unittest.TestCase):
    def test_no_false_positives(self):
        for pattern in SAFE:
            with self.subTest(pattern=pattern):
                self.assertEqual(
                    analyze_pattern(pattern),
                    [],
                    f"unexpected finding for {pattern!r}",
                )


class TestKinds(unittest.TestCase):
    def test_nested_quantifier_kind(self):
        issues = analyze_pattern(r"(a+)+")
        self.assertEqual(issues[0].kind, "nested-quantifier")
        self.assertEqual(issues[0].severity, "high")
        self.assertIn("exponential", issues[0].message)

    def test_ambiguous_alternation_kind(self):
        issues = analyze_pattern(r"(a|a)+")
        self.assertEqual(issues[0].kind, "ambiguous-alternation")

    def test_results_are_deduplicated(self):
        # Two nested quantifiers should not produce duplicate issues.
        issues = analyze_pattern(r"(a+)+(b+)+")
        kinds = [i.kind for i in issues]
        self.assertEqual(kinds, ["nested-quantifier"])


if __name__ == "__main__":
    unittest.main()
