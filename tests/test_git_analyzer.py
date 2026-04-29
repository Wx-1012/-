"""Tests for GitAnalyzer."""

import os
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from archaeologist.git_analyzer import GitAnalyzer


@pytest.fixture
def mock_repo():
    """Create a mock GitPython Repo for testing."""
    with patch("archaeologist.git_analyzer.Repo") as MockRepo:
        mock_instance = MagicMock()
        MockRepo.return_value = mock_instance

        # mock a commit
        mock_commit = MagicMock()
        mock_commit.hexsha = "a" * 40
        mock_commit.author = "Test Author"
        mock_commit.author.email = "test@example.com"
        mock_commit.message = "feat: add new feature\n\nDetailed description."
        mock_commit.committed_datetime = __import__("datetime").datetime(2024, 6, 15, 10, 30, 0)

        mock_commit2 = MagicMock()
        mock_commit2.hexsha = "b" * 40
        mock_commit2.author = "Another Author"
        mock_commit2.author.email = "another@example.com"
        mock_commit2.message = "fix: resolve crash on startup"
        mock_commit2.committed_datetime = __import__("datetime").datetime(2024, 6, 10, 14, 0, 0)

        mock_instance.iter_commits.return_value = [mock_commit, mock_commit2]

        # mock stats
        mock_commit.stats.files = {"src/main.py": {"insertions": 10, "deletions": 2}}
        mock_commit2.stats.files = {"src/utils.py": {"insertions": 3, "deletions": 1}}

        mock_instance.bare = False
        mock_instance.tags = []
        mock_instance.branches = ["main"]

        yield mock_instance


def test_init_with_git_dir():
    """Test that GitAnalyzer initializes with a .git directory."""
    with tempfile.TemporaryDirectory() as tmp:
        git_dir = Path(tmp) / ".git"
        git_dir.mkdir()
        analyzer = GitAnalyzer(tmp)
        assert analyzer.repo_path == Path(tmp).resolve()


def test_init_without_git_dir():
    """Test that GitAnalyzer raises error without .git."""
    with tempfile.TemporaryDirectory() as tmp:
        with pytest.raises(NotADirectoryError):
            GitAnalyzer(tmp)


def test_get_repo_name():
    """Test repo name extraction."""
    with tempfile.TemporaryDirectory() as tmp:
        git_dir = Path(tmp) / ".git"
        git_dir.mkdir()
        analyzer = GitAnalyzer(tmp)
        assert analyzer.get_repo_name() == Path(tmp).name


def test_categorize_commit():
    """Test commit categorization."""
    from archaeologist.utils.helpers import categorize_commit
    assert categorize_commit("feat: add login") == "Feature"
    assert categorize_commit("fix: correct typo") == "Bug Fix"
    assert categorize_commit("docs: update readme") == "Documentation"
    assert categorize_commit("refactor: clean up") == "Refactor"
    assert categorize_commit("chore: bump version") == "Chore"
    assert categorize_commit("random message") == "Other"


def test_parse_diff_stats():
    """Test diff stat parsing."""
    from archaeologist.utils.helpers import parse_diff_stats
    diff = """--- a/file.py
+++ b/file.py
@@ -1 +1 @@
-old line
+new line
+another line"""
    stats = parse_diff_stats(diff)
    assert stats["additions"] == 2
    assert stats["deletions"] == 1


def test_get_contributors(mock_repo):
    """Test contributor aggregation."""
    analyzer = GitAnalyzer(repo_path="/fake", branch="main")
    analyzer._repo = mock_repo
    commits = analyzer.iter_commits()
    contributors = analyzer.get_contributors(commits)
    assert len(contributors) == 2
    assert contributors[0]["name"] == "Test Author" or contributors[1]["name"] == "Test Author"


def test_get_hotspots(mock_repo):
    """Test hotspot detection."""
    analyzer = GitAnalyzer(repo_path="/fake", branch="main")
    analyzer._repo = mock_repo
    commits = analyzer.iter_commits()
    hotspots = analyzer.get_hotspots(commits)
    assert len(hotspots) == 2
    assert hotspots[0]["file"] == "src/main.py" or hotspots[0]["file"] == "src/utils.py"


def test_get_changelog(mock_repo):
    """Test changelog generation."""
    analyzer = GitAnalyzer(repo_path="/fake", branch="main")
    analyzer._repo = mock_repo
    commits = analyzer.iter_commits()
    changelog = analyzer.get_changelog(commits)
    assert len(changelog) == 2
    assert changelog[0]["category"] == "Feature"
    assert changelog[1]["category"] == "Bug Fix"


def test_get_time_span():
    """Test time span calculation with mock commits."""
    from datetime import datetime
    from unittest.mock import MagicMock

    commit1 = MagicMock()
    commit1.committed_datetime = datetime(2024, 1, 1)
    commit2 = MagicMock()
    commit2.committed_datetime = datetime(2024, 6, 15)

    with tempfile.TemporaryDirectory() as tmp:
        git_dir = Path(tmp) / ".git"
        git_dir.mkdir()
        analyzer = GitAnalyzer(tmp)
        result = analyzer.get_time_span([commit1, commit2])
        assert "166d" in result  # ~166 days
