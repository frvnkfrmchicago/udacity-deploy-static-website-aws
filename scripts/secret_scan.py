#!/usr/bin/env python3
"""Zero-secret scanner using Python stdlib. Never prints raw secret values."""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from typing import Iterable

EXCLUDED_DIRS = {".git", "__pycache__", ".venv", "node_modules", ".pytest_cache"}
BINARY_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".webp",
    ".ico",
    ".eot",
    ".ttf",
    ".woff",
    ".woff2",
    ".zip",
}

FORBIDDEN_FILENAMES = {
    ".env",
    ".env.local",
    ".env.development",
    ".env.production",
    ".env.staging",
    "credentials",
}

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("aws_access_key_id", re.compile(r"\b(?:AKIA|ASIA|ABIA|ACCA)[0-9A-Z]{16}\b")),
    (
        "aws_secret_access_key",
        re.compile(r"(?i)aws_secret_access_key\s*[:=]\s*['\"]?([A-Za-z0-9/+=]{40})['\"]?"),
    ),
    (
        "aws_session_token_value",
        re.compile(r"(?i)aws_session_token\s*[:=]\s*['\"]?([A-Za-z0-9/+=]{40,})['\"]?"),
    ),
    ("github_pat", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b")),
    ("github_fine_grained_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{60,}\b")),
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("stripe_live_key", re.compile(r"\bsk_live_[A-Za-z0-9]{20,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b")),
    ("openai_key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b")),
]


def _redact(match_text: str) -> str:
    if len(match_text) <= 8:
        return "***"
    return f"{match_text[:4]}***{match_text[-2:]}"


def _iter_files(root: Path) -> Iterable[Path]:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIRS)
        for filename in sorted(filenames):
            yield Path(dirpath) / filename


def scan_directory(root: Path) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    for path in _iter_files(root):
        rel = path.relative_to(root).as_posix()
        if path.name in FORBIDDEN_FILENAMES or (path.name.startswith(".env.") and path.name != ".env.example"):
            findings.append(
                {
                    "file": rel,
                    "line": 0,
                    "rule": "forbidden_env_or_credentials_file",
                    "preview": path.name,
                }
            )
            continue

        if path.suffix.lower() in BINARY_EXTENSIONS:
            continue

        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        for line_no, line in enumerate(text.splitlines(), start=1):
            for rule_name, pattern in SECRET_PATTERNS:
                match = pattern.search(line)
                if match:
                    token = match.group(1) if match.lastindex else match.group(0)
                    findings.append(
                        {
                            "file": rel,
                            "line": line_no,
                            "rule": rule_name,
                            "preview": _redact(token),
                        }
                    )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan repository for exposed credentials (redacted output).")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="Directory to scan")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    findings = scan_directory(root)
    if findings:
        print(f"SECRET SCAN FAILED: {len(findings)} finding(s) in {root}")
        for item in findings:
            print(f"  - {item['file']}:{item['line']} [{item['rule']}] ({item['preview']})")
        return 1

    print(f"SECRET SCAN PASSED: 0 findings in {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
