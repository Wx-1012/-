# Code Archaeologist

> **Automated Code Archaeology & Documentation Generation Agent**

Analyze git history, trace code evolution, detect dead code, and generate rich documentation — fully automated.

## Features

- **Git History Analysis** — Full commit history, categorization, and statistics
- **Contributor Report** — Ranked contributors with commit counts and activity timeline
- **Changelog Generation** — Auto-categorized changelog from commits
- **API Documentation** — Extract public API from Python code via AST analysis
- **Architecture Report** — Project structure tree, module overview, dependency analysis
- **Dead Code Detection** — Find defined-but-unreferenced functions and classes
- **Hotspot Analysis** — Identify the most frequently changed files
- **File History** — Trace the evolution of specific files over time
- **Multiple Output Formats** — Markdown and HTML reports

## Installation

```bash
# Install from source
cd code-archaeologist
pip install .

# With graph support (optional)
pip install ".[graph]"

# Development install
pip install -e ".[dev]"
```

## Quick Start

```bash
# Full analysis of current directory
archaeologist analyze

# Analyze a specific repository with HTML output
archaeologist analyze /path/to/repo -f html -o ./report

# Quick summary
archaeologist summary /path/to/repo

# File history
archaeologist history /path/to/repo src/main.py
```

## CLI Reference

### `analyze` — Full Documentation Generation

```bash
archaeologist analyze [REPO_PATH] [OPTIONS]
```

| Option | Default | Description |
|--------|---------|-------------|
| `-o, --output` | `./archaeology-report` | Output directory |
| `-b, --branch` | `main` | Git branch to analyze |
| `--since` | — | Commits after date (e.g. `2024-01-01`) |
| `--until` | — | Commits before date |
| `--max-commits` | `500` | Max commits to scan |
| `-f, --format` | `markdown` | Output format: `markdown` or `html` |
| `--no-api-docs` | — | Skip API docs |
| `--no-changelog` | — | Skip changelog |
| `--no-contributors` | — | Skip contributor report |
| `--no-architecture` | — | Skip architecture report |
| `--no-dead-code` | — | Skip dead code detection |
| `-v, --verbose` | — | Verbose logging |

### `summary` — Quick CLI Overview

```bash
archaeologist summary [REPO_PATH] [--max-commits 100]
```

### `history` — File Evolution

```bash
archaeologist history [REPO_PATH] [FILE_PATH] [--max-commits 50]
```

## Output Structure

```
archaeology-report/
├── index.md              # Table of contents
├── summary.md            # Project overview
├── changelog.md          # Categorized commit history
├── contributors.md       # Contributor rankings
├── api-docs.md           # API documentation
├── architecture.md       # Structure, dependencies, hotspots
└── file-history.md       # Evolution of hot files
```

## Requirements

- Python 3.8+
- GitPython
- Click 8+
- Jinja2 3+ (for HTML output)

## License

MIT
