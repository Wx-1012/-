"""Tests for CodeAnalyzer."""

import tempfile
from pathlib import Path

import pytest

from archaeologist.code_analyzer import CodeAnalyzer


SAMPLE_MODULE = '''
"""Sample module docstring."""

import os
import sys
from typing import List, Optional


class UserService:
    """Handle user operations."""

    def __init__(self, name: str):
        self.name = name

    def greet(self) -> str:
        """Return a greeting."""
        return f"Hello, {self.name}"


def helper_func(count: int) -> List[str]:
    """A helper function."""
    return []
'''


SAMPLE_MODULE2 = '''
"""Another module."""

from collections import Counter

def unused_func():
    pass
'''


@pytest.fixture
def project_dir():
    """Create a temporary Python project."""
    with tempfile.TemporaryDirectory() as tmp:
        pkg = Path(tmp) / "mypackage"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("# package")
        (pkg / "service.py").write_text(SAMPLE_MODULE)
        (pkg / "utils.py").write_text(SAMPLE_MODULE2)
        yield tmp


def test_analyze_module(project_dir):
    """Test single module analysis."""
    analyzer = CodeAnalyzer(project_dir)
    module = analyzer.analyze_module(Path(project_dir) / "mypackage" / "service.py")
    assert module["name"] == "service"
    assert len(module["classes"]) == 1
    assert module["classes"][0]["name"] == "UserService"
    assert len(module["classes"][0]["methods"]) == 2
    assert len(module["functions"]) == 1
    assert module["functions"][0]["name"] == "helper_func"


def test_analyze_project(project_dir):
    """Test full project analysis."""
    analyzer = CodeAnalyzer(project_dir)
    modules = analyzer.analyze_project()
    assert len(modules) >= 3  # __init__, service, utils


def test_extract_api(project_dir):
    """Test public API extraction."""
    analyzer = CodeAnalyzer(project_dir)
    modules = analyzer.analyze_project()
    api = analyzer.extract_api(modules)
    for mod in api:
        for cls in mod.get("classes", []):
            assert not cls["name"].startswith("_")
        for func in mod.get("functions", []):
            assert not func["name"].startswith("_")


def test_analyze_dependencies(project_dir):
    """Test dependency analysis."""
    analyzer = CodeAnalyzer(project_dir)
    deps = analyzer.analyze_dependencies()
    assert "os" in deps["stdlib"]
    assert "sys" in deps["stdlib"]
    assert "typing" in deps["stdlib"]


def test_detect_dead_code(project_dir):
    """Test dead code detection."""
    analyzer = CodeAnalyzer(project_dir)
    modules = analyzer.analyze_project()
    dead = analyzer.detect_dead_code(modules)
    # 'unused_func' should be detected since it's never called/referenced elsewhere
    dead_names = [d["name"] for d in dead]
    assert "unused_func" in dead_names


def test_module_summary(project_dir):
    """Test module summarization."""
    analyzer = CodeAnalyzer(project_dir)
    modules = analyzer.analyze_project()
    summary = analyzer.module_summary(modules)
    assert len(summary) >= 1
    assert summary[0]["files"] >= 3


def test_empty_file():
    """Test analyzing an empty file."""
    with tempfile.TemporaryDirectory() as tmp:
        empty_file = Path(tmp) / "empty.py"
        empty_file.write_text("")
        analyzer = CodeAnalyzer(tmp)
        module = analyzer.analyze_module(empty_file)
        assert module["name"] == "empty"
        assert module["classes"] == []
        assert module["functions"] == []
