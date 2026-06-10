# Changelog

## 0.1.0

- Initial release.
- Static detection of catastrophic-backtracking (ReDoS) regular expressions:
  nested quantifiers (such as `(a+)+`) and ambiguous alternation under a
  repeat (such as `(a|a)+`).
- Scans literal patterns passed to `re` / `regex` functions via `ast`; dynamic
  patterns are skipped to avoid false positives.
- `text` and `json` output, CI-friendly exit codes, and a pre-commit hook.
