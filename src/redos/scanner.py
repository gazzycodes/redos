"""Find regular-expression literals in Python source using the ``ast`` module.

Only literal patterns passed directly to a known regex function are collected
(for example ``re.compile(r"...")``). Patterns built from variables or
expressions are skipped on purpose, so the tool never guesses.
"""

from __future__ import annotations

import ast
import os
from dataclasses import dataclass
from typing import Iterable, Iterator, List, Optional

_RE_MODULES = frozenset({"re", "regex"})
_RE_FUNCS = frozenset({
    "compile", "match", "search", "fullmatch",
    "findall", "finditer", "sub", "subn", "split",
})
_DEFAULT_EXCLUDES = frozenset({
    ".git", ".hg", ".svn", ".tox", ".nox", ".venv", "venv", "env",
    "__pycache__", "build", "dist", "node_modules", ".mypy_cache",
    ".ruff_cache", ".pytest_cache",
})


@dataclass(frozen=True)
class RegexLiteral:
    """A literal regex pattern passed to a known regex function."""

    path: str
    lineno: int
    col: int
    func: str
    pattern: str


class _Visitor(ast.NodeVisitor):
    def __init__(self, path: str) -> None:
        self._path = path
        self.found: List[RegexLiteral] = []

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        if (
            isinstance(func, ast.Attribute)
            and isinstance(func.value, ast.Name)
            and func.value.id in _RE_MODULES
            and func.attr in _RE_FUNCS
            and node.args
        ):
            arg = node.args[0]
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                self.found.append(
                    RegexLiteral(
                        self._path,
                        node.lineno,
                        node.col_offset,
                        func.attr,
                        arg.value,
                    )
                )
        self.generic_visit(node)


def scan_source(source: str, path: str = "<string>") -> List[RegexLiteral]:
    """Return the regex literals found in a single source string."""
    visitor = _Visitor(path)
    visitor.visit(ast.parse(source))
    return visitor.found


def _iter_py_files(root: str, excludes) -> Iterator[str]:
    if os.path.isfile(root):
        yield root
        return
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in excludes]
        for name in sorted(filenames):
            if name.endswith(".py"):
                yield os.path.join(dirpath, name)


def scan_path(
    paths: Iterable[str],
    excludes: Optional[Iterable[str]] = None,
) -> List[RegexLiteral]:
    """Return the regex literals found across *paths* (files or directories)."""
    skip = set(_DEFAULT_EXCLUDES)
    if excludes:
        skip.update(excludes)
    results: List[RegexLiteral] = []
    for root in paths:
        for path in _iter_py_files(root, skip):
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    source = handle.read()
            except (OSError, UnicodeDecodeError):
                continue
            try:
                results.extend(scan_source(source, path))
            except SyntaxError:
                continue
    return results
