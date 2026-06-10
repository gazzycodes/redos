"""A few example validators -- two are quietly vulnerable to ReDoS.

Run ``redos examples/sample`` to see them flagged.
"""

import re

# Risky: nested quantifier -- exponential backtracking on a long, failing input.
USERNAME = re.compile(r"^(\w+)+$")

# Risky: ambiguous alternation under a repeat.
TOKEN = re.compile(r"^(a|a)+$")

# Fine: linear, no catastrophic backtracking.
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def is_username(value: str) -> bool:
    return bool(USERNAME.match(value))
