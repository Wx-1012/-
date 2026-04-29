"""Documentation generation orchestrator."""

import os
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional

from archaeologist.git_analyzer import GitAnalyzer
from archaeologist.code_analyzer import CodeAnalyzer
from archaeologist.reporters import get_reporter
from archaeologist.config import Config


class DocGenerator:
    """Orchestrate full archaeology analysis and documentation generation."""

    def __init__(self, config: Config):
        self.config = config
        self.git: Optional[GitAnalyzer] = None
        self.code: Optional[CodeAnalyzer] = None
        self.reporter = get_reporter(config.format, config.output_dir)

    def _log(self, msg: str):
        if self.config.verbose:
            print(f"[archaeologist] {msg}", file=sys.stderr)

    def run(self):
        """Run the full analysis and generate all documentation."""
        self._log(f"Analyzing repository: {self.config.repo_path}")
        self._log(f"Output directory: {self.config.output_dir}")

        self.git = GitAnalyzer(
            repo_path=self.config.repo_path,
            branch=self.config.branch,
            verbose=self.config.verbose,
        )
        self.code = CodeAnalyzer(
            root_path=self.config.repo_path,
            include_patterns=self.config.include_patterns,
            exclude_patterns=self.config.exclude_patterns,
        )

        # Phase 1: Git analysis
        self._log("Phase 1/4: Analyzing git history...")
        commits = self.git.iter_commits(
            max_count=self.config.max_commits,
            since=self.config.since,
            until=self.config.until,
        )
        if not commits:
            self._log("No commits found!")
            return

        changelog_data = self.git.get_changelog(commits)
        contributors = self.git.get_contributors(commits)
        hotspots = self.git.get_hotspots(commits)
        time_span = self.git.get_time_span(commits)
        repo_name = self.git.get_repo_name()
        repo_desc = self.git.get_repo_description()

        # Phase 2: Code analysis
        self._log("Phase 2/4: Analyzing code structure...")
        modules = self.code.analyze_project()
        api_modules = self.code.extract_api(modules) if self.config.generate_api_docs else []
        dependencies = self.code.analyze_dependencies()
        module_summary = self.code.module_summary(modules)
        dead_code = self.code.detect_dead_code(modules) if self.config.enable_dead_code_detection else []

        # Phase 3: File history analysis (top hotspots only)
        self._log("Phase 3/4: Tracing file histories...")
        file_histories = []
        for hotspot in hotspots[:10]:
            try:
                fh = self.git.get_file_history(hotspot["file"])
                file_histories.append(fh)
            except Exception as e:
                self._log(f"  Skipping file history for {hotspot['file']}: {e}")

        # Phase 4: Report generation
        self._log("Phase 4/4: Generating reports...")

        sections = []

        # Summary
        total_lines = self.git.get_total_lines()
        summary_data = {
            "repo_name": repo_name,
            "description": repo_desc,
            "branch": self.config.branch,
            "total_commits": len(commits),
            "total_contributors": len(contributors),
            "total_files": len(set(f for c in changelog_data for f in c.get("files", []))),
            "total_lines": total_lines,
            "time_span": time_span,
            "analysis_date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        self._log("  Writing summary...")
        summary_file = self.reporter.write_summary(summary_data)
        sections.append({"title": "Project Summary", "file": Path(summary_file).name, "description": "Overview of the repository, contributors, and analysis metadata."})

        # Changelog
        if self.config.generate_changelog:
            self._log("  Writing changelog...")
            changelog_file = self.reporter.write_changelog(changelog_data)
            sections.append({"title": "Changelog", "file": Path(changelog_file).name, "description": f"Full commit history with categories ({len(changelog_data)} commits)."})

        # Contributors
        if self.config.generate_contributor_report:
            self._log("  Writing contributor report...")
            contrib_file = self.reporter.write_contributors(contributors)
            sections.append({"title": "Contributors", "file": Path(contrib_file).name, "description": f"All {len(contributors)} contributors ranked by commit count."})

        # API Docs
        if self.config.generate_api_docs and api_modules:
            self._log("  Writing API documentation...")
            api_file = self.reporter.write_api_docs(api_modules)
            sections.append({"title": "API Documentation", "file": Path(api_file).name, "description": f"Extracted from {len(api_modules)} modules."})

        # Architecture
        if self.config.generate_architecture:
            self._log("  Writing architecture report...")
            tree_lines = []
            self._build_tree_string(self.config.repo_path, tree_lines, max_depth=3)
            arch_data = {
                "file_tree": "\n".join(tree_lines),
                "modules": module_summary,
                "dependencies": dependencies,
                "dead_code": dead_code,
                "hotspots": hotspots[:15],
            }
            arch_file = self.reporter.write_architecture(arch_data)
            sections.append({"title": "Architecture Report", "file": Path(arch_file).name, "description": "Project structure, dependencies, dead code analysis, and hotspots."})

        # File History
        if file_histories:
            self._log("  Writing file histories...")
            fh_file = self.reporter.write_file_history(file_histories)
            sections.append({"title": "File History", "file": Path(fh_file).name, "description": f"Evolution of the {len(file_histories)} most active files."})

        # Index
        self._log("  Writing index...")
        self.reporter.write_index(sections)

        self._log(f"Done! Report generated in: {self.config.output_dir}")
        return self.config.output_dir

    def _build_tree_string(self, root: str, lines: List[str], prefix: str = "",
                           max_depth: int = 3, depth: int = 0):
        """Build a text representation of the directory tree."""
        if depth > max_depth:
            return
        root_p = Path(root)
        entries = sorted(
            [e for e in root_p.iterdir() if e.name not in self.config.exclude_patterns and not e.name.startswith(".")],
            key=lambda x: (not x.is_dir(), x.name.lower()),
        )
        for i, entry in enumerate(entries):
            is_last = i == len(entries) - 1
            connector = "└── " if is_last else "├── "
            lines.append(f"{prefix}{connector}{entry.name}")
            if entry.is_dir():
                extension = "    " if is_last else "│   "
                self._build_tree_string(
                    str(entry), lines, prefix + extension, max_depth, depth + 1
                )
