"""Static detection of catastrophic-backtracking (ReDoS) regular expressions.

The analysis runs on the *parsed* structure of a pattern (via the standard
library's regular-expression parser) rather than on the raw text, so it
reflects what the Python engine will actually do -- including the prefix and
character-class optimisations the parser applies. That keeps false positives
low: patterns Python rewrites into a safe, linear form are not flagged.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

try:  # Python 3.11+
    from re import _constants as _c
    from re import _parser
except ImportError:  # Python 3.8 - 3.10
    import sre_constants as _c
    import sre_parse as _parser

_MAXREPEAT = _c.MAXREPEAT
_MAX_REPEAT = _c.MAX_REPEAT
_MIN_REPEAT = _c.MIN_REPEAT
_BRANCH = _c.BRANCH
_SUBPATTERN = _c.SUBPATTERN
_LITERAL = _c.LITERAL
_NOT_LITERAL = _c.NOT_LITERAL
_IN = _c.IN
_ANY = _c.ANY
_RANGE = _c.RANGE
_AT = _c.AT
_ASSERT = getattr(_c, "ASSERT", None)
_ASSERT_NOT = getattr(_c, "ASSERT_NOT", None)

_REPEATS = (_MAX_REPEAT, _MIN_REPEAT)

_MESSAGES = {
    "nested-quantifier": (
        "Nested quantifier: a repeated group that itself repeats "
        "(such as (a+)+) can backtrack exponentially."
    ),
    "ambiguous-alternation": (
        "Ambiguous alternation under a repeat: two branches can match the "
        "same text, which can backtrack exponentially."
    ),
}


@dataclass(frozen=True)
class Issue:
    """A single risky construct found inside one regular expression."""

    kind: str
    severity: str

    @property
    def message(self) -> str:
        return _MESSAGES.get(self.kind, self.kind)


def analyze_pattern(pattern: str) -> List[Issue]:
    """Return the risky constructs found in *pattern*.

    The list is empty when nothing risky is found. Invalid patterns raise
    ``re.error`` (from the underlying parser); callers that may pass unchecked
    input should handle that.
    """
    parsed = _parser.parse(pattern)
    seen = set()
    unique: List[Issue] = []
    for issue in _walk(parsed):
        if issue not in seen:
            seen.add(issue)
            unique.append(issue)
    return unique


def _sub_inner(av):
    return av[-1]


def _branches(av):
    return av[1]


def _strip(subpattern):
    """Unwrap a subpattern through a single enclosing group."""
    items = list(subpattern)
    if len(items) == 1 and items[0][0] == _SUBPATTERN:
        return _strip(_sub_inner(items[0][1]))
    return items


def _is_nullable(subpattern) -> bool:
    """True if *subpattern* can match the empty string."""
    for op, av in subpattern:
        if op in (_LITERAL, _NOT_LITERAL, _IN, _ANY, _RANGE):
            return False
        elif op in _REPEATS:
            if av[0] == 0 or _is_nullable(av[2]):
                continue
            return False
        elif op == _SUBPATTERN:
            if _is_nullable(_sub_inner(av)):
                continue
            return False
        elif op == _BRANCH:
            if any(_is_nullable(b) for b in _branches(av)):
                continue
            return False
        elif op == _AT:
            continue
        elif _ASSERT is not None and op in (_ASSERT, _ASSERT_NOT):
            continue
        else:
            return False
    return True


def _is_ambiguous_branch(av) -> bool:
    """True if alternation *av* has branches that overlap dangerously."""
    branches = [list(b) for b in _branches(av)]
    for i in range(len(branches)):
        for j in range(i + 1, len(branches)):
            if branches[i] == branches[j]:
                return True
    if sum(1 for b in _branches(av) if _is_nullable(b)) >= 2:
        return True
    if len(branches) >= 2 and any(
        len(b) == 1 and b[0][0] == _ANY for b in branches
    ):
        return True
    return False


def _walk(subpattern) -> List[Issue]:
    found: List[Issue] = []
    for op, av in subpattern:
        if op in _REPEATS:
            _min, _max, body = av
            if _max is _MAXREPEAT:
                core = _strip(body)
                if (
                    len(core) == 1
                    and core[0][0] in _REPEATS
                    and core[0][1][1] is _MAXREPEAT
                ):
                    found.append(Issue("nested-quantifier", "high"))
                for cop, cav in core:
                    if cop == _BRANCH and _is_ambiguous_branch(cav):
                        found.append(Issue("ambiguous-alternation", "high"))
                        break
            found.extend(_walk(body))
        elif op == _SUBPATTERN:
            found.extend(_walk(_sub_inner(av)))
        elif op == _BRANCH:
            for branch in _branches(av):
                found.extend(_walk(branch))
    return found
