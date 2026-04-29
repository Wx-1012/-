"""Configuration management for Code Archaeologist."""

import os
import json
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Config:
    """Central configuration for the archaeologist tool."""

    repo_path: str = "."
    output_dir: str = "./archaeology-report"
    branch: str = "main"
    since: Optional[str] = None
    until: Optional[str] = None
    max_commits: int = 500
    include_patterns: tuple = field(default_factory=lambda: ("*.py", "*.js", "*.ts", "*.go", "*.rs", "*.java"))
    exclude_patterns: tuple = field(default_factory=lambda: ("node_modules", ".git", "__pycache__", "venv", ".venv"))
    format: str = "markdown"  # markdown, html
    verbose: bool = False
    generate_api_docs: bool = True
    generate_changelog: bool = True
    generate_contributor_report: bool = True
    generate_architecture: bool = True
    generate_dependency_graph: bool = False
    enable_dead_code_detection: bool = True

    @classmethod
    def from_dict(cls, d: dict) -> "Config":
        valid_keys = set(cls.__dataclass_fields__.keys())
        filtered = {k: v for k, v in d.items() if k in valid_keys}
        return cls(**filtered)

    @classmethod
    def load(cls, path: str) -> "Config":
        p = Path(path)
        if not p.exists():
            return cls()
        with open(p, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))

    def save(self, path: str) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(asdict(self), f, indent=2, default=str)
