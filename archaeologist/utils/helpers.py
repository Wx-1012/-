"""Utility helpers for the archaeologist."""

import re
import fnmatch
from pathlib import Path
from typing import List, Iterator
from collections import defaultdict


def is_binary(content: bytes) -> bool:
    """Check if bytes content is binary."""
    textchars = bytearray({7, 8, 9, 10, 12, 13, 27} | set(range(0x20, 0x100)) - {0x7f})
    return bool(content.translate(None, textchars))


def match_patterns(path: str, patterns: tuple) -> bool:
    """Check if a path matches any glob pattern."""
    return any(fnmatch.fnmatch(path, pat) or fnmatch.fnmatch(Path(path).name, pat) for pat in patterns)


def match_excludes(path: str, patterns: tuple) -> bool:
    """Check if a path matches any exclusion pattern."""
    path_obj = Path(path)
    for pat in patterns:
        if pat in path_obj.parts:
            return True
        if fnmatch.fnmatch(path, pat):
            return True
    return False


def discover_files(root: str, include: tuple, exclude: tuple) -> Iterator[str]:
    """Walk a directory and yield matching file paths."""
    root_p = Path(root).resolve()
    for file_path in root_p.rglob("*"):
        if not file_path.is_file():
            continue
        rel = str(file_path.relative_to(root_p))
        if match_excludes(rel, exclude):
            continue
        if match_patterns(rel, include):
            yield str(file_path)


def truncate_commit_message(msg: str, max_lines: int = 3) -> str:
    """Truncate commit message to first N lines."""
    lines = msg.split("\n")
    if len(lines) > max_lines:
        return "\n".join(lines[:max_lines]) + "\n..."
    return msg


def parse_diff_stats(diff_text: str) -> dict:
    """Parse a unified diff and return insertion/deletion counts."""
    additions = 0
    deletions = 0
    for line in diff_text.split("\n"):
        if line.startswith("+") and not line.startswith("+++"):
            additions += 1
        elif line.startswith("-") and not line.startswith("---"):
            deletions += 1
    return {"additions": additions, "deletions": deletions}


def categorize_commit(msg: str) -> str:
    """Categorize a commit by its message prefix."""
    msg_lower = msg.lower().strip()
    categories = {
        "feat": "Feature",
        "feature": "Feature",
        "add": "Feature",
        "new": "Feature",
        "fix": "Bug Fix",
        "bug": "Bug Fix",
        "hotfix": "Bug Fix",
        "patch": "Bug Fix",
        "docs": "Documentation",
        "doc": "Documentation",
        "refactor": "Refactor",
        "refactoring": "Refactor",
        "chore": "Chore",
        "test": "Testing",
        "tests": "Testing",
        "style": "Style",
        "perf": "Performance",
        "performance": "Performance",
        "ci": "CI/CD",
        "build": "Build",
        "revert": "Revert",
        "merge": "Merge",
    }
    for prefix, category in categories.items():
        if msg_lower.startswith(prefix) or msg_lower.startswith(f"[{prefix}]") or msg_lower.startswith(f"({prefix})"):
            return category
    return "Other"


def summarize_timespan(commits: List) -> dict:
    """Summarize time span from a list of commits with committed_datetime attr."""
    if not commits:
        return {"first_commit": None, "last_commit": None, "total_days": 0}
    dates = [c.committed_datetime for c in commits if c.committed_datetime]
    if not dates:
        return {"first_commit": None, "last_commit": None, "total_days": 0}
    first = min(dates)
    last = max(dates)
    return {"first_commit": first, "last_commit": last, "total_days": (last - first).days}


def build_file_tree(files: List[str]) -> dict:
    """Build a nested dict tree from a list of file paths."""
    tree: dict = defaultdict(dict)

    def insert(parts, current):
        if len(parts) == 1:
            current[parts[0]] = None
        else:
            insert(parts[1:], current.setdefault(parts[0], {}))

    for f in files:
        parts = Path(f).as_posix().split("/")
        insert(parts, tree)
    return dict(tree)


def snake_to_title(s: str) -> str:
    """Convert snake_case to Title Case."""
    return " ".join(word.title() for word in s.split("_"))


def count_lines(text: str) -> int:
    """Count non-empty lines in text."""
    return len([l for l in text.split("\n") if l.strip()])
