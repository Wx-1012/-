"""Tests for utility helpers."""

import pytest

from archaeologist.utils.helpers import (
    is_binary,
    match_patterns,
    match_excludes,
    truncate_commit_message,
    parse_diff_stats,
    categorize_commit,
    snake_to_title,
    count_lines,
    build_file_tree,
)


def test_is_binary():
    assert is_binary(b"hello world") is False
    assert is_binary(b"\x00\x01\x02") is True


def test_match_patterns():
    assert match_patterns("foo.py", ("*.py",)) is True
    assert match_patterns("foo.js", ("*.py",)) is False
    assert match_patterns("src/foo.py", ("*.py",)) is True


def test_match_excludes():
    assert match_excludes("node_modules/pkg/index.js", ("node_modules",)) is True
    assert match_excludes("src/main.py", ("node_modules",)) is False


def test_truncate_commit_message():
    msg = "line1\nline2\nline3\nline4"
    truncated = truncate_commit_message(msg, max_lines=2)
    assert truncated == "line1\nline2\n..."


def test_parse_diff_stats():
    diff = """--- a/a.py
+++ b/a.py
@@ -1 +1 @@
-old
+new
+extra"""
    stats = parse_diff_stats(diff)
    assert stats["additions"] == 2
    assert stats["deletions"] == 1


def test_categorize_commit():
    assert categorize_commit("feat: add login") == "Feature"
    assert categorize_commit("fix: crash") == "Bug Fix"
    assert categorize_commit("docs: update") == "Documentation"
    assert categorize_commit("refactor: code") == "Refactor"
    assert categorize_commit("chore: bump") == "Chore"
    assert categorize_commit("random message") == "Other"
    assert categorize_commit("[feat] new thing") == "Feature"


def test_snake_to_title():
    assert snake_to_title("hello_world") == "Hello World"
    assert snake_to_title("my_function_name") == "My Function Name"


def test_count_lines():
    assert count_lines("a\nb\nc") == 3
    assert count_lines("a\n\n\nb") == 2


def test_build_file_tree():
    files = ["src/main.py", "src/utils.py", "README.md"]
    tree = build_file_tree(files)
    assert "src" in tree
    assert "README.md" in tree
    assert tree["src"] is not None
