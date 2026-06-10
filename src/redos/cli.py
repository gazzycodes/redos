"""Command-line interface for redos."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional, Sequence

from redos.report import build_result, render_json, render_text
from redos.scanner import scan_path

EXIT_OK = 0
EXIT_FOUND = 1
EXIT_ERROR = 2


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="redos",
        description=(
            "Find regular expressions vulnerable to catastrophic "
            "backtracking (ReDoS) in Python source."
        ),
    )
    parser.add_argument(
        "paths",
        nargs="*",
        default=["."],
        help="Files or directories to scan (default: current directory).",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format (default: text).",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="NAME",
        help="Directory name to skip (repeatable).",
    )
    parser.add_argument(
        "--no-fail",
        action="store_true",
        help="Always exit 0, even when risks are found.",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    paths: List[str] = args.paths or ["."]
    try:
        literals = scan_path(paths, excludes=args.exclude)
    except OSError as exc:
        print(f"redos: {exc}", file=sys.stderr)
        return EXIT_ERROR
    result = build_result(literals)
    if args.format == "json":
        print(render_json(result))
    else:
        print(render_text(result))
    if result.risky and not args.no_fail:
        return EXIT_FOUND
    return EXIT_OK
