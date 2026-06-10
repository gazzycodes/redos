"""Combine the scanner and analyzer, then render the result."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import List

from redos.analyzer import Issue, analyze_pattern
from redos.scanner import RegexLiteral


@dataclass(frozen=True)
class Finding:
    """One regex literal together with the risks found in it."""

    literal: RegexLiteral
    issues: List[Issue]


@dataclass(frozen=True)
class Result:
    findings: List[Finding]
    scanned: int

    @property
    def risky(self) -> List[Finding]:
        return [f for f in self.findings if f.issues]


def build_result(literals: List[RegexLiteral]) -> Result:
    findings: List[Finding] = []
    for literal in literals:
        try:
            issues = analyze_pattern(literal.pattern)
        except Exception:
            issues = []
        if issues:
            findings.append(Finding(literal, issues))
    return Result(findings=findings, scanned=len(literals))


def _short(pattern: str, width: int = 64) -> str:
    pattern = pattern.replace("\n", "\\n")
    if len(pattern) > width:
        return pattern[: width - 1] + "…"
    return pattern


def _noun(count: int) -> str:
    return "pattern" if count == 1 else "patterns"


def render_text(result: Result) -> str:
    risky = result.risky
    scanned = result.scanned
    if not risky:
        return (
            f"Scanned {scanned} regular-expression {_noun(scanned)}. "
            "No ReDoS risks found."
        )
    lines: List[str] = []
    count = len(risky)
    risk_noun = "risk" if count == 1 else "risks"
    lines.append(
        f"Scanned {scanned} regular-expression {_noun(scanned)}. "
        f"Found {count} possible ReDoS {risk_noun}:"
    )
    lines.append("")
    for finding in risky:
        literal = finding.literal
        lines.append(f"  {literal.path}:{literal.lineno}  re.{literal.func}(...)")
        lines.append(f"    pattern: {_short(literal.pattern)}")
        for issue in finding.issues:
            lines.append(f"    [{issue.severity}] {issue.message}")
        lines.append("")
    return "\n".join(lines).rstrip()


def render_json(result: Result) -> str:
    payload = {
        "scanned": result.scanned,
        "risk_count": len(result.risky),
        "findings": [
            {
                "path": finding.literal.path,
                "line": finding.literal.lineno,
                "col": finding.literal.col,
                "function": finding.literal.func,
                "pattern": finding.literal.pattern,
                "issues": [
                    {
                        "kind": issue.kind,
                        "severity": issue.severity,
                        "message": issue.message,
                    }
                    for issue in finding.issues
                ],
            }
            for finding in result.risky
        ],
    }
    return json.dumps(payload, indent=2)
