"""Git repository analysis engine."""

import os
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional, Iterator

from git import Repo, GitCommandError, Actor
from git.objects import Commit

from archaeologist.utils.helpers import (
    parse_diff_stats,
    categorize_commit,
    truncate_commit_message,
    summarize_timespan,
)


class GitAnalyzer:
    """Analyze git history and extract structured insights."""

    def __init__(self, repo_path: str, branch: str = "main", verbose: bool = False):
        self.repo_path = Path(repo_path).resolve()
        self.branch = branch
        self.verbose = verbose
        self._repo: Optional[Repo] = None
        self._open()

    def _open(self):
        if not (self.repo_path / ".git").exists():
            raise NotADirectoryError(f"Not a git repository: {self.repo_path}")
        self._repo = Repo(str(self.repo_path))
        if self._repo.bare:
            raise ValueError(f"Bare repository not supported: {self.repo_path}")

    @property
    def repo(self) -> Repo:
        if self._repo is None:
            self._open()
        return self._repo

    def get_repo_name(self) -> str:
        """Return the repository name (directory basename)."""
        return self.repo_path.name

    def get_repo_description(self) -> str:
        """Try to extract a description from README or repo description."""
        desc_path = self.repo_path / ".git" / "description"
        if desc_path.exists():
            text = desc_path.read_text(encoding="utf-8", errors="replace").strip()
            if text and text != "Unnamed repository; edit this file to 'name' the repository.":
                return text
        for readme in ("README.md", "README.rst", "README.txt", "README"):
            p = self.repo_path / readme
            if p.exists():
                content = p.read_text(encoding="utf-8", errors="replace")
                # extract first meaningful paragraph
                for line in content.split("\n"):
                    line = line.strip().strip("#").strip()
                    if line and len(line) > 10:
                        return line[:500]
        return ""

    def iter_commits(self, max_count: int = 500, since: Optional[str] = None,
                     until: Optional[str] = None) -> List[Commit]:
        """Iterate over commits in the specified branch."""
        try:
            kwargs = {"max_count": max_count}
            if since:
                kwargs["since"] = since
            if until:
                kwargs["until"] = until
            return list(self.repo.iter_commits(self.branch, **kwargs))
        except GitCommandError as e:
            # fallback: try HEAD
            if self.verbose:
                print(f"[warn] Branch '{self.branch}' not found, trying HEAD: {e}")
            kwargs = {"max_count": max_count}
            if since:
                kwargs["since"] = since
            if until:
                kwargs["until"] = until
            return list(self.repo.iter_commits("HEAD", **kwargs))

    def get_commit_stats(self, commit: Commit) -> dict:
        """Get insertion/deletion stats for a commit across all changed files."""
        stats = commit.stats
        total = {"additions": 0, "deletions": 0, "files": list(stats.files.keys())}
        for fpath, fstat in stats.files.items():
            total["additions"] += fstat.get("insertions", 0)
            total["deletions"] += fstat.get("deletions", 0)
        return total

    def get_commit_with_diff(self, commit: Commit) -> Dict[str, Any]:
        """Extract structured data from a single commit including diff stats."""
        msg = commit.message.strip()
        stats = self.get_commit_stats(commit)
        return {
            "hash": commit.hexsha,
            "author": str(commit.author),
            "author_email": commit.author.email,
            "date": commit.committed_datetime.strftime("%Y-%m-%d %H:%M:%S") if commit.committed_datetime else "unknown",
            "message": msg,
            "summary": truncate_commit_message(msg),
            "category": categorize_commit(msg),
            "stats": {"additions": stats["additions"], "deletions": stats["deletions"]},
            "files": stats["files"],
            "tag": self._get_tag_for_commit(commit),
        }

    def _get_tag_for_commit(self, commit: Commit) -> Optional[str]:
        """Return the tag name if this commit is tagged."""
        try:
            for tag in self.repo.tags:
                if tag.commit == commit:
                    return str(tag)
        except Exception:
            pass
        return None

    def get_contributors(self, commits: List[Commit]) -> List[Dict[str, Any]]:
        """Aggregate contributor statistics from a list of commits."""
        contributors: Dict[str, Dict] = {}
        for c in commits:
            email = c.author.email
            if email not in contributors:
                contributors[email] = {
                    "name": str(c.author),
                    "email": email,
                    "commits": 0,
                    "files_changed": set(),
                    "first_commit": c.committed_datetime,
                    "last_commit": c.committed_datetime,
                }
            contributors[email]["commits"] += 1
            try:
                contributors[email]["files_changed"].update(c.stats.files.keys())
            except Exception:
                pass
            if c.committed_datetime:
                if contributors[email]["first_commit"] is None or c.committed_datetime < contributors[email]["first_commit"]:
                    contributors[email]["first_commit"] = c.committed_datetime
                if contributors[email]["last_commit"] is None or c.committed_datetime > contributors[email]["last_commit"]:
                    contributors[email]["last_commit"] = c.committed_datetime

        result = []
        for email, info in contributors.items():
            result.append({
                "name": info["name"],
                "email": email,
                "commits": info["commits"],
                "files_changed": len(info["files_changed"]),
                "first_commit": info["first_commit"].strftime("%Y-%m-%d") if info["first_commit"] else "N/A",
                "last_commit": info["last_commit"].strftime("%Y-%m-%d") if info["last_commit"] else "N/A",
            })
        result.sort(key=lambda x: x["commits"], reverse=True)
        return result

    def get_file_history(self, file_path: str, max_count: int = 100) -> Dict[str, Any]:
        """Trace the full evolution of a single file."""
        try:
            rel_path = str(Path(file_path).relative_to(self.repo_path))
        except ValueError:
            rel_path = file_path
        commits = list(self.repo.iter_commits(self.branch, paths=rel_path, max_count=max_count))
        revisions = []
        for c in commits:
            revisions.append({
                "hash": c.hexsha,
                "date": c.committed_datetime.strftime("%Y-%m-%d %H:%M") if c.committed_datetime else "unknown",
                "author": str(c.author),
                "message": c.message.strip().split("\n")[0],
            })
        contributors = set(r["author"] for r in revisions)
        return {
            "file": rel_path,
            "total_revisions": len(revisions),
            "contributors": len(contributors),
            "first_commit": revisions[-1]["date"] if revisions else "N/A",
            "last_commit": revisions[0]["date"] if revisions else "N/A",
            "revisions": revisions,
        }

    def get_hotspots(self, commits: List[Commit], top_n: int = 20) -> List[Dict[str, Any]]:
        """Identify the most frequently changed files (hotspots)."""
        file_changes: Dict[str, int] = {}
        for c in commits:
            try:
                for f in c.stats.files:
                    file_changes[f] = file_changes.get(f, 0) + 1
            except Exception:
                pass
        sorted_files = sorted(file_changes.items(), key=lambda x: x[1], reverse=True)
        return [{"file": f, "changes": n} for f, n in sorted_files[:top_n]]

    def get_changelog(self, commits: List[Commit]) -> List[Dict[str, Any]]:
        """Build a structured changelog from commits."""
        return [self.get_commit_with_diff(c) for c in commits]

    def get_time_span(self, commits: List[Commit]) -> str:
        """Get human-readable time span of commits."""
        summary = summarize_timespan(commits)
        if summary["first_commit"] is None:
            return "N/A"
        days = summary["total_days"]
        if days < 1:
            return "Less than a day"
        years = days // 365
        months = (days % 365) // 30
        remaining = days - years * 365 - months * 30
        parts = []
        if years:
            parts.append(f"{years}y")
        if months:
            parts.append(f"{months}m")
        if remaining or not parts:
            parts.append(f"{remaining}d")
        return f"{' '.join(parts)} ({summary['first_commit'].strftime('%Y-%m-%d')} → {summary['last_commit'].strftime('%Y-%m-%d')})"

    def get_total_lines(self) -> int:
        """Estimate total lines of code in the repository."""
        total = 0
        for f in self.repo_path.rglob("*"):
            if f.is_file() and f.suffix in {".py", ".js", ".ts", ".go", ".rs", ".java", ".c", ".cpp", ".h", ".hpp", ".rb", ".php", ".swift", ".kt", ".scala"}:
                try:
                    content = f.read_bytes()
                    if b"\0" not in content[:1024]:
                        total += len(content.split(b"\n"))
                except Exception:
                    pass
        return total

    def get_branches(self) -> List[str]:
        """List all local branches."""
        return [str(b) for b in self.repo.branches]

    def get_tags(self) -> List[str]:
        """List all tags."""
        return [str(t) for t in self.repo.tags]
