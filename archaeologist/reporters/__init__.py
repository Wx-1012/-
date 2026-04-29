"""Output reporters for Code Archaeologist."""

from archaeologist.reporters.markdown import MarkdownReporter
from archaeologist.reporters.html import HTMLReporter

__all__ = ["MarkdownReporter", "HTMLReporter"]

REPORTERS = {
    "markdown": MarkdownReporter,
    "html": HTMLReporter,
}


def get_reporter(fmt: str, output_dir: str):
    """Factory: return a reporter instance by format name."""
    cls = REPORTERS.get(fmt)
    if cls is None:
        raise ValueError(f"Unknown format: {fmt}. Available: {list(REPORTERS)}")
    return cls(output_dir)
